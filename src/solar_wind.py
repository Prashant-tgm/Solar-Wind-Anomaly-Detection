"""Canonical loading helpers for hourly solar-wind observations."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import SOLAR_WIND_FEATURES


def standardize_solar_wind(
    frame: pd.DataFrame,
    column_map: dict[str, str],
) -> pd.DataFrame:
    """Convert source-specific solar-wind names to canonical project names.

    ``column_map`` maps canonical names to source names, for example
    ``{"timestamp": "Time", "vsw": "V", "np": "Np"}``.
    """
    required = {"timestamp", *SOLAR_WIND_FEATURES}
    missing = required.difference(column_map)
    if missing:
        raise ValueError(f"Column map is missing canonical fields: {sorted(missing)}")

    source_columns = list(column_map.values())
    missing_source = set(source_columns).difference(frame.columns)
    if missing_source:
        raise ValueError(f"Solar-wind frame is missing source columns: {sorted(missing_source)}")

    result = frame[source_columns].rename(
        columns={source: canonical for canonical, source in column_map.items()}
    )
    result["timestamp"] = pd.to_datetime(result["timestamp"], utc=True, errors="coerce")
    for column in SOLAR_WIND_FEATURES:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    result = (
        result.dropna(subset=["timestamp"])
        .drop_duplicates("timestamp")
        .sort_values("timestamp")
        .reset_index(drop=True)
    )
    return result


def load_solar_wind_csv(
    path: str | Path,
    column_map: dict[str, str],
    **read_csv_kwargs,
) -> pd.DataFrame:
    """Read and standardize a solar-wind CSV."""
    frame = pd.read_csv(path, **read_csv_kwargs)
    return standardize_solar_wind(frame, column_map)

