"""Build a concise, data-driven Markdown project report."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"
REPORT = ROOT / "reports" / "final_report.md"


def markdown_table(frame: pd.DataFrame, columns: list[str], digits: int = 2) -> str:
    display = frame[columns].copy()
    for column in display.select_dtypes(include="number"):
        display[column] = display[column].map(
            lambda value: f"{value:.{digits}f}" if pd.notna(value) else ""
        )
    headers = list(display.columns)
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    lines.extend("| " + " | ".join(map(str, row)) + " |" for row in display.itertuples(index=False, name=None))
    return "\n".join(lines)


def main() -> None:
    stats = pd.read_csv(FIGURES / "eda_summary.csv")
    quality = pd.read_csv(TABLES / "preprocessing_quality.csv")
    comparison = pd.read_csv(TABLES / "detector_comparison.csv")
    physical = pd.read_csv(TABLES / "physical_context_summary.csv")
    sensitivity = pd.read_csv(TABLES / "sensitivity_analysis.csv")
    cases = pd.read_csv(TABLES / "case_studies.csv")
    scores = pd.read_csv(TABLES / "detector_scores.csv", parse_dates=["timestamp"])

    coverage_start = scores["timestamp"].min()
    coverage_end = scores["timestamp"].max()
    measurement_columns = ["vsw", "np", "tp", "b_mag", "bz_gsm", "dst"]
    solar_missing = quality.loc[quality["column"].isin(measurement_columns)]
    report = f"""# Solar-Wind Anomaly Detection — Results

## Executive summary

This project analyzes one hourly NASA OMNI2 dataset containing both solar-wind
observations and embedded Dst. The detector inputs are solar-wind speed, proton
density, proton temperature, IMF magnitude, and GSM Bz. Dst and the ICME
catalogue are excluded from the detector feature matrix and used only afterward
for context and cross-checking.

The processed analysis spans **{coverage_start} to {coverage_end}**. The selected
point-anomaly baselines identify different populations: the two ML methods each
flag about 1% of complete feature rows under their configured contamination,
whereas the transparent statistical methods flag a larger fraction. These are
candidate unusual observations, not verified solar events.

## Data and processing

- **NASA CDAWeb OMNI2:** hourly `OMNI2_H0_MRG1HR`; |B|, GSM Bz, proton
  temperature, proton number density, plasma speed, and embedded `DST1800`.
- **Richardson/Cane ICME catalogue:** 544 intervals in the retrieved source;
  cross-matching uses temporal interval overlap only.
- All OMNI2 variables share hourly UTC bin-midpoint timestamps (`HH:30:00`); no
  separate Dst dataset or time join is used.
- The OMNI HAPI metadata description of Dst coverage appears stale; retrieved
  values cover the selected period. Missingness is measured from the actual
  downloaded file and omitted hourly grid records remain missing.
- OMNI quality fill values become missing values. No interpolation is used for
  modelling.

### Missingness in the single OMNI2 dataset

{markdown_table(solar_missing, ["column", "rows", "missing", "missing_percent"])}

## Exploratory statistics

Robustly skewed positive quantities are summarized with median and quantiles;
the plots include time series, distributions, and Spearman correlations.
Correlation is descriptive and does not imply causation.

{markdown_table(stats, ["parameter", "count", "50%", "1%", "99%", "missing"])}

Figures: `results/figures/time_series_daily.png`,
`results/figures/distributions.png`, and
`results/figures/correlation_heatmap.png`.

## Detector comparison

Statistical detectors use per-variable global robust scores, IQR fences, and a
49-hour rolling median/MAD baseline at a 3.5 score threshold. Multivariate
models use the same five solar-wind features after robust scaling:
Isolation Forest (`contamination=0.01`, 200 trees, seed 42) and LOF
(`n_neighbors=20`, `contamination=0.01`). Candidate intervals merge detections
with at most one intervening unflagged hourly record.

{markdown_table(comparison, ["detector", "flagged_points", "flagged_percent", "candidate_intervals", "median_interval_hours"])}

The methods have different score distributions and assumptions, so raw counts
are not a direct accuracy ranking. No complete labelled set of event and
non-event hours exists; classification accuracy, precision, and recall are
therefore not claimed. The consensus rule is a screening aid, not a validated
classifier.

### Sensitivity to settings

These experiments vary statistical score thresholds and the tail percentage
used for the ML score ranking. They show how candidate counts depend on
analysis choices; they do not select a "best" setting in the absence of
independent labels.

{markdown_table(sensitivity, ["method", "setting", "flagged_points", "candidate_intervals", "median_interval_hours"])}

## Catalogue and geomagnetic context

{markdown_table(physical, ["detector", "intervals", "icme_overlaps", "icme_overlap_percent", "intervals_with_dst_le_minus50"])}

An ICME overlap indicates temporal coincidence with the Richardson/Cane
catalogue, not proof that an anomaly is an ICME. The catalogue does not cover
all solar-wind structures. Dst <= -50 nT is reported as storm-level context;
coincidence does not establish that an interval caused the geomagnetic response.
For individual candidates, consult `catalogue_crossmatch.csv` and
`dst_association_candidates.csv`.

## Candidate case studies for manual review

The following intervals were selected reproducibly to represent different
detector/context situations. They are review targets, not automatically
classified solar-wind structures. Case-study plots show all five solar-wind
parameters and Dst in a window around each interval.

{markdown_table(cases, ["case_id", "case_type", "detector", "start", "end", "duration_hours", "icme_overlap_hours", "dst_min", "screening_evidence"])}

Figures are saved in `results/figures/case_studies/`.

## Interpretation and limitations

1. Solar wind is non-stationary. Global outlier thresholds can flag regime
   changes as well as unusual events; rolling baselines are sensitive to window
   size and local variability.
2. Contamination in the ML detectors is a modelling setting, not the real
   fraction of physical events.
3. Hourly averaging can smooth short-lived shocks.
4. Dst is an outcome/context index, not a feature in the anomaly models.
5. Catalogue matches are incomplete evidence. Event attribution requires
   examination of all parameter signatures, quality information, timing
   conventions, and (where available) additional catalogues.
6. This is historical anomaly detection, not a real-time forecasting system.

## Reproduction

Activate the environment and execute, in order:

```powershell
.\\.venv\\Scripts\\Activate.ps1
python scripts/03_prepare_dataset.py
python scripts/04_run_eda.py
python scripts/05_run_detectors.py
python scripts/07_interpret_events.py
python scripts/09_sensitivity_analysis.py
python scripts/08_build_report.py
```

The ICME source can be refreshed with `python scripts/06_download_icme_catalogue.py`.
The NASA data download script is `scripts/02_download_omni.py`.

## Sources

- NASA CDAWeb HAPI, dataset `OMNI2_H0_MRG1HR`.
- OMNI2 `DST1800` is the Dst parameter carried within the NASA dataset; it is
  used as context only.
- Richardson and Cane near-Earth ICME catalogue, DOI
  [10.7910/DVN/C2MHTH](https://doi.org/10.7910/DVN/C2MHTH).
"""
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(report, encoding="utf-8")
    print(f"Wrote {REPORT}")


if __name__ == "__main__":
    main()
