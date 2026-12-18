# Submission package — Solar-Wind Anomaly Detection

## Contents

- `Solar_Wind_Anomaly_Detection.ipynb` — compact, self-contained source notebook. It reads the bundled local OMNI2 CSV, processes quality fills, runs statistical and ML detectors, and exports scores, comparison, and candidate intervals. No network is needed to run it.
- `data/omni2_hourly_2010_2020.csv` — local NASA OMNI2 source snapshot (5 solar-wind parameters plus embedded Dst).
- `data/solar_wind_processed.csv` — cleaned hourly table. Dst is retained as context, not used by detectors.
- `results/tables/` — point-level scores and flags, anomaly-interval catalogue, detector comparisons, selected case studies, and physical-context/cross-match tables.
- `results/figures/` — EDA, detector-comparison, and selected-interval figures.
- `comparative_analysis.md` — concise method comparison and interpretation notes.
- `final_report.md` — full methodology, results, limitations, and conclusions.
- `visualization/streamlit_app.py` — interactive date-range/detector explorer demonstration; associated processed data and results are included.

## Run the notebook

Install Python 3.10+ and the dependencies `pandas`, `numpy`, `scikit-learn`, `matplotlib`, and `nbformat` (Jupyter is needed to open/run the notebook). Open the notebook from this directory and run all cells. It writes the processed CSV and notebook-generated tables under `data/` and `results/tables/`.

The original acquisition script is `../scripts/02_download_omni.py`; from the project root use `python scripts/02_download_omni.py --proxy` to refresh the data from NASA CDAWeb HAPI. Network access is only needed for refresh, not for reproducing the bundled analysis.

## Demonstration app

Install `streamlit` and `plotly`, then run from this directory:

```bash
streamlit run visualization/streamlit_app.py
```

This displays solar-wind speed, proton density, magnetic-field strength, and Dst (selected by default), with anomalous observations highlighted. It includes statistical/ML method comparisons, continuous-interval tables with UTC start and end times, and selected case-study plots. Candidate intervals are screening outputs, not physical diagnoses or forecasts.
