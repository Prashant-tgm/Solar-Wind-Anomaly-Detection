# Solar-Wind Anomaly Detection

**Screening unusual solar-wind conditions in hourly NASA OMNI2 observations (2010–2020) with robust statistics and unsupervised machine learning.**

[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-pytest%20suite-0A7B83.svg)](#testing)

## Overview

Solar-wind measurements are variable, heavy-tailed, and rarely come with complete labels identifying every physically meaningful event. This project builds a reproducible pipeline to find unusual hourly observations, group them into candidate intervals, compare statistical and machine-learning detectors, and inspect candidates alongside geomagnetic Dst context.

The project uses **one measurement source**: NASA's hourly OMNI2 dataset. Five solar-wind parameters are the detector inputs; Dst is carried in the same dataset but is reserved for post-detection context. An anomaly flag is a review candidate—not a confirmed solar event, a forecast, or a causal explanation.

## Problem statement

The analysis addresses three practical challenges:

1. **Changing background:** solar-wind conditions are non-stationary, so a single global threshold can confuse a change in regime with an unusual event.
2. **Different kinds of unusualness:** a point may be extreme in one variable or unusual only as a multivariate combination.
3. **Limited ground truth:** event catalogues are incomplete and cannot label every hour as event/non-event. Detector counts therefore cannot be presented as classification accuracy.

The pipeline uses complementary detectors and downstream physical context to produce a transparent candidate list for scientific review.

## What makes this project different?

- Solar-wind measurements and Dst are sourced together from OMNI2, avoiding a separate Dst time join.
- Dst is explicitly kept out of detector inputs, so its later use is contextual rather than predictive leakage.
- Transparent statistical baselines are compared with multivariate unsupervised methods instead of treating one detector's output as ground truth.
- Covariance and robust-scaled PCA artifacts are exported alongside the anomaly results for inspection and reuse.

## Key features

- Local, reproducible acquisition of hourly OMNI2 fields: speed, proton density, proton temperature, IMF magnitude, GSM Bz, and embedded Dst.
- Fill-code handling, duplicate checks, hourly cadence/missingness audits, and no interpolation across gaps.
- Exploratory summaries, distributions, time series, and Pearson/Spearman correlation matrices.
- Exported **5×5 feature covariance matrix**, robust-scaled PCA component/loadings matrix, timestamped PCA scores, explained variance, and scaler parameters.
- Statistical screening using rolling median/MAD, robust scores, and IQR fences.
- Multivariate screening with Isolation Forest and Local Outlier Factor (LOF).
- Point-to-interval grouping, detector agreement and sensitivity comparisons, optional Richardson–Cane ICME cross-checks, and Dst context.
- Streamlit dashboard for inspecting time series, highlighted detections, detector comparisons, continuous intervals, and selected case studies.

## Workflow and architecture

```mermaid
flowchart LR
    A[NASA CDAWeb OMNI2 HAPI] --> B[Download yearly data]
    B --> C[Quality checks and preprocessing]
    C --> D[EDA, covariance and PCA exports]
    C --> E[Statistical detectors]
    C --> F[Isolation Forest and LOF]
    D --> G[Figures and matrix tables]
    E --> H[Compare flags and group intervals]
    F --> H
    H --> I[Optional ICME and Dst context]
    I --> J[Catalogue, report and dashboard]
```

### Detection methods

| Method | Role | Main configuration |
|---|---|---|
| Rolling median/MAD | Local, robust univariate screening | 49-hour centred window; absolute score threshold 3.5 |
| Robust score / IQR | Global per-variable statistical baselines | Median/MAD score and Tukey fences |
| Isolation Forest | Multivariate unsupervised baseline | Robust-scaled five-feature input; 1% contamination; seed 42 |
| Local Outlier Factor | Local-density outlier screening | Robust-scaled five-feature input; 20 neighbours; 1% contamination |
| Union / consensus | Combine detector flags for review | Union or agreement by at least two detectors |

The PCA exports are descriptive analysis artifacts, not detector labels. Covariance is calculated on complete cases in original feature units; PCA is fit to the robust-scaled five solar-wind features. Dst is excluded from both.

## Results

The downloaded study interval contains **96,421 hourly records**; **95,681** have complete values for all five detector inputs (**99.2%**). Dst is present in all returned rows. The methods identify different candidate populations:

| Detector | Flagged hours | Flag rate | Candidate intervals |
|---|---:|---:|---:|
| Rolling statistical detector | 10,844 | 11.25% | 2,946 |
| Isolation Forest | 957 | 0.99% | 235 |
| LOF | 957 | 0.99% | 533 |
| Two-or-more-detector consensus | 968 | 1.00% | 339 |

Of the 339 consensus intervals, **47 (13.9%)** temporally overlap a Richardson–Cane catalogue interval, and **85 (25.1%)** have a minimum Dst at or below −50 nT. These are contextual associations, not proof of event identity or causation. Because there is no complete independent event/non-event label set, the project does **not** claim accuracy, precision, or recall for real observations.

### Selected visual results

![Agreement between detectors](results/figures/cmp_01_agreement.png)

![Detector comparison scorecard](results/figures/cmp_03_scorecard.png)

![Solar-wind and Dst time series](results/figures/time_series_daily.png)

More EDA, sensitivity, and case-study figures are in [`results/figures/`](results/figures/). Candidate-interval and comparison tables are in [`results/tables/`](results/tables/).

### Matrix exports

Running the EDA step writes:

- [`feature_covariance_matrix.csv`](results/tables/feature_covariance_matrix.csv)
- [`pca_components.csv`](results/tables/pca_components.csv)
- [`pca_projection_scores.csv`](results/tables/pca_projection_scores.csv)
- [`pca_explained_variance.csv`](results/tables/pca_explained_variance.csv)
- [`pca_robust_scaler_parameters.csv`](results/tables/pca_robust_scaler_parameters.csv)

The projection file contains one row per complete feature observation and its five principal-component scores.

## Tech stack

Python 3.10+, pandas, NumPy, SciPy, scikit-learn, Matplotlib, Seaborn, Plotly, Streamlit, and pytest.

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

On macOS/Linux, activate the environment with `source .venv/bin/activate`.

## Quick start

The raw source data are ignored by Git. Download the local OMNI2 snapshot first; use `--proxy` if the NASA endpoint is inaccessible directly:

```powershell
python scripts/02_download_omni.py --proxy
python scripts/03_prepare_dataset.py
python scripts/04_run_eda.py
python scripts/05_run_detectors.py
```

The EDA step exports the covariance and PCA matrices. Continue to generate interval interpretations, sensitivity results, figures, and the report:

```powershell
python scripts/06_download_icme_catalogue.py
python scripts/07_interpret_events.py
python scripts/09_sensitivity_analysis.py
python scripts/10_plot_comparison.py
python scripts/08_build_report.py
```

The ICME catalogue is an optional reference for post-detection cross-checking; it is not a detector input. Without it, the OMNI2-based processing, matrix exports, and anomaly detectors can still run.

## Dashboard

After data preparation and detector/catalogue steps, start the interactive explorer:

```powershell
streamlit run app/streamlit_app.py
```

The dashboard lets users select a detector and date range, view speed/density/magnetic-field/Dst time series with anomalous observations highlighted, compare methods, and inspect grouped candidate intervals.

## Potential applications

- Explore unusual historical solar-wind intervals for space-weather research.
- Prioritize candidate intervals for expert review against event catalogues and geomagnetic conditions.
- Compare how transparent statistical baselines and unsupervised models respond to the same observations.

These are research-screening uses; the current system is not validated for operational alerts or forecasting.

## Project structure

```text
app/                  Streamlit anomaly explorer
configs/              Study window and feature configuration
data/
  external/           Optional event-reference catalogue
  processed/          Cleaned, context, and model-ready datasets
  raw/                Downloaded source data (ignored by Git)
notebooks/            Exploratory notebooks
reports/              Generated scientific report
results/
  figures/            EDA, detector, comparison, and case-study visuals
  tables/             Detection results, catalogues, and exported matrices
scripts/              Pipeline command-line entry points
src/                  Reusable preprocessing, EDA, detector, and quality modules
tests/                Automated unit tests
```

## Testing

Run the automated tests from the repository root:

```powershell
python -m pytest -q
```

The suite covers preprocessing, detector behavior, OMNI fill-value handling, and covariance/PCA exports.

## Limitations and roadmap

- Hourly averages can smooth short-lived shocks and other transients.
- Statistical thresholds and ML contamination settings affect flag counts; contamination is a modeling choice, not event prevalence.
- ICME catalogue overlap and Dst association provide context only. The catalogue is incomplete and Dst coincidence does not establish causation.
- There is no complete labeled dataset, so real-world confusion matrices and supervised classification metrics are not available.
- The project is historical anomaly screening, not real-time forecasting.

**Implemented:** local OMNI2 acquisition, preprocessing, statistical and ML detectors, interval catalogues, sensitivity/comparison analyses, covariance/PCA exports, visualizations, report, and dashboard.

**Potential next steps:** evaluate Matrix Profile methods, add more event catalogues, and develop independently labeled validation data. Any confusion-matrix metrics should be limited to explicitly labeled validation experiments unless reliable observational labels become available.

## Contributors

- **Prashant** — project author; workflow design, implementation, analysis, and documentation.

## Acknowledgements and references

- NASA CDAWeb HAPI, dataset [`OMNI2_H0_MRG1HR`](https://cdaweb.gsfc.nasa.gov/hapi/).
- Richardson and Cane near-Earth ICME catalogue, [DOI: 10.7910/DVN/C2MHTH](https://doi.org/10.7910/DVN/C2MHTH).
- WDC Kyoto Dst index is embedded in the selected OMNI2 dataset as `DST1800`; no separate Dst measurement file is used by this pipeline.

## License

This project is released under the [MIT License](LICENSE).
