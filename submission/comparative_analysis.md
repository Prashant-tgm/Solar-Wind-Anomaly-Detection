# Comparative analysis of detection techniques

The same five solar-wind inputs (speed, proton density, proton temperature, IMF magnitude, and GSM Bz) were screened with transparent statistical methods and multivariate unsupervised models. Embedded OMNI2 Dst was reserved for geomagnetic context.

| Method | Family | Main behavior | Strengths | Important limitations |
|---|---|---|---|---|
| Rolling median/MAD (49 h, threshold 3.5) | Statistical, univariate per feature | Flags departures from a local robust baseline; 10,844 flagged points (11.25%) in the configured run | Explainable; adapts to slowly changing local conditions | Sensitive to window/threshold; flags per-feature deviations and may mark regime transitions |
| Global robust score / IQR | Statistical, univariate | Broad tail screening; counts vary with threshold and fence choice | Simple, fast, interpretable | Global distributions are non-stationary; extremes and distribution shifts can be conflated |
| Isolation Forest (1% contamination) | ML, multivariate | Flags 957 points (0.99%) and 235 grouped intervals | Captures unusual combinations without labels; repeatable seeded run | Contamination sets an expected flag fraction, not true event prevalence |
| Local Outlier Factor (20 neighbors, 1%) | ML, multivariate | Flags 957 points (0.99%) and 533 intervals | Detects locally sparse feature-space points | Neighborhood sensitivity; fragmentation into short intervals; computationally heavier |
| Union / consensus | Combined screening | Union: 11,651 points and 3,201 intervals; ≥2-detector consensus: 968 points and 339 intervals | Union favors sensitivity; consensus produces a narrower review list | Neither rule is a validated classifier; method disagreement is substantial |

Counts differ because statistical and ML methods define unusualness differently; raw flagged totals are not an accuracy ranking. No complete independent label set exists, so accuracy, precision, and recall are not asserted. Sensitivity experiments in `final_report.md` show candidate counts change with thresholds and contamination.

## Selected candidate intervals

- **CS01 — 2012-06-16/17, consensus, catalogue overlap:** elevated speed, strong southward Bz, and an overlapping Richardson–Cane interval make this a plausible ICME/HSS-related candidate for detailed review. Minimum Dst was −49 nT, so it did not meet the report's −50 nT contextual threshold.
- **CS02 — 2015-06-22/23, consensus, Dst-associated:** strong southward Bz and Dst minimum −198 nT coincided with the candidate; it also overlaps an ICME catalogue interval. This is geoeffective context, not proof the detected interval caused the storm.
- **CS03 — 2015-12-20/21, Isolation-Forest-only:** overlaps a catalogue interval and has Dst minimum −166 nT, but did not meet consensus. Its disagreement highlights that the chosen multivariate geometry affects which structures are surfaced.
- **CS04 — 2014-04-05/06, statistical-only:** sustained elevated speed and catalogue overlap, but relatively quiet Dst (minimum −15 nT); statistical deviation alone is not evidence of a geomagnetic storm.
- **CS05 — 2010-01-04, unresolved consensus:** no catalogue overlap and quiet Dst. Treat as an unexplained candidate requiring inspection of data quality and parameter evolution.

Plots for each case are in `results/figures/CS01.png` through `CS05.png`. The catalogue match is temporal association only; the reference catalogue is incomplete, and hourly averages can smooth short transients.
