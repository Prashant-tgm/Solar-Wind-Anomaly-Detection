"""Data cleaning and timestamp alignment utilities."""

from __future__ import annotations

import pandas as pd

from .config import STUDY_END, STUDY_START


def clean_dst(
    frame: pd.DataFrame,
    start: str = STUDY_START,
    end: str = STUDY_END,
) -> pd.DataFrame:
    """Clean hourly Dst data and restrict it to the selected study window."""
    required = {"timestamp", "dst"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Dst frame is missing columns: {sorted(missing)}")

    result = frame.copy()
    result["timestamp"] = pd.to_datetime(result["timestamp"], utc=True, errors="coerce")
    result["dst"] = pd.to_numeric(result["dst"], errors="coerce")
    result = result.dropna(subset=["timestamp"]).drop_duplicates("timestamp")
    result = result.sort_values("timestamp")
    result = result.set_index("timestamp").loc[start:end].reset_index()
    return result


def validate_hourly_cadence(frame: pd.DataFrame) -> dict[str, int | float]:
    """Return basic timestamp continuity diagnostics for a timestamped frame."""
    if "timestamp" not in frame:
        raise ValueError("Frame must contain a timestamp column")
    timestamps = pd.to_datetime(frame["timestamp"], utc=True).sort_values()
    deltas = timestamps.diff().dropna().dt.total_seconds().div(3600)
    return {
        "rows": int(len(frame)),
        "duplicate_timestamps": int(timestamps.duplicated().sum()),
        "one_hour_gaps": int((deltas == 1).sum()),
        "non_one_hour_gaps": int((deltas != 1).sum()),
        "maximum_gap_hours": float(deltas.max()) if not deltas.empty else 0.0,
    }


def align_context(
    solar_wind: pd.DataFrame,
    dst: pd.DataFrame,
    tolerance: str | pd.Timedelta = "31min",
) -> pd.DataFrame:
    """Join Dst to solar-wind rows using a documented nearest-time tolerance."""
    left = solar_wind.copy()
    right = dst[["timestamp", "dst"]].rename(columns={"timestamp": "dst_timestamp"}).copy()
    left["timestamp"] = pd.to_datetime(left["timestamp"], utc=True)
    right["dst_timestamp"] = pd.to_datetime(right["dst_timestamp"], utc=True)
    left = left.sort_values("timestamp")
    right = right.sort_values("dst_timestamp")
    result = pd.merge_asof(
        left,
        right,
        left_on="timestamp",
        right_on="dst_timestamp",
        direction="nearest",
        tolerance=pd.Timedelta(tolerance),
    )
    result["dst_offset_minutes"] = (
        result["timestamp"] - result["dst_timestamp"]
    ).dt.total_seconds().abs().div(60)
    return result

