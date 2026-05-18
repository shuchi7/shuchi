#!/usr/bin/env python3
"""
OPV Characterization Data Analyzer - Main Orchestration Script.
Scans OPV characterization project folders, processes data files,
extracts device characteristics, and generates preliminary analysis.

Usage:
    python characterization_analyzer.py <data_directory> [--technique JV,EQE,...] [--summary] [--skip-unrecognized]

The script:
1. Scans subdirectories to identify characterization techniques
2. For each recognized technique, loads and processes data
3. Extracts key photovoltaic parameters
4. Outputs a structured summary
5. Skips unrecognized folders with annotation
"""

import os
import sys
import json
import argparse
from pathlib import Path

# Recognized characterization techniques and their identifiers
TECHNIQUE_MAP = {
    "JV": {"aliases": ["jv", "JV"], "description": "Current Density-Voltage", "params": ["Voc", "Jsc", "FF", "PCE", "Rs", "Rsh"]},
    "SCLC": {"aliases": ["sclc", "SCLC"], "description": "Space-Charge-Limited Current", "params": ["mobility", "V_TFL"]},
    "EQE": {"aliases": ["eqe", "EQE"], "description": "External Quantum Efficiency", "params": ["EQE_max", "integrated_Jsc"]},
    "UV-Vis": {"aliases": ["uv", "UV", "UV-VIS-NIR", "uv-vis-nir"], "description": "UV-Vis Absorption Spectroscopy", "params": ["optical_bandgap", "lambda_onset"]},
    "MPP": {"aliases": ["mpp", "MPP"], "description": "Maximum Power Point Tracking", "params": ["T80", "initial_PCE", "degradation_rate"]},
    "TRPL": {"aliases": ["trpl", "TRPL"], "description": "Time-Resolved Photoluminescence", "params": ["tau_avg", "tau1", "tau2"]},
    "TPC": {"aliases": ["tpc", "TPC"], "description": "Transient Photocurrent", "params": ["extraction_time"]},
    "EIS": {"aliases": ["eis", "EIS"], "description": "Electrochemical Impedance Spectroscopy", "params": ["Rs", "Rrec", "Cmu", "tau"]},
    "XRD": {"aliases": ["xrd", "XRD"], "description": "X-ray Diffraction", "params": ["d_spacing", "crystallite_size"]},
    "GIWAXS": {"aliases": ["giwaxs", "GIWAXS"], "description": "Grazing-Incidence WAXS", "params": ["pi_pi_distance", "coherence_length"]},
    "AFM": {"aliases": ["afm", "AFM"], "description": "Atomic Force Microscopy", "params": ["RMS_roughness"]},
    "TGA": {"aliases": ["tga", "TGA"], "description": "Thermogravimetric Analysis", "params": ["T_decomposition"]},
    "FTPS": {"aliases": ["ftps", "FTPS"], "description": "FT Photocurrent Spectroscopy", "params": ["urback_energy"]},
    "EL": {"aliases": ["el", "EL"], "description": "Electroluminescence", "params": ["EL_peak", "EL_intensity"]},
    "CA": {"aliases": ["ca", "CA"], "description": "Chronoamperometry", "params": ["current_density"]},
    "FTIR": {"aliases": ["ftir", "FTIR"], "description": "FTIR Spectroscopy", "params": []},
    "NMR": {"aliases": ["nmr", "NMR"], "description": "NMR Spectroscopy", "params": []},
    "PL": {"aliases": ["pl"], "description": "Photoluminescence", "params": ["PL_peak"]},
    "SEM": {"aliases": ["sem", "SEM"], "description": "Scanning Electron Microscopy", "params": []},
    "TEM": {"aliases": ["tem", "TEM"], "description": "Transmission Electron Microscopy", "params": []},
    "圆二色吸收光谱": {"aliases": ["圆二色吸收光谱", "cd"], "description": "Circular Dichroism", "params": []},
}

SKIPPED_FOLDERS = [".aether", ".aether-kb", "__pycache__"]


def identify_technique(folder_name):
    """Match folder name to a known characterization technique."""
    folder_lower = folder_name.lower()
    for tech_key, tech_info in TECHNIQUE_MAP.items():
        if folder_lower in [a.lower() for a in tech_info["aliases"]]:
            return tech_key, tech_info
    return None, None


def scan_data_directory(data_dir):
    """Scan the data directory and identify characterization folders."""
    data_path = Path(data_dir)
    if not data_path.exists():
        print(f"[ERROR] Directory not found: {data_dir}")
        return {"recognized": {}, "unrecognized": []}

    recognized = {}
    unrecognized = []

    for entry in sorted(data_path.iterdir()):
        if not entry.is_dir() or entry.name in SKIPPED_FOLDERS:
            continue

        tech_key, tech_info = identify_technique(entry.name)
        if tech_key:
            # List data files (exclude .aether and hidden dirs)
            files = [f.name for f in entry.iterdir() if f.is_file() and not f.name.startswith(".")]
            recognized[tech_key] = {
                "info": tech_info,
                "path": str(entry),
                "files": files
            }
        else:
            unrecognized.append({
                "name": entry.name,
                "path": str(entry)
            })

    return {"recognized": recognized, "unrecognized": unrecognized}


