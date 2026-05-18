#!/usr/bin/env python3
"""
SCLC (Space-Charge-Limited Current) Data Parser.
Parses SCLC Table data and calculates charge carrier mobility.
"""

import csv
import os
import statistics


def parse_sclc_table(filepath):
    """Parse an SCLC Table.txt file."""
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
                area = safe_float(row.get("Area (cm^2)", "---"))

                entries.append({
                    "name": name,
                    "params": {
                        "Jsc_mA_cm2": jsc,
                        "Voc_V": voc,
                        "Area_cm2": area
                    },
                    "valid": jsc is not None and voc is not None
                })
    except Exception as e:
        print(f"  [ERROR] Failed to parse {filepath}: {e}")

    return entries


def calculate_mobility(j_current, voltage, thickness_nm=100, epsilon_r=3.0):
    """
    Calculate charge carrier mobility from SCLC using Mott-Gurney law.

    J = (9/8) * epsilon_0 * epsilon_r * mu * V^2 / L^3

    Parameters:
        j_current: Current density in mA/cm^2 (or A/m^2 internally)
        voltage: Applied voltage in V
        thickness_nm: Film thickness in nm
        epsilon_r: Relative permittivity (default 3.0 for organics)

    Returns:
        mobility in cm^2/(V·s)
    """
    if voltage == 0 or j_current == 0:
        return None

    eps0 = 8.854e-12  # F/m
    L = thickness_nm * 1e-9  # convert to meters

    # Convert J from mA/cm^2 to A/m^2
    J = abs(j_current) * 10  # 1 mA/cm^2 = 10 A/m^2

    # mu = (8/9) * J * L^3 / (eps0 * eps_r * V^2)  [m^2/(V·s)]
    mu = (8.0 / 9.0) * J * L**3 / (eps0 * epsilon_r * voltage**2)

    # Convert to cm^2/(V·s)
    mu_cm2 = mu * 1e4

    return mu_cm2


def analyze_sclc_results(entries):
    """Analyze SCLC data and estimate mobility."""
    valid = [e for e in entries if e["valid"]]

    analysis = {
        "total_measurements": len(entries),
        "valid_measurements": len(valid),
        "note": "SCLC mobility calculation requires film thickness input. Default: 100 nm, epsilon_r=3.0. For accurate results, specify the actual thickness."
    }

    # Calculate approximate current density at ~2V for mobility estimation
    mobility_estimates = []
    for e in valid:
        p = e["params"]
        j = p["Jsc_mA_cm2"]
        v = p["Voc_V"]
        if j is not None and v is not None and abs(v) > 0.01:
            mu = calculate_mobility(j, v)
            if mu is not None:
                mobility_estimates.append({
                    "name": e["name"],
                    "applied_V": v,
                    "J_mA_cm2": j,
                    "mobility_cm2_Vs": mu
                })

    if mobility_estimates:
        mob_values = [m["mobility_cm2_Vs"] for m in mobility_estimates if m["mobility_cm2_Vs"] is not None]
        if mob_values:
            analysis["mobility_stats"] = {
                "avg": statistics.mean(mob_values),
                "max": max(mob_values),
                "min": min(mob_values),
                "unit": "cm^2/(V·s)"
            }
        analysis["mobility_data"] = mobility_estimates

    return analysis


def safe_float(value):
    if value is None:
        return None
    value = str(value).strip()
    if value in ("---", "", "Inf", "-Inf", "NaN"):
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None
