"""Run the baseline statistical and unsupervised anomaly detectors."""

from __future__ import annotations

from pathlib import Path
import sys
from time import perf_counter

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import SOLAR_WIND_FEATURES  # noqa: E402
from src.event_grouping import group_anomalies  # noqa: E402
from src.ml_detection import isolation_forest_flags, lof_flags  # noqa: E402
from src.statistical_detection import add_statistical_flags  # noqa: E402

OUTPUT = ROOT / "results" / "tables"
DETECTORS = [
    "statistical_flag",
    "robust_any_flag",
    "iqr_any_flag",
    "isolation_flag",
    "lof_flag",
    "detector_union_flag",
    "detector_consensus_flag",
]


def _intervals_with_summary(frame: pd.DataFrame, flag_name: str) -> pd.DataFrame:
    intervals = group_anomalies(
        frame,
        flag_name,
        allowed_gap_hours=1,
        minimum_duration_hours=1,
    )
    if intervals.empty:
        return intervals

    enriched = []
    timestamps = pd.to_datetime(frame["timestamp"], utc=True)
    for row in intervals.itertuples(index=False):
        event_start = pd.Timestamp(row.start)
        event_end = pd.Timestamp(row.end)
        mask = timestamps.between(event_start, event_end)
        subset = frame.loc[mask]
        record = row._asdict()
        for feature in SOLAR_WIND_FEATURES:
            record[f"{feature}_max"] = subset[feature].max()
            record[f"{feature}_min"] = subset[feature].min()
        record["dst_min"] = subset["dst"].min()
        record["dst_mean"] = subset["dst"].mean()
        record["detector_agreement"] = int(
            subset[["isolation_flag", "lof_flag", "statistical_flag"]].any(axis=0).sum()
        )
        enriched.append(record)
    return pd.DataFrame(enriched)


def main() -> None:
    source = ROOT / "data" / "processed" / "solar_wind_with_dst.csv"
    frame = pd.read_csv(source, parse_dates=["timestamp"])
    frame = frame.sort_values("timestamp").reset_index(drop=True)

    started = perf_counter()
    frame = add_statistical_flags(
        frame,
        SOLAR_WIND_FEATURES,
        threshold=3.5,
        rolling_window=49,
    )
    print(f"Statistical detectors completed in {perf_counter() - started:.1f}s")

    started = perf_counter()
    frame = isolation_forest_flags(
        frame,
        SOLAR_WIND_FEATURES,
        contamination=0.01,
        random_state=42,
    )
    print(f"Isolation Forest completed in {perf_counter() - started:.1f}s")

    started = perf_counter()
    frame = lof_flags(
        frame,
        SOLAR_WIND_FEATURES,
        contamination=0.01,
        neighbors=20,
    )
    print(f"LOF completed in {perf_counter() - started:.1f}s")

    robust_flags = [f"{name}_robust_flag" for name in SOLAR_WIND_FEATURES]
    iqr_flags = [f"{name}_iqr_flag" for name in SOLAR_WIND_FEATURES]
    frame["robust_any_flag"] = frame[robust_flags].any(axis=1)
    frame["iqr_any_flag"] = frame[iqr_flags].any(axis=1)
    frame["detector_union_flag"] = frame[
        ["statistical_flag", "isolation_flag", "lof_flag"]
    ].any(axis=1)
    frame["detector_consensus_flag"] = (
        frame[["statistical_flag", "isolation_flag", "lof_flag"]].sum(axis=1) >= 2
    )

    OUTPUT.mkdir(parents=True, exist_ok=True)
    score_columns = [
        "timestamp",
        "dst",
        *SOLAR_WIND_FEATURES,
        *[column for column in frame if column.endswith("_score")],
        *[column for column in frame if column.endswith("_flag")],
    ]
    frame[score_columns].to_csv(OUTPUT / "detector_scores.csv", index=False)

    comparison_rows = []
    all_intervals = []
    for detector in DETECTORS:
        intervals = _intervals_with_summary(frame, detector)
        intervals.insert(0, "detector", detector)
        all_intervals.append(intervals)
        comparison_rows.append(
            {
                "detector": detector,
                "flagged_points": int(frame[detector].sum()),
                "flagged_percent": float(frame[detector].mean() * 100),
                "candidate_intervals": len(intervals),
                "median_interval_hours": (
                    float(intervals["duration_hours"].median()) if len(intervals) else 0.0
                ),
            }
        )

    pd.DataFrame(comparison_rows).to_csv(OUTPUT / "detector_comparison.csv", index=False)
    nonempty_intervals = [item for item in all_intervals if not item.empty]
    if nonempty_intervals:
        pd.concat(nonempty_intervals, ignore_index=True).to_csv(
            OUTPUT / "anomaly_catalogue.csv", index=False
        )
    else:
        pd.DataFrame().to_csv(OUTPUT / "anomaly_catalogue.csv", index=False)

    flags = frame[["statistical_flag", "isolation_flag", "lof_flag"]].astype(bool)
    agreement = pd.DataFrame(index=flags.columns, columns=flags.columns, dtype=float)
    for left in flags:
        for right in flags:
            union = (flags[left] | flags[right]).sum()
            agreement.loc[left, right] = (
                float((flags[left] & flags[right]).sum() / union) if union else 1.0
            )
    agreement.to_csv(OUTPUT / "detector_jaccard.csv")

    print(pd.DataFrame(comparison_rows).to_string(index=False))
    print(f"Results written to {OUTPUT}")


if __name__ == "__main__":
    main()
