#!/usr/bin/env python3
"""
XRD and GIWAXS Data Parser.
Extracts structural parameters from XRD patterns and GIWAXS 1D integrations.
"""

import csv
import os
import math
import statistics


# Cu Kα wavelength in Angstroms
CU_KA_WAVELENGTH = 1.5406


def parse_xrd_data(filepath):
    """Parse XRD data from .txt or .raw files."""
    two_theta = []
    intensity = []

    try:
        if filepath.endswith(".raw"):
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()

            # Skip header lines, find data start
            data_start = 0
            for i, line in enumerate(lines):
                parts = line.strip().split()
                if len(parts) >= 2:
                    try:
                        float(parts[0])
                        float(parts[1])
                        data_start = i
                        break
                    except ValueError:
                        continue

            for line in lines[data_start:]:
                parts = line.strip().split()
                if len(parts) >= 2:
                    try:
                        tt = float(parts[0])
                        ii = float(parts[1])
                        if 2 <= tt <= 80:
                            two_theta.append(tt)
                            intensity.append(ii)
                    except (ValueError, IndexError):
                        continue
        else:
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    parts = line.replace(",", "\t").split("\t")
                    if len(parts) >= 2:
                        try:
                            tt = float(parts[0])
                            ii = float(parts[1])
                            if 2 <= tt <= 80:
                                two_theta.append(tt)
                                intensity.append(ii)
                        except (ValueError, IndexError):
                            continue
    except Exception:
        return None

    if len(two_theta) < 5:
        return None

    # Find peaks using simple local maximum detection
    peaks = find_peaks(two_theta, intensity)

    # Calculate d-spacing for each peak
    d_spacings = []
    for peak_tt in peaks:
        if peak_tt > 0:
            theta_rad = math.radians(peak_tt / 2.0)
            d = CU_KA_WAVELENGTH / (2.0 * math.sin(theta_rad))
            d_spacings.append(d)

    # Estimate crystallite size using Scherrer equation on first major peak
    crystallite_size = None
    if peaks and len(peaks) > 0:
        # Use first non-background peak (typically lamellar peak ~2-5° for OPV)
        # or the main π-π stacking peak (~20-25°)
        main_peak = None
        for p in peaks:
            if p > 15:  # Focus on higher-angle peaks for π-π stacking
                main_peak = p
                break
        if main_peak is None and peaks:
            main_peak = peaks[0]

        if main_peak:
            fwhm = estimate_fwhm(two_theta, intensity, main_peak)
            if fwhm and fwhm > 0:
                theta_rad = math.radians(main_peak / 2.0)
                fwhm_rad = math.radians(fwhm)
                crystallite_size = (0.9 * CU_KA_WAVELENGTH) / (fwhm_rad * math.cos(theta_rad))

    return {
        "filename": os.path.basename(filepath),
        "two_theta": two_theta,
        "intensity": intensity,
        "params": {
            "peaks_2theta": peaks,
            "d_spacings_A": [round(d, 4) for d in d_spacings],
            "crystallite_size_A": round(crystallite_size, 2) if crystallite_size else None,
            "data_points": len(two_theta)
        }
    }


def find_peaks(x_data, y_data, min_distance=10, threshold_ratio=0.05):
    """Simple peak finding using local maxima."""
    peaks = []
    max_y = max(y_data) if y_data else 0
    threshold = max_y * threshold_ratio

    for i in range(1, len(y_data) - 1):
        if y_data[i] > threshold and y_data[i] > y_data[i - 1] and y_data[i] >= y_data[i + 1]:
            # Check local neighborhood
            is_peak = True
            for j in range(max(0, i - min_distance), min(len(y_data), i + min_distance + 1)):
                if y_data[j] > y_data[i]:
                    is_peak = False
                    break
            if is_peak:
                peaks.append(x_data[i])

    return peaks[:10]  # Limit to top 10 peaks


def estimate_fwhm(x_data, y_data, peak_x):
    """Estimate FWHM for a given peak position."""
    # Find peak index
    peak_idx = None
    for i, x in enumerate(x_data):
        if abs(x - peak_x) < 1e-6:
            peak_idx = i
            break
    if peak_idx is None:
        # Find closest
        peak_idx = min(range(len(x_data)), key=lambda i: abs(x_data[i] - peak_x))

    half_max = y_data[peak_idx] / 2.0

    # Find left half-max
    left_idx = peak_idx
    for i in range(peak_idx, -1, -1):
        if y_data[i] <= half_max:
            left_idx = i
            break

    # Find right half-max
    right_idx = peak_idx
    for i in range(peak_idx, len(y_data)):
        if y_data[i] <= half_max:
            right_idx = i
            break

    if left_idx < right_idx:
        return x_data[right_idx] - x_data[left_idx]
    return None


def analyze_xrd_results(results):
    """Summarize XRD analysis results."""
    analysis = {}
    for r in results:
        if r and r.get("params"):
            analysis[r["filename"]] = r["params"]
    return analysis


def parse_giwaxs_chi(filepath):
    """Parse 1D GIWAXS .chi integration file."""
    q_data = []
    intensity_data = []

    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or line.startswith("!"):
                    continue
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        q = float(parts[0])
                        i = float(parts[1])
                        q_data.append(q)
                        intensity_data.append(i)
                    except (ValueError, IndexError):
                        continue
    except Exception:
        return None

    if len(q_data) < 5:
        return None

    # Find peaks in q-space
    peaks_q = find_peaks(q_data, intensity_data, min_distance=5)

    # Convert q to d-spacing: d = 2π/q
    d_spacings = []
    for q_val in peaks_q:
        if q_val > 0:
            d = 2 * math.pi / q_val
            d_spacings.append(d)

    # π-π stacking typically around q = 1.6-1.8 Å⁻¹ (d = 3.5-3.9 Å)
    pi_pi_d = None
    for q_val in peaks_q:
        if 1.5 <= q_val <= 1.9:
            pi_pi_d = 2 * math.pi / q_val
            break

    # Lamellar stacking typically around q = 0.2-0.5 Å⁻¹ (d = 12-31 Å)
    lamellar_d = None
    for q_val in peaks_q:
        if 0.2 <= q_val <= 0.5:
            lamellar_d = 2 * math.pi / q_val
            break

    # Coherence length (from FWHM of π-π peak)
    coherence_length = None
    for q_val in peaks_q:
        if 1.5 <= q_val <= 1.9:
            fwhm_q = estimate_fwhm(q_data, intensity_data, q_val)
            if fwhm_q and fwhm_q > 0:
                coherence_length = 2 * math.pi / fwhm_q
            break

    return {
        "filename": os.path.basename(filepath),
        "q": q_data,
        "intensity": intensity_data,
        "params": {
            "peaks_q_A_inv": [round(q, 4) for q in peaks_q],
            "d_spacings_A": [round(d, 4) for d in d_spacings],
            "pi_pi_distance_A": round(pi_pi_d, 2) if pi_pi_d else None,
            "lamellar_distance_A": round(lamellar_d, 2) if lamellar_d else None,
            "coherence_length_A": round(coherence_length, 2) if coherence_length else None,
        }
    }


def analyze_giwaxs_results(results):
    """Summarize GIWAXS analysis."""
    analysis = {}
    for r in results:
        if r and r.get("params"):
            analysis[r["filename"]] = r["params"]
    return analysis
