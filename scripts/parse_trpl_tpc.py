#!/usr/bin/env python3
"""
TRPL and TPC Transient Data Parsers.
Parses time-resolved photoluminescence decay and transient photocurrent data.
"""

import csv
import os
import math
import statistics


def parse_trpl_data(filepath):
    """Parse TRPL decay data from CSV."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            rows = list(reader)
    except Exception:
        return None

    time_data = []
    intensity_data = []

    for row in rows:
        if len(row) >= 2:
            try:
                t = float(str(row[0]).strip())
                i = float(str(row[1]).strip())
                if t >= 0 and i > 0:
                    time_data.append(t)
                    intensity_data.append(i)
            except (ValueError, IndexError):
                continue

    if len(time_data) < 5:
        return None

    # Simple exponential decay fitting (single exponential)
    # I(t) = I0 * exp(-t/tau)
    # ln(I) = ln(I0) - t/tau
    # Use linear regression on log-transformed data
    try:
        log_intensity = [math.log(max(y, 1e-12)) for y in intensity_data]
        # Find peak and fit decay portion (after peak)
        peak_idx = intensity_data.index(max(intensity_data))

        if peak_idx + 5 < len(time_data):
            fit_time = time_data[peak_idx:]
            fit_log = log_intensity[peak_idx:]
            n = len(fit_time)
            sum_t = sum(fit_time)
            sum_y = sum(fit_log)
            sum_tt = sum(t * t for t in fit_time)
            sum_ty = sum(t * y for t, y in zip(fit_time, fit_log))
            slope = (n * sum_ty - sum_t * sum_y) / (n * sum_tt - sum_t * sum_t)
            tau = -1.0 / slope if abs(slope) > 1e-10 else None
        else:
            tau = None
    except (ValueError, ZeroDivisionError):
        tau = None

    return {
        "filename": os.path.basename(filepath),
        "time": time_data,
        "intensity": intensity_data,
        "params": {
            "peak_intensity": max(intensity_data),
            "lifetime_tau_ns": tau,
            "data_points": len(time_data)
        }
    }


def analyze_trpl_results(results):
    """Summarize TRPL lifetime results."""
    analysis = {}
    for r in results:
        if r and r.get("params"):
            analysis[r["filename"]] = r["params"]

    lifetimes = [r["params"]["lifetime_tau_ns"] for r in results
                 if r and r.get("params", {}).get("lifetime_tau_ns") is not None]
    if lifetimes:
        analysis["_summary"] = {
            "avg_lifetime_ns": statistics.mean(lifetimes),
            "min_lifetime_ns": min(lifetimes),
            "max_lifetime_ns": max(lifetimes),
        }

    return analysis


def parse_tpc_data(filepath):
    """Parse TPC (Transient Photocurrent) data from text file."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except Exception:
        return None

    time_data = []
    current_data = []

    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.replace(",", "\t").split("\t")
        if len(parts) >= 2:
            try:
                t = float(parts[0])
                c = float(parts[1])
                time_data.append(t)
                current_data.append(c)
            except (ValueError, IndexError):
                continue

    if len(time_data) < 5:
        return None

    # Simple extraction time estimation from decay
    # Find peak and time to reach 1/e of peak
    peak_val = max(abs(c) for c in current_data)
    peak_idx = [abs(c) for c in current_data].index(peak_val)
    threshold = peak_val / math.e

    extraction_time = None
    for i in range(peak_idx, len(current_data)):
        if abs(current_data[i]) <= threshold:
            if i > 0:
                # Linear interpolation
                t1 = time_data[i - 1]
                t2 = time_data[i]
                c1 = abs(current_data[i - 1])
                c2 = abs(current_data[i])
                if c1 != c2:
                    extraction_time = t1 + (threshold - c1) * (t2 - t1) / (c2 - c1)
                else:
                    extraction_time = t1
            else:
                extraction_time = time_data[i]
            break

    return {
        "filename": os.path.basename(filepath),
        "time": time_data,
        "current": current_data,
        "params": {
            "peak_current": peak_val,
            "extraction_time_s": extraction_time,
            "data_points": len(time_data)
        }
    }


def analyze_tpc_results(results):
    """Summarize TPC analysis results."""
    analysis = {}
    for r in results:
        if r and r.get("params"):
            analysis[r["filename"]] = r["params"]

    extraction_times = [r["params"]["extraction_time_s"] for r in results
                        if r and r.get("params", {}).get("extraction_time_s") is not None]
    if extraction_times:
        analysis["_summary"] = {
            "avg_extraction_time_s": statistics.mean(extraction_times),
            "min_extraction_time_s": min(extraction_times),
            "max_extraction_time_s": max(extraction_times),
        }

    return analysis
