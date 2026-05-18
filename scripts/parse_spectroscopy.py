#!/usr/bin/env python3
"""
Spectroscopy Data Parser (EQE and UV-Vis).
Parses EQE spectral data and UV-Vis absorption data.
"""

import csv
import os
import statistics


def parse_eqe_data(filepath):
    """Parse an EQE data text file with spectral data."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except Exception:
        return None

    # Find the data section (columns: Lambda, EQE, SR, Jsc)
    data_start = None
    channels = []
    for i, line in enumerate(lines):
        parts = line.strip().split("\t")
        # Look for header rows containing "Lambda" and "EQE"
        if "Lambda" in line and "EQE" in line:
            if data_start is None:
                # Count channels
                for p in parts:
                    if "Lambda" in p:
                        channels.append({"start": None, "data": {"wavelength": [], "eqe": [], "sr": [], "jsc": []}})
            data_start = i + 1
            break

    if data_start is None:
        return None

    result = {
        "filename": os.path.basename(filepath),
        "channels": []
    }

    # Parse spectral data rows
    for line in lines[data_start:]:
        parts = line.strip().split("\t")
        if not parts or not parts[0]:
            continue
        try:
            wl = float(parts[0])
        except (ValueError, IndexError):
            continue

        # Walk through channels (4 columns each: lambda, eqe, sr, jsc)
        for ch_idx in range(0, min(7, len(channels))):
            offset = ch_idx * 4
            if offset + 3 < len(parts):
                try:
                    eqe = safe_float(parts[offset + 1])
                    sr = safe_float(parts[offset + 2])
                    jsc = safe_float(parts[offset + 3])
                    if len(result["channels"]) <= ch_idx:
                        result["channels"].append({"wavelength": [], "eqe": [], "sr": [], "jsc": []})
                    result["channels"][ch_idx]["wavelength"].append(wl)
                    result["channels"][ch_idx]["eqe"].append(eqe)
                    result["channels"][ch_idx]["sr"].append(sr)
                    result["channels"][ch_idx]["jsc"].append(jsc)
                except (ValueError, IndexError):
                    continue

    return result


def analyze_eqe_results(results):
    """Analyze EQE data: find max EQE, estimate integrated Jsc."""
    analysis = {}
    if not results:
        return {"note": "No EQE data could be parsed."}

    for r in results:
        for ch_idx, ch in enumerate(r.get("channels", [])):
            eqe_values = [v for v in ch["eqe"] if v is not None and v != float("inf")]
            if eqe_values and len(eqe_values) > 5:
                eqe_max = max(eqe_values)
                wl_peak = ch["wavelength"][ch["eqe"].index(eqe_max)] if eqe_max in ch["eqe"] else None

                # Get Jsc from the last data point (cumulative integration)
                jsc_values = [v for v in ch["jsc"] if v is not None]
                integrated_jsc = jsc_values[-1] if jsc_values else None

                key = f"{r['filename']}_CH{ch_idx + 1}"
                analysis[key] = {
                    "EQE_max_percent": eqe_max,
                    "peak_wavelength_nm": wl_peak,
                    "integrated_Jsc_mA_cm2": integrated_jsc,
                    "data_points": len(eqe_values)
                }

    return analysis


def parse_uv_data(filepath):
    """Parse UV-Vis absorption data (CSV or .sp format)."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except Exception:
        return None

    wavelength = []
    absorbance = []

    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("'"):
            continue
        parts = line.replace(",", "\t").split("\t")
        if len(parts) >= 2:
            try:
                wl = float(parts[0])
                abs_val = float(parts[1])
                if 200 <= wl <= 1200:  # Reasonable range
                    wavelength.append(wl)
                    absorbance.append(abs_val)
            except (ValueError, IndexError):
                continue

    if len(wavelength) < 5:
        # Try .sp format
        return parse_sp_format(filepath)

    # Find absorption onset (lambda at 10% of max after the main peak)
    abs_max = max(absorbance) if absorbance else 0
    onset_threshold = 0.1 * abs_max
    onset_wl = None

    # Search from long wavelength side
    for i in range(len(wavelength) - 1, 0, -1):
        if absorbance[i] > onset_threshold:
            onset_wl = wavelength[i]
            break

    # Optical bandgap estimate
    bandgap = 1240 / onset_wl if onset_wl and onset_wl > 0 else None

    return {
        "filename": os.path.basename(filepath),
        "wavelength": wavelength,
        "absorbance": absorbance,
        "params": {
            "abs_max": abs_max,
            "lambda_onset_nm": onset_wl,
            "optical_bandgap_eV": bandgap,
            "data_points": len(wavelength)
        }
    }


def parse_sp_format(filepath):
    """Parse .sp spectral format files."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    except Exception:
        return None

    # .sp files have binary header followed by ASCII data
    # Try to find numeric data
    wavelength = []
    absorbance = []

    for line in content.split("\n"):
        line = line.strip()
        parts = line.replace(",", " ").split()
        if len(parts) >= 2:
            try:
                wl = float(parts[0])
                abs_val = float(parts[1])
                if 200 <= wl <= 1200:
                    wavelength.append(wl)
                    absorbance.append(abs_val)
            except (ValueError, IndexError):
                continue

    if len(wavelength) < 5:
        return None

    abs_max = max(absorbance) if absorbance else 0
    onset_threshold = 0.1 * abs_max
    onset_wl = None
    for i in range(len(wavelength) - 1, 0, -1):
        if absorbance[i] > onset_threshold:
            onset_wl = wavelength[i]
            break

    bandgap = 1240 / onset_wl if onset_wl and onset_wl > 0 else None

    return {
        "filename": os.path.basename(filepath),
        "wavelength": wavelength,
        "absorbance": absorbance,
        "params": {
            "abs_max": abs_max,
            "lambda_onset_nm": onset_wl,
            "optical_bandgap_eV": bandgap,
            "data_points": len(wavelength)
        }
    }


def analyze_uv_results(results):
    """Analyze UV-Vis results."""
    analysis = {}
    for r in results:
        if r and r.get("params"):
            analysis[r["filename"]] = r["params"]
    return analysis


def safe_float(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) if value != float("inf") else None
    value = str(value).strip()
    if value in ("---", "", "Inf", "-Inf", "NaN", "inf"):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None
