# Solar-Wind Anomaly Detection â€” Results

## Executive summary

This project analyzes one hourly NASA OMNI2 dataset containing both solar-wind
observations and embedded Dst. The detector inputs are solar-wind speed, proton
density, proton temperature, IMF magnitude, and GSM Bz. Dst and the ICME
catalogue are excluded from the detector feature matrix and used only afterward
for context and cross-checking.

The processed analysis spans **2010-01-01 00:30:00+00:00 to 2020-12-31 22:30:00+00:00**. The selected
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

| column | rows | missing | missing_percent |
|---|---|---|---|
| vsw | 96421.00 | 16.00 | 0.02 |
| np | 96421.00 | 680.00 | 0.71 |
| tp | 96421.00 | 153.00 | 0.16 |
| b_mag | 96421.00 | 7.00 | 0.01 |
| bz_gsm | 96421.00 | 33.00 | 0.03 |
| dst | 96421.00 | 0.00 | 0.00 |

## Exploratory statistics

Robustly skewed positive quantities are summarized with median and quantiles;
the plots include time series, distributions, and Spearman correlations.
Correlation is descriptive and does not imply causation.

| parameter | count | 50% | 1% | 99% | missing |
|---|---|---|---|---|---|
| vsw | 96405.00 | 393.00 | 281.00 | 680.00 | 16.00 |
| np | 95741.00 | 4.90 | 1.00 | 24.20 | 680.00 |
| tp | 96268.00 | 59475.00 | 10089.67 | 357749.23 | 153.00 |
| b_mag | 96414.00 | 4.70 | 1.80 | 14.90 | 7.00 |
| bz_gsm | 96388.00 | -0.10 | -7.50 | 7.20 | 33.00 |
| dst | 96421.00 | -8.00 | -67.00 | 16.00 | 0.00 |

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

| detector | flagged_points | flagged_percent | candidate_intervals | median_interval_hours |
|---|---|---|---|---|
| statistical_flag | 10844.00 | 11.25 | 2946.00 | 2.00 |
| robust_any_flag | 12052.00 | 12.50 | 1680.00 | 4.00 |
| iqr_any_flag | 16160.00 | 16.76 | 2121.00 | 3.00 |
| isolation_flag | 957.00 | 0.99 | 235.00 | 3.00 |
| lof_flag | 957.00 | 0.99 | 533.00 | 1.00 |
| detector_union_flag | 11651.00 | 12.08 | 3201.00 | 2.00 |
| detector_consensus_flag | 968.00 | 1.00 | 339.00 | 2.00 |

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

| method | setting | flagged_points | candidate_intervals | median_interval_hours |
|---|---|---|---|---|
| global_robust_score | abs(score)>=3.0 | 16967.00 | 2016.00 | 4.00 |
| rolling_median_MAD | abs(score)>=3.0 | 15335.00 | 4075.00 | 2.00 |
| global_robust_score | abs(score)>=3.5 | 12052.00 | 1680.00 | 4.00 |
| rolling_median_MAD | abs(score)>=3.5 | 10844.00 | 2946.00 | 2.00 |
| global_robust_score | abs(score)>=4.0 | 8688.00 | 1403.00 | 3.00 |
| rolling_median_MAD | abs(score)>=4.0 | 8179.00 | 2284.00 | 2.00 |
| global_robust_score | abs(score)>=5.0 | 4984.00 | 935.00 | 3.00 |
| rolling_median_MAD | abs(score)>=5.0 | 4888.00 | 1405.00 | 2.00 |
| IsolationForest | top_0.500%_score | 479.00 | 135.00 | 3.00 |
| IsolationForest | top_1.000%_score | 957.00 | 235.00 | 3.00 |
| IsolationForest | top_2.000%_score | 1914.00 | 384.00 | 3.00 |
| LOF | top_0.500%_score | 479.00 | 280.00 | 1.00 |
| LOF | top_1.000%_score | 957.00 | 533.00 | 1.00 |
| LOF | top_2.000%_score | 1914.00 | 1003.00 | 1.00 |

## Catalogue and geomagnetic context

| detector | intervals | icme_overlaps | icme_overlap_percent | intervals_with_dst_le_minus50 |
|---|---|---|---|---|
| detector_consensus_flag | 339.00 | 47.00 | 13.86 | 85.00 |
| detector_union_flag | 3201.00 | 169.00 | 5.28 | 206.00 |
| iqr_any_flag | 2121.00 | 167.00 | 7.87 | 218.00 |
| isolation_flag | 235.00 | 53.00 | 22.55 | 81.00 |
| lof_flag | 533.00 | 43.00 | 8.07 | 67.00 |
| robust_any_flag | 1680.00 | 152.00 | 9.05 | 207.00 |
| statistical_flag | 2946.00 | 136.00 | 4.62 | 174.00 |

An ICME overlap indicates temporal coincidence with the Richardson/Cane
catalogue, not proof that an anomaly is an ICME. The catalogue does not cover
all solar-wind structures. Dst <= -50 nT is reported as storm-level context;
coincidence does not establish that an interval caused the geomagnetic response.
For individual candidates, consult `results/tables/catalogue_crossmatch.csv` and
`results/tables/dst_association_candidates.csv`.

## Candidate case studies for manual review

The following intervals were selected reproducibly to represent different
detector/context situations. They are review targets, not automatically
classified solar-wind structures. Case-study plots show all five solar-wind
parameters and Dst in a window around each interval.

| case_id | case_type | detector | start | end | duration_hours | icme_overlap_hours | dst_min | screening_evidence |
|---|---|---|---|---|---|---|---|---|
| CS01 | catalogue-matched candidate | detector_consensus_flag | 2012-06-16 20:30:00+00:00 | 2012-06-17 10:30:00+00:00 | 15.00 | 11.50 | -49.00 | overlaps Richardson-Cane ICME interval; sustained high-speed-flow signature; HSS candidate for review; strong southward GSM Bz within interval |
| CS02 | Dst-associated candidate | detector_consensus_flag | 2015-06-22 18:30:00+00:00 | 2015-06-23 06:30:00+00:00 | 13.00 | 4.50 | -198.00 | overlaps Richardson-Cane ICME interval; sustained high-speed-flow signature; HSS candidate for review; strong southward GSM Bz within interval; storm-level Dst context within interval |
| CS03 | ML-only candidate | isolation_flag | 2015-12-20 12:30:00+00:00 | 2015-12-21 02:30:00+00:00 | 15.00 | 14.00 | -166.00 | overlaps Richardson-Cane ICME interval; strong southward GSM Bz within interval; storm-level Dst context within interval |
| CS04 | statistical-only candidate | statistical_flag | 2014-04-05 11:30:00+00:00 | 2014-04-06 14:30:00+00:00 | 28.00 | 16.50 | -15.00 | overlaps Richardson-Cane ICME interval; sustained high-speed-flow signature; HSS candidate for review |
| CS05 | unresolved consensus candidate | detector_consensus_flag | 2010-01-04 09:30:00+00:00 | 2010-01-04 14:30:00+00:00 | 6.00 | 0.00 | -5.00 | unclassified candidate; inspect parameter evolution and data quality |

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
.\.venv\Scripts\Activate.ps1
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

