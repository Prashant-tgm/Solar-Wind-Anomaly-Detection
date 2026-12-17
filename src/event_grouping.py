"""Convert point-level anomaly flags into candidate intervals."""

from __future__ import annotations

import pandas as pd


def group_anomalies(
    frame: pd.DataFrame,
    flag_column: str,
    timestamp_column: str = "timestamp",
    allowed_gap_hours: int = 1,
    minimum_duration_hours: int = 1,
) -> pd.DataFrame:
    """Group flagged observations into contiguous candidate intervals."""
    required = {timestamp_column, flag_column}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    flagged = frame.loc[frame[flag_column].fillna(False)].copy()
    if flagged.empty:
        return pd.DataFrame(
            columns=["event_id", "start", "end", "duration_hours", "points"]
        )

    flagged[timestamp_column] = pd.to_datetime(flagged[timestamp_column], utc=True)
    flagged = flagged.sort_values(timestamp_column)
    gap = flagged[timestamp_column].diff().dt.total_seconds().div(3600)
    # Two flagged points one cadence apart have zero missing hours between them.
    # Bridge at most ``allowed_gap_hours`` intervening unflagged observations.
    group_id = gap.gt(allowed_gap_hours + 1).cumsum()
    intervals = (
        flagged.assign(_group=group_id)
        .groupby("_group", as_index=False)
        .agg(
            start=(timestamp_column, "min"),
            end=(timestamp_column, "max"),
            points=(timestamp_column, "size"),
        )
    )
    intervals["duration_hours"] = (
        (intervals["end"] - intervals["start"]).dt.total_seconds().div(3600) + 1
    )
    intervals = intervals.loc[intervals["duration_hours"] >= minimum_duration_hours].copy()
    intervals.insert(0, "event_id", range(1, len(intervals) + 1))
    return intervals.reset_index(drop=True)

