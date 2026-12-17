"""Transparent statistical anomaly detectors."""

from __future__ import annotations

import numpy as np
import pandas as pd


def robust_z_score(series: pd.Series) -> pd.Series:
    """Calculate a median/MAD-based robust z-score."""
    median = series.median()
    mad = (series - median).abs().median()
    if pd.isna(mad) or mad == 0:
        return pd.Series(0.0, index=series.index)
    return 0.6745 * (series - median) / mad


def iqr_flags(series: pd.Series, multiplier: float = 1.5) -> pd.Series:
    """Flag values outside Tukey's IQR fences."""
    q1, q3 = series.quantile([0.25, 0.75])
    spread = q3 - q1
    return ((series < q1 - multiplier * spread) | (series > q3 + multiplier * spread)).fillna(False)


def rolling_mad_score(series: pd.Series, window: int = 49, min_periods: int = 24) -> pd.Series:
    """Calculate a local robust score using rolling median and MAD."""
    median = series.rolling(window, center=True, min_periods=min_periods).median()
    deviation = (series - median).abs()
    mad = deviation.rolling(window, center=True, min_periods=min_periods).median()
    return (0.6745 * (series - median) / mad.replace(0, np.nan)).fillna(0.0)


def add_statistical_flags(
    frame: pd.DataFrame,
    columns: list[str] | tuple[str, ...],
    threshold: float = 3.5,
    rolling_window: int = 49,
) -> pd.DataFrame:
    """Add robust global and rolling anomaly scores and flags."""
    result = frame.copy()
    for column in columns:
        robust_score = robust_z_score(result[column])
        rolling_score = rolling_mad_score(result[column], window=rolling_window)
        result[f"{column}_robust_score"] = robust_score
        result[f"{column}_robust_flag"] = robust_score.abs() >= threshold
        result[f"{column}_rolling_score"] = rolling_score
        result[f"{column}_rolling_flag"] = rolling_score.abs() >= threshold
    flag_columns = [f"{column}_rolling_flag" for column in columns]
    result["statistical_flag"] = result[flag_columns].any(axis=1)
    return result

