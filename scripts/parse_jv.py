#!/usr/bin/env python3
"""
JV (Current Density-Voltage) Data Parser.
Parses Table.txt summary files and raw CSV IV sweep data for OPV devices.
"""

import csv
import os
import statistics


def parse_jv_table(filepath):
    """Parse a JV Table.txt file extracting device parameters."""
    entries = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter="\t")
            for row in reader:
                name = row.get("Name", "").strip()
                if not name:
                    continue

                jsc = safe_float(row.get("Jsc (mA/cm^2)", "---"))
                voc = safe_float(row.get("Voc (V)", "---"))
                ff_val = safe_float(row.get("Fill Factor (%)", "---"))
                pce = safe_float(row.get("Efficiency (%)", "---"))
                pmax = safe_float(row.get("Pmax (mW)", "---"))
                rs = safe_float(row.get("Rs (ohm)", "---"))
                rsh = safe_float(row.get("Rsh (ohm)", "---"))
                area = safe_float(row.get("Area (cm^2)", "---"))
                sun = safe_float(row.get("Sun", "---"))

                entries.append({
                    "name": name,
                    "params": {
                        "Voc_V": voc,
                        "Jsc_mA_cm2": jsc,
                        "FF_percent": ff_val,
                        "PCE_percent": pce,
                        "Pmax_mW": pmax,
                        "Rs_ohm": rs,
                        "Rsh_ohm": rsh,
                        "Area_cm2": area,
                        "Sun": sun
                    },
                    "valid": voc is not None and jsc is not None and ff_val is not None
                })
    except Exception as e:
        print(f"  [ERROR] Failed to parse {filepath}: {e}")

    return entries


def parse_jv_csv(filepath):
    """Parse a raw JV CSV IV sweep data file."""
    data = {}
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            rows = list(reader)
    except Exception:
        return data

    if len(rows) < 16:
        return data

    # Parse the [Result] row to get channel headers
    result_row_idx = None
    raw_data_idx = None
    for i, row in enumerate(rows):
        if row and row[0] == "[Result]":
            result_row_idx = i
        if row and row[0] == "[Raw Data]":
            raw_data_idx = i

    if raw_data_idx is None:
        return data

    # Raw data rows are voltage-current-J triplets per channel
    raw_rows = rows[raw_data_idx + 1:]
    # Each channel has 3 columns (Volt, I, J)
    # Parse into structured format
    for row_idx, row in enumerate(raw_rows):
        if not row or not row[0]:
            break
        try:
            voltage = float(row[0])
        except (ValueError, IndexError):
            break

        # Walk through channels
        for ch_start in range(0, len(row) - 2, 3):
            try:
                current = float(row[ch_start + 1])
                j_density = float(row[ch_start + 2])
                ch_key = f"CH{ch_start // 3 + 1}"
                if ch_key not in data:
                    data[ch_key] = {"V": [], "I": [], "J": []}
                data[ch_key]["V"].append(voltage)
                data[ch_key]["I"].append(current)
                data[ch_key]["J"].append(j_density)
            except (ValueError, IndexError):
                continue

    return data


def analyze_jv_results(entries):
    """Perform preliminary analysis on JV data entries."""
    valid_entries = [e for e in entries if e["valid"]]

    if not valid_entries:
        return {"note": "No valid JV entries found."}

    pce_list = [e["params"]["PCE_percent"] for e in valid_entries if e["params"]["PCE_percent"] is not None]
    voc_list = [e["params"]["Voc_V"] for e in valid_entries if e["params"]["Voc_V"] is not None]
    jsc_list = [e["params"]["Jsc_mA_cm2"] for e in valid_entries if e["params"]["Jsc_mA_cm2"] is not None]
    ff_list = [e["params"]["FF_percent"] for e in valid_entries if e["params"]["FF_percent"] is not None]

    # Find best device
    best = None
    best_pce = -1
    for e in valid_entries:
        p = e["params"]
        if p.get("PCE_percent") is not None and p["PCE_percent"] > best_pce:
            best_pce = p["PCE_percent"]
            best = e

    analysis = {
        "total_devices": len(entries),
        "valid_devices": len(valid_entries),
        "statistics": {}
    }

    if pce_list:
        analysis["statistics"]["PCE"] = {
            "best": max(pce_list),
            "average": statistics.mean(pce_list),
            "std": statistics.stdev(pce_list) if len(pce_list) > 1 else 0
        }
        analysis["best_device"] = best["name"] if best else None
        analysis["best_PCE"] = best_pce
        analysis["best_params"] = best["params"] if best else None

    if voc_list:
        analysis["statistics"]["Voc"] = {"max": max(voc_list), "avg": statistics.mean(voc_list)}
    if jsc_list:
        analysis["statistics"]["Jsc"] = {"max": max(jsc_list), "avg": statistics.mean(jsc_list)}
    if ff_list:
        analysis["statistics"]["FF"] = {"max": max(ff_list), "avg": statistics.mean(ff_list)}

    return analysis


def safe_float(value):
    """Safely convert to float, returning None for '---', empty, or invalid values."""
    if value is None:
        return None
    value = str(value).strip()
    if value in ("---", "", "Inf", "-Inf", "NaN"):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None