def process_jv(folder_path, files):
    """Process JV data from Table files and CSV."""
    from parse_jv import parse_jv_table, parse_jv_csv, analyze_jv_results
    results = []

    table_files = [f for f in files if "Table" in f and f.endswith(".txt")]
    csv_files = [f for f in files if f.endswith(".csv") and "Table" not in f]

    for tf in table_files:
        entries = parse_jv_table(os.path.join(folder_path, tf))
        results.extend(entries)

    analysis = analyze_jv_results(results)
    return {"entries": results, "analysis": analysis}


def process_sclc(folder_path, files):
    """Process SCLC data for mobility calculation."""
    from parse_sclc import parse_sclc_table, analyze_sclc_results
    results = []

    table_files = [f for f in files if "Table" in f and f.endswith(".txt")]
    for tf in table_files:
        entries = parse_sclc_table(os.path.join(folder_path, tf))
        results.extend(entries)

    analysis = analyze_sclc_results(results)
    return {"entries": results, "analysis": analysis}


def process_eqe(folder_path, files):
    """Process EQE spectral data."""
    from parse_spectroscopy import parse_eqe_data, analyze_eqe_results
    txt_files = [f for f in files if f.endswith(".txt")]
    results = []
    for tf in txt_files:
        data = parse_eqe_data(os.path.join(folder_path, tf))
        if data:
            results.append(data)

    analysis = analyze_eqe_results(results)
    return {"entries": results, "analysis": analysis}


def process_mpp(folder_path, files):
    """Process MPP stability data."""
    from parse_mpp import parse_mpp_data, analyze_mpp_results
    data_files = [f for f in files if f.endswith((".csv", ".XLS", ".xls"))]
    results = []
    for df in data_files:
        data = parse_mpp_data(os.path.join(folder_path, df))
        if data:
            results.append(data)

    analysis = analyze_mpp_results(results)
    return {"entries": results, "analysis": analysis}


def process_trpl(folder_path, files):
    """Process TRPL decay data."""
    from parse_trpl_tpc import parse_trpl_data, analyze_trpl_results
    csv_files = [f for f in files if f.endswith(".csv")]
    results = []
    for cf in csv_files:
        data = parse_trpl_data(os.path.join(folder_path, cf))
        if data:
            results.append(data)

    analysis = analyze_trpl_results(results)
    return {"entries": results, "analysis": analysis}


def process_tpc(folder_path, files):
    """Process TPC transient data."""
    from parse_trpl_tpc import parse_tpc_data, analyze_tpc_results
    txt_files = [f for f in files if f.endswith(".txt")]
    results = []
    for tf in txt_files:
        data = parse_tpc_data(os.path.join(folder_path, tf))
        if data:
            results.append(data)

    analysis = analyze_tpc_results(results)
    return {"entries": results, "analysis": analysis}


def process_eis(folder_path, files):
    """Process EIS data."""
    from parse_eis import analyze_eis_data
    txt_files = [f for f in files if f.endswith(".txt")]
    results = []
    for tf in txt_files:
        data = analyze_eis_data(os.path.join(folder_path, tf))
        if data:
            results.append(data)

    return {"entries": results, "analysis": {}}


def process_uv(folder_path, files):
    """Process UV-Vis absorption data."""
    from parse_spectroscopy import parse_uv_data, analyze_uv_results
    data_files = [f for f in files if f.endswith((".csv", ".sp")) and "基线" not in f]
    results = []
    for df in data_files:
        data = parse_uv_data(os.path.join(folder_path, df))
        if data:
            results.append(data)

    analysis = analyze_uv_results(results)
    return {"entries": results, "analysis": analysis}


def process_xrd(folder_path, files):
    """Process XRD data."""
    from parse_xrd import parse_xrd_data, analyze_xrd_results
    data_files = [f for f in files if f.endswith((".txt", ".raw"))]
    results = []
    for df in data_files:
        data = parse_xrd_data(os.path.join(folder_path, df))
        if data:
            results.append(data)

    analysis = analyze_xrd_results(results)
    return {"entries": results, "analysis": analysis}


def process_giwaxs(folder_path, files):
    """Process GIWAXS data."""
    from parse_xrd import parse_giwaxs_chi, analyze_giwaxs_results
    chi_files = [f for f in files if f.endswith(".chi")]
    results = []
    for cf in chi_files:
        data = parse_giwaxs_chi(os.path.join(folder_path, cf))
        if data:
            results.append(data)

    analysis = analyze_giwaxs_results(results)
    return {"entries": results, "analysis": analysis}


