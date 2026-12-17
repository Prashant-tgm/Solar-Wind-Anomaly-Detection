"""Input/output helpers for source and processed datasets."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


def read_hapi_csv(path: str | Path, value_name: str = "value") -> tuple[pd.DataFrame, dict[str, Any]]:
    """Read a HAPI CSV with one JSON metadata line followed by data rows."""
    path = Path(path)
    with path.open("r", encoding="utf-8") as handle:
        metadata_line = handle.readline().strip()

    if not metadata_line.startswith("#"):
        raise ValueError(f"Expected HAPI metadata line beginning with '#': {path}")

    metadata = json.loads(metadata_line[1:])
    frame = pd.read_csv(
        path,
        comment="#",
        header=None,
        names=["timestamp", value_name],
    )
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True, errors="coerce")
    frame[value_name] = pd.to_numeric(frame[value_name], errors="coerce")
    parameters = metadata.get("parameters", [])
    value_parameter = next(
        (parameter for parameter in parameters if parameter.get("name") != "Time"),
        None,
    )
    if value_parameter and value_parameter.get("fill") is not None:
        fill_value = pd.to_numeric(value_parameter["fill"], errors="coerce")
        if pd.notna(fill_value):
            frame.loc[frame[value_name] == fill_value, value_name] = pd.NA
    frame = frame.dropna(subset=["timestamp"]).sort_values("timestamp")
    return frame.reset_index(drop=True), metadata


def write_frame(frame: pd.DataFrame, path: str | Path) -> None:
    """Write a dataframe, creating its parent directory when necessary."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)

