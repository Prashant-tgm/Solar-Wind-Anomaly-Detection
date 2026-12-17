"""Quality and coverage summaries for time-series datasets."""

from __future__ import annotations

import pandas as pd


def missingness_report(frame: pd.DataFrame) -> pd.DataFrame:
    """Return row counts, missing counts and missing percentages by column."""
    rows = len(frame)
    return pd.DataFrame(
        {
            "column": frame.columns,
            "rows": rows,
            "missing": [int(frame[column].isna().sum()) for column in frame.columns],
        }
    ).assign(
        missing_percent=lambda result: result["missing"].div(result["rows"]).mul(100)
    )

