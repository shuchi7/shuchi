# OPV Characterization Techniques Reference

## 1. JV (Current Density-Voltage)

**Purpose:** Measure photovoltaic performance under AM1.5G illumination.

**Key extracted parameters:**
- Voc (V): Open-circuit voltage
- Jsc (mA/cm²): Short-circuit current density
- FF (%): Fill factor = Pmax / (Voc × Jsc)
- PCE (%): Power conversion efficiency = (Voc × Jsc × FF) / Pin × 100%
- Rs (Ω): Series resistance
- Rsh (Ω): Shunt resistance

**File formats in this database:**
- `*Table*.txt`: Tab-separated summary table with extracted parameters
- `*.csv`: Raw IV sweep data (Voltage, Current, Current Density columns)
- `*.jpg`: JV curve plot images
- `*.mia`: Instrument metadata files

**Table file format:** Header row with: Name, Sun, Isc(mA), Voc(V), Pmax(mW), Imax(mA), Vmax(V), Efficiency(%), Fill Factor(%), Jsc(mA/cm²), Jmax(mA/cm²), Area(cm²), Rs(ohm), Rsh(ohm), Pmax-t(Celsius)

**CSV format:** Contains [Parameter], [Result], and [Raw Data] sections. Raw Data is voltage-current-J triplets.

## 2. SCLC (Space-Charge-Limited Current)

**Purpose:** Measure charge carrier mobility in single-carrier devices.

**Device types:**
- Electron-only: ITO/ZnO/Active/PDINO/Ag
- Hole-only: ITO/PEDOT:PSS/Active/MoO₃/Ag

**Mobility calculation (Mott-Gurney law):**
μ = (8/9) × J × L³ / (ε₀ × εᵣ × V²)

Where J is current density, L is film thickness, ε₀ = 8.854×10⁻¹² F/m, εᵣ ≈ 3 for organic semiconductors.

**File formats:** Same as JV (Table.txt, .csv, .jpg, .mia)

## 3. EQE (External Quantum Efficiency)

**Purpose:** Measure wavelength-dependent photocurrent conversion efficiency.

**Key parameters:**
- EQE(λ) spectrum
- Integrated Jsc = q ∫ EQE(λ) × Φ(λ) dλ
- Spectral response (SR) in A/W: SR(λ) = EQE(λ) × λ / 1240

**File formats:**
- `*.txt`: Multi-column data (Lambda, EQE%, SR, Jsc per channel)
- `*.png/jpg`: EQE spectrum plots

## 4. UV-Vis (UV-Visible Absorption Spectroscopy)

**Purpose:** Measure optical absorption of materials.

**Key analysis:**
- Absorption onset wavelength → Optical bandgap (Eg = 1240/λ_onset)
- Tauc plot for bandgap determination: (αhν)^(1/n) vs hν
  - n=1/2 for direct allowed, n=2 for indirect allowed
- Film absorption coefficient

**File formats:**
- `*.sp`: Instrument spectral data files
- `*.csv`: Exported wavelength-absorbance data

## 5. MPP (Maximum Power Point Tracking)

**Purpose:** Long-term stability testing at maximum power point.

**Key analysis:**
- PCE vs time (degradation curve)
- T80 lifetime (time to 80% of initial PCE)
- Burn-in loss (initial rapid degradation)
- Degradation rate (% per hour/day)

**File formats:**
- `*.csv`: Time-PCE data
- `*.XLS`: Excel format stability data

## 6. TRPL (Time-Resolved Photoluminescence)

**Purpose:** Measure excited-state (exciton) lifetime.

**Key analysis:**
- PL decay curve fitting (mono/bi-exponential)
- τ₁, τ₂: Fast and slow lifetime components
- Average lifetime: τ_avg = (A₁τ₁² + A₂τ₂²) / (A₁τ₁ + A₂τ₂)

**File formats:**
- `*.csv`: Time-intensity decay data
- `*.FS`: Instrument metadata files

## 7. TPC (Transient Photocurrent)

**Purpose:** Measure charge extraction/transport dynamics.

**Key analysis:**
- Photocurrent decay under different bias voltages
- Charge extraction time
- Transit time estimation

**File formats:**
- `*.txt`: Time-current transient data (multi-bias)

## 8. EIS (Electrochemical Impedance Spectroscopy)

**Purpose:** Measure impedance characteristics; extract resistance/capacitance.

**Key parameters:**
- Rs: Series resistance (high-frequency intercept)
- Rrec: Recombination resistance (arc diameter)
- Cμ: Chemical capacitance
- τ = Rrec × Cμ: Carrier lifetime

**File formats:**
- `*.txt`: Frequency-Z'-Z'' data
- `*.bin`: Binary instrument data

## 9. XRD (X-ray Diffraction)

**Purpose:** Crystal structure and orientation analysis.

**Key analysis:**
- Peak positions (2θ) → d-spacing: d = λ/(2sinθ)
- Crystallite size (Scherrer): D = Kλ/(βcosθ), K≈0.9
- π-π stacking distance (from high-angle peak)
- Lamellar stacking distance (from low-angle peak)

**File formats:**
- `*.raw` / `*.txt`: 2θ-intensity data (two columns)

## 10. GIWAXS (Grazing-Incidence Wide-Angle X-ray Scattering)

**Purpose:** Thin film molecular packing and orientation.

**Key analysis:**
- In-plane (qxy) vs out-of-plane (qz) scattering
- π-π stacking distance: d = 2π/q
- Face-on vs edge-on orientation determination
- Coherence length: CL = 2π/FWHM

**File formats:**
- `*.tif`: 2D detector images
- `*.chi`: 1D azimuthally integrated data

## 11. AFM (Atomic Force Microscopy)

**Purpose:** Surface morphology, roughness.

**Key parameters:** RMS roughness (Rq), average roughness (Ra)

**File formats:** `*.tif` (height/phase images)

## 12. TGA (Thermogravimetric Analysis)

**Purpose:** Thermal stability, decomposition temperature.

**File formats:** `*.csv` (temperature-weight data)

## 13. FTPS (Fourier Transform Photocurrent Spectroscopy)

**Purpose:** Sensitive EQE measurement using FTIR spectrometer.

**File formats:** `*.txt`, `*.jpg`

## 14. EL (Electroluminescence)

**Purpose:** Measure emission from devices under forward bias.

**File formats:** `*.csv`, `*.xlsx`

## 15. Other Techniques

- **CA (Chronoamperometry):** Current-time at fixed potential
- **FTIR:** Chemical identification, functional groups
- **NMR:** Molecular structure confirmation
- **SEM/TEM:** Morphology imaging
- **PL:** Steady-state photoluminescence
- **圆二色吸收光谱 (CD):** Chiral optical properties
