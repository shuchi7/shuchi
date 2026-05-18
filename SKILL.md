---
name: opv-characterization
description: >
  Analyzes organic photovoltaic (OPV) characterization data from multi-technique project folders.
  Scans data directories for characterization techniques (JV, EQE, SCLC, TRPL, TPC, EIS, MPP,
  UV-Vis, XRD, GIWAXS, AFM, etc.), extracts key photovoltaic device parameters (PCE, Voc, Jsc,
  FF, mobility, lifetime, bandgap, etc.), and performs preliminary statistical analysis.
  Unrecognized folders are annotated and skipped. Use when the user asks to analyze OPV/solar
  cell characterization data, process J-V curves, extract device performance metrics, calculate
  charge carrier mobility from SCLC, analyze EQE spectra, determine TRPL lifetimes, assess MPP
  stability/degradation, or batch-process characterization results from experiment folders.
---

# OPV Characterization Data Analyzer

## Overview

Analyze OPV characterization data organized in technique-named subdirectories under a data root.
Each folder corresponds to one technique; the skill scans, identifies, and processes all available
data, extracting key device characteristics and generating comparative analysis.

## Quick Start

Run the orchestrator with the data directory path:

```bash
python scripts/characterization_analyzer.py <data_directory>
```

Target specific techniques:
```bash
python scripts/characterization_analyzer.py <data_directory> --technique JV,EQE,TRPL
```

JSON output for downstream processing:
```bash
python scripts/characterization_analyzer.py <data_directory> --json
```

Summary only (skip per-device details):
```bash
python scripts/characterization_analyzer.py <data_directory> --summary
```

## Recognized Characterization Techniques

The skill automatically identifies these folder names (case-insensitive):

| Technique | Folder Match | Automated Analysis |
|-----------|-------------|-------------------|
| JV | JV, jv | Voc, Jsc, FF, PCE, Rs, Rsh statistics; best device |
| EQE | EQE, eqe | EQE spectrum, max EQE, integrated Jsc |
| SCLC | SCLC, sclc | Carrier mobility (Mott-Gurney) |
| TRPL | TRPL, trpl | Exciton lifetime (single-exponential fit) |
| TPC | TPC, tpc | Charge extraction time |
| EIS | EIS, eis | Rs, Rrec, Cμ, τ from Nyquist |
| MPP | MPP, mpp | T80, degradation rate, PCE retention |
| UV-Vis | UV, uv, UV-VIS-NIR | Optical bandgap, absorption onset |
| XRD | XRD, xrd | Peak positions, d-spacing, crystallite size |
| GIWAXS | GIWAXS, giwaxs | π-π distance, lamellar distance, coherence length |
| AFM | AFM, afm | Image inventory (manual visual analysis) |

Techniques without automated parsers (SEM, TEM, TGA, FTIR, NMR, PL, CA, EL, FTPS, CD) are annotated
with available files and a note requiring manual analysis.

## Workflow

### 1. Scan the data directory

The orchestrator scans all subdirectories, matches folder names against known techniques, and
inventories data files. It excludes hidden/infrastructure directories (`.aether`, `__pycache__`).

### 2. Process each recognized technique

For each recognized technique, the corresponding parser module:
- Reads the data files (text, CSV, XLS, .raw, .chi, etc.)
- Extracts the key parameters
- Performs preliminary statistical analysis

### 3. Skip and annotate unrecognized items

Folders that don't match any known technique are listed separately with:
- Folder name
- Full path
These are reported at the end of output and in the `_unrecognized` key of JSON output.

Use `--skip-unrecognized` to suppress unrecognized folder output.

### 4. Generate analysis summary

Each technique produces:
- Device-level parameters (individual JV curves, sample measurements)
- Statistical summary (best, average, standard deviation)
- Comparative metrics across samples

## Individual Parser Modules

Each module can be imported and used independently for custom analysis:

- **`parse_jv.py`** - `parse_jv_table()`, `parse_jv_csv()`, `analyze_jv_results()`
- **`parse_sclc.py`** - `parse_sclc_table()`, `calculate_mobility()`, `analyze_sclc_results()`
- **`parse_spectroscopy.py`** - `parse_eqe_data()`, `parse_uv_data()`, `analyze_eqe_results()`
- **`parse_mpp.py`** - `parse_mpp_data()`, `analyze_mpp_results()`
- **`parse_trpl_tpc.py`** - `parse_trpl_data()`, `parse_tpc_data()`, `analyze_trpl_results()`
- **`parse_eis.py`** - `analyze_eis_data()`
- **`parse_xrd.py`** - `parse_xrd_data()`, `parse_giwaxs_chi()`, `analyze_xrd_results()`

For detailed technique descriptions, formulas, and file formats, see
[references/characterization_guide.md](references/characterization_guide.md).

## Key Parameters Extracted

### JV (solar cell performance)
- **PCE (%)**: Power conversion efficiency
- **Voc (V)**: Open-circuit voltage
- **Jsc (mA/cm²)**: Short-circuit current density
- **FF (%)**: Fill factor
- **Rs (Ω)**, **Rsh (Ω)**: Series/shunt resistance

### EQE (spectral response)
- **EQE_max (%)**: Peak external quantum efficiency
- **Integrated Jsc (mA/cm²)**: Integrated from EQE spectrum

### SCLC (charge transport)
- **Mobility (cm²/V·s)**: From Mott-Gurney law (default thickness=100nm, εr=3.0)

### TRPL (exciton dynamics)
- **τ (ns)**: Exciton lifetime from single-exponential decay fit

### TPC (charge extraction)
- **Extraction time (s)**: Time to 1/e of peak photocurrent

### MPP (stability)
- **T80 (h)**: Time to 80% initial PCE
- **Degradation rate**: PCE loss per hour
- **Burn-in loss**: Initial rapid degradation

### UV-Vis (optical properties)
- **Optical bandgap (eV)**: Eg = 1240/λ_onset
- **λ_onset (nm)**: Absorption onset wavelength

### XRD (structure)
- **d-spacings (Å)**: From Bragg's law
- **Crystallite size (Å)**: From Scherrer equation

### GIWAXS (molecular packing)
- **π-π distance (Å)**: d = 2π/q
- **Coherence length (Å)**: CL = 2π/FWHM

## Handling Edge Cases

1. **Empty folders**: Skipped with note "No valid entries found"
2. **Corrupt/malformed files**: Caught with try/except, reported as errors
3. **Mixed data types in one folder**: Files matched by extension and content pattern
4. **Missing required parameters**: `---` values in Table files are converted to `None`
5. **Large datasets**: Streaming-style file reading; no in-memory limits
6. **Unicode filenames**: Handled with `errors="replace"` for non-UTF-8 content