def process_afm(folder_path, files):
    """Note AFM images exist."""
    tif_files = [f for f in files if f.endswith(".tif")]
    return {
        "entries": [],
        "analysis": {"note": f"AFM images found ({len(tif_files)} .tif files). Image analysis requires visual inspection.", "files": tif_files}
    }


def process_other(folder_path, files, technique_name="Unknown"):
    """Generic handler for techniques without specific parsers."""
    data_files = [f for f in files if not f.endswith((".jpg", ".png", ".zip", ".mia", ".bin", ".opju"))]
    note = f"No automated parser available for {technique_name}. Manual analysis required."
    return {
        "entries": [],
        "analysis": {
            "note": note,
            "available_files": data_files
        }
    }


PROCESSORS = {
    "JV": process_jv,
    "SCLC": process_sclc,
    "EQE": process_eqe,
    "MPP": process_mpp,
    "TRPL": process_trpl,
    "TPC": process_tpc,
    "EIS": process_eis,
    "UV-Vis": process_uv,
    "XRD": process_xrd,
    "GIWAXS": process_giwaxs,
    "AFM": process_afm,
}


def main():
    parser = argparse.ArgumentParser(description="OPV Characterization Data Analyzer")
    parser.add_argument("data_directory", help="Path to the data directory containing characterization folders")
    parser.add_argument("--technique", "-t", help="Comma-separated list of techniques to process (default: all)")
    parser.add_argument("--summary", "-s", action="store_true", help="Print only summary, skip detailed entries")
    parser.add_argument("--skip-unrecognized", action="store_true", help="Skip unrecognized folders without annotation")
    parser.add_argument("--json", "-j", action="store_true", help="Output results as JSON")
    args = parser.parse_args()

    # Add script directory to path for imports
    script_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, script_dir)

    # Scan the data directory
    scan_result = scan_data_directory(args.data_directory)
    recognized = scan_result["recognized"]
    unrecognized = scan_result["unrecognized"]

    # Filter by technique if specified
    if args.technique:
        requested = [t.strip() for t in args.technique.split(",")]
        recognized = {k: v for k, v in recognized.items() if k in requested}

    outputs = {}

    # Annotate unrecognized folders
    if not args.skip_unrecognized and unrecognized:
        outputs["_unrecognized"] = {
            "message": "The following folders could not be matched to known OPV characterization techniques. Skipped.",
            "folders": unrecognized
        }

    # Process each recognized technique
    for tech_key, tech_data in recognized.items():
        if args.json:
            pass  # Will collect in outputs dict
        else:
            print(f"\n{'='*60}")
            print(f"  {tech_key}: {tech_data['info']['description']}")
            print(f"  Path: {tech_data['path']}")
            print(f"  Files: {len(tech_data['files'])}")
            print(f"{'='*60}")

        try:
            processor = PROCESSORS.get(tech_key, process_other)
            result = processor(tech_data["path"], tech_data["files"])

            if tech_key in PROCESSORS:
                # Output results
                if not args.json and not args.summary and result.get("entries"):
                    for entry in result["entries"]:
                        print(f"  {entry.get('name', 'Unknown')}: {json.dumps(entry.get('params', {}))}")

                if result.get("analysis"):
                    print(f"\n  Analysis for {tech_key}:")
                    analysis = result["analysis"]
                    for key, value in analysis.items():
                        if isinstance(value, (int, float)):
                            print(f"    {key}: {value:.4f}")
                        elif isinstance(value, list):
                            print(f"    {key}: {value}")
                        elif isinstance(value, dict):
                            print(f"    {key}: {json.dumps(value, indent=6)}")
                        else:
                            print(f"    {key}: {value}")

                outputs[tech_key] = result
            else:
                note = f"Manual analysis required for {tech_key}. Data files available: {tech_data['files']}"
                print(f"  [NOTE] {note}")
                outputs[tech_key] = {"entries": [], "analysis": {"note": note}}

        except ImportError as e:
            print(f"  [WARN] Parser module not found for {tech_key}: {e}")
            outputs[tech_key] = {"entries": [], "analysis": {"error": str(e), "note": "Parser module unavailable."}}
        except Exception as e:
            print(f"  [ERROR] Failed to process {tech_key}: {e}")
            outputs[tech_key] = {"entries": [], "analysis": {"error": str(e)}}

    # Print unrecognized folders
    if not args.skip_unrecognized and unrecognized:
        print(f"\n{'='*60}")
        print(f"  UNRECOGNIZED FOLDERS (skipped)")
        print(f"{'='*60}")
        for uf in unrecognized:
            print(f"  - {uf['name']}: {uf['path']}")

    # Summary statistics
    if args.summary:
        print(f"\n{'='*60}")
        print(f"  SUMMARY")
        print(f"{'='*60}")
        print(f"  Total characterization techniques found: {len(recognized)}")
        print(f"  Techniques: {', '.join(recognized.keys())}")
        if unrecognized:
            print(f"  Unrecognized folders: {len(unrecognized)}")

    if args.json:
        print(json.dumps(outputs, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
