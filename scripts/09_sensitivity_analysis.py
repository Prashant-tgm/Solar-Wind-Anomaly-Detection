"""Evaluate sensitivity to anomaly-score thresholds and ML contamination."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import SOLAR_WIND_FEATURES  # noqa: E402
from src.event_grouping import group_anomalies  # noqa: E402

TABLES = ROOT / "results" / "tables"


def summarize(frame: pd.DataFrame, flag: pd.Series, method: str, setting: str) -> dict:
    scored = frame[["timestamp"]].copy()
    scored["flag"] = flag.fillna(False).astype(bool).to_numpy()
    intervals = group_anomalies(scored, "flag", allowed_gap_hours=1)
    return {
        "method": method,
        "setting": setting,
        "flagged_points": int(scored["flag"].sum()),
        "flagged_percent": float(scored["flag"].mean() * 100),
        "candidate_intervals": len(intervals),
        "median_interval_hours": (
            float(intervals["duration_hours"].median()) if len(intervals) else 0.0
        ),
    }


def main() -> None:
    frame = pd.read_csv(TABLES / "detector_scores.csv", parse_dates=["timestamp"])
    rows = []

    robust_score_columns = [f"{name}_robust_score" for name in SOLAR_WIND_FEATURES]
    rolling_score_columns = [f"{name}_rolling_score" for name in SOLAR_WIND_FEATURES]
    robust_scores = frame[robust_score_columns].abs().max(axis=1)
    rolling_scores = frame[rolling_score_columns].abs().max(axis=1)
    for threshold in (3.0, 3.5, 4.0, 5.0):
        rows.append(
            summarize(
                frame,
                robust_scores >= threshold,
                "global_robust_score",
                f"abs(score)>={threshold}",
            )
        )
        rows.append(
            summarize(
                frame,
                rolling_scores >= threshold,
                "rolling_median_MAD",
                f"abs(score)>={threshold}",
            )
        )

    for score_column, method in [
        ("isolation_score", "IsolationForest"),
        ("lof_score", "LOF"),
    ]:
        scores = frame[score_column]
        valid = scores.notna()
        for contamination in (0.005, 0.01, 0.02):
            cutoff = scores.loc[valid].quantile(1 - contamination)
            rows.append(
                summarize(
                    frame,
                    valid & scores.ge(cutoff),
                    method,
                    f"top_{contamination:.3%}_score",
                )
            )

    result = pd.DataFrame(rows)
    result.to_csv(TABLES / "sensitivity_analysis.csv", index=False)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
