#!/usr/bin/env python3
"""
MPP (Maximum Power Point) Stability Data Parser.
Parses MPP tracking data and calculates degradation metrics.
"""

import csv
import os
import statistics


def parse_mpp_data(filepath):
    """Parse MPP stability data from CSV or XLS files."""
    ext = os.path.splitext(filepath)[1].lower()
    time_data = []
    pce_data = []

    try:
        if ext == ".csv":
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                reader = csv.reader(f)
                rows = list(reader)

            # Find time and PCE columns
            time_col = None
            pce_col = None
            for row in rows[:50]:
                for i, cell in enumerate(row):
                    cell_lower = str(cell).lower().strip()
                    if "time" in cell_lower or "t" == cell_lower:
                        time_col = i
                    if "efficiency" in cell_lower or "pce" in cell_lower or "eff" in cell_lower:
                        pce_col = i

            # If no header found, assume first column is time
            if time_col is None:
                time_col = 0
                pce_col = 1

            for row in rows[1:]:
                if row and len(row) > max(time_col or 0, pce_col or 0):
                    try:
                        t = float(str(row[time_col]).strip())
                        p = float(str(row[pce_col]).strip())
                        time_data.append(t)
                        pce_data.append(p)
                    except (ValueError, IndexError):
                        continue

        elif ext in (".xls", ".xlsx"):
            try:
                import openpyxl
                wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
                ws = wb.active
                rows = list(ws.iter_rows(values_only=True))
                time_col = 0
                pce_col = 1
                for row in rows[1:]:
                    if row and len(row) >= 2:
                        try:
                            t = float(row[time_col]) if row[time_col] is not None else None
                            p = float(row[pce_col]) if row[pce_col] is not None else None
                            if t is not None and p is not None:
                                time_data.append(t)
                                pce_data.append(p)
                        except (ValueError, TypeError):
                            continue
            except ImportError:
                return None
    except Exception:
        return None

    if len(time_data) < 3:
        return None

    return {
        "filename": os.path.basename(filepath),
        "time": time_data,
        "pce": pce_data,
        "params": {
            "data_points": len(time_data),
            "initial_PCE": pce_data[0] if pce_data else None,
            "final_PCE": pce_data[-1] if pce_data else None,
            "time_range_h": time_data[-1] - time_data[0] if time_data else None,
        }
    }


def analyze_mpp_results(results):
    """Calculate degradation metrics from MPP data."""
    analysis = {}
    for r in results:
        if not r or not r.get("time"):
            continue

        time = r["time"]
        pce = r["pce"]
        initial_pce = pce[0] if pce else None
        if initial_pce is None or initial_pce == 0:
            continue

        # Find T80 (time to reach 80% of initial PCE)
        t80 = None
        target_pce = 0.8 * initial_pce
        for ti, pi in zip(time, pce):
            if pi <= target_pce:
                t80 = ti
                break

        # Calculate degradation rate (per hour, after first 10% of time)
        n = max(3, len(time) // 10)
        if len(time) > n:
            dt = time[-1] - time[n]
            dp = pce[-1] - pce[n]
            deg_rate = (dp / dt) if dt > 0 else 0  # PCE change per hour
        else:
            deg_rate = None

        # Burn-in loss (first 10% of time vs initial)
        burn_in_idx = max(1, len(time) // 10)
        burn_in_loss = pce[burn_in_idx] - pce[0] if burn_in_idx < len(pce) else 0

        analysis[r["filename"]] = {
            "initial_PCE": initial_pce,
            "final_PCE": pce[-1],
            "PCE_retention_percent": (pce[-1] / initial_pce * 100) if initial_pce else None,
            "T80_h": t80,
            "degradation_rate_PCE_per_h": deg_rate,
            "burn_in_loss": burn_in_loss,
        }

    return analysis
