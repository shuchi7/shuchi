#!/usr/bin/env python3
"""
EIS (Electrochemical Impedance Spectroscopy) Data Parser.
Parses impedance data and extracts equivalent circuit parameters.
"""

import csv
import os
import statistics
import math


def analyze_eis_data(filepath):
    """Analyze EIS data from text file."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except Exception:
        return None

    freq = []
    z_real = []
    z_imag = []

    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.replace(",", "\t").split("\t")
        if len(parts) >= 3:
            try:
                f = float(parts[0])
                zr = float(parts[1])
                zi = float(parts[2])
                freq.append(f)
                z_real.append(zr)
                z_imag.append(abs(zi))  # |Z''|
            except (ValueError, IndexError):
                continue

    if len(freq) < 3:
        return None

    # Rs: high-frequency intercept (minimum Z' at highest frequency)
    max_freq_idx = freq.index(max(freq))
    rs = z_real[max_freq_idx] if z_real else None

    # Rrec: diameter of the semicircle in Nyquist plot
    # Find the arc: maximum Z'' and corresponding Z'
    max_zimag_idx = z_imag.index(max(z_imag)) if z_imag else 0
    rrec_estimate = (z_real[-1] - z_real[0]) if len(z_real) > 1 else None

    # Characteristic frequency for capacitance estimation
    tau = None
    if z_imag:
        argmax_zi = z_imag.index(max(z_imag))
        char_freq = freq[argmax_zi]
        if char_freq > 0:
            tau = 1.0 / (2 * math.pi * char_freq)

    # Chemical capacitance estimate
    cmu = None
    if rs is not None and rrec_estimate is not None and rrec_estimate > 0 and tau is not None:
        cmu = tau / rrec_estimate

    return {
        "filename": os.path.basename(filepath),
        "params": {
            "Rs_ohm": rs,
            "Rrec_ohm": rrec_estimate,
            "C_mu_F": cmu,
            "tau_s": tau,
            "data_points": len(freq)
        }
    }
