# Solar-Wind Anomaly Detection

Analysis project for identifying unusual solar-wind conditions during
2010–2020 using statistical and unsupervised machine-learning methods.

## Current data status

The workspace currently contains the supplied hourly Dst file at the project
root:

`hour_dst_2010-11-01T000000Z_2026-12-01T000000Z.csv`

Solar-wind measurements are not yet present. The pipeline is structured so that
NASA OMNI hourly data can be added later without changing the detector code.
Dst is treated as context and is deliberately excluded from the anomaly-model
feature matrix.

## Project structure

```text
app/                    Optional Streamlit dashboard
configs/                Analysis configuration
data/
  external/             Event catalogues and other external references
  processed/            Cleaned/model-ready datasets
  raw/                  Immutable downloaded source data
notebooks/              Exploratory analysis notebooks
reports/                Reports and written findings
results/
  figures/              Generated plots
  tables/               Generated result tables
scripts/                Command-line pipeline entry points
src/                    Reusable Python package
tests/                  Automated tests
```

## Setup

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run the initial Dst validation:

```bash
python scripts/01_validate_dst.py
```

Run tests:

```bash
pytest
```

## Planned workflow

1. Acquire and verify hourly OMNI solar-wind variables: Vsw, Np, Tp, |B| and
   GSM Bz.
2. Clean and align solar-wind data with Dst using documented UTC timestamp
   conventions.
3. Perform exploratory data analysis.
4. Run statistical and unsupervised ML anomaly detectors.
5. Group point detections into candidate intervals.
6. Compare candidates with event catalogues and Dst.
7. Generate the final catalogue, figures, report and optional dashboard.

