# Solar-Wind Anomaly Detection

Analysis project for identifying unusual solar-wind conditions during
2010–2020 using statistical and unsupervised machine-learning methods.

## Current data status

The project now contains two independently sourced datasets:

- NASA CDAWeb OMNI hourly solar-wind data in
  `data/raw/omni_hourly_2010_2020.csv`
- World Data Center for Geomagnetism, Kyoto hourly Dst data in
  `data/raw/hour_dst_2010-11-01T000000Z_2026-12-01T000000Z.csv`

The processed 2010–2020 overlap is written to `data/processed/`. Dst is treated
as context and is deliberately excluded from the anomaly-model feature matrix.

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

Acquire or refresh NASA OMNI data:

```bash
python scripts/02_download_omni.py --proxy
python scripts/03_prepare_dataset.py
python scripts/04_run_eda.py
python scripts/05_run_detectors.py
python scripts/06_download_icme_catalogue.py
python scripts/07_interpret_events.py
python scripts/09_sensitivity_analysis.py
python scripts/10_plot_comparison.py
python scripts/08_build_report.py
```

Run tests:

```bash
pytest
```

Launch the optional dashboard after running the processing and detector steps:

```bash
streamlit run app/streamlit_app.py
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

