"""Exploratory summaries and figures for the prepared dataset."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from .config import SOLAR_WIND_FEATURES

DISPLAY_NAMES = {
    "vsw": "Solar-wind speed (km/s)",
    "np": "Proton density (cm^-3)",
    "tp": "Proton temperature (K)",
    "b_mag": "|B| (nT)",
    "bz_gsm": "GSM Bz (nT)",
    "dst": "Dst (nT)",
}


def descriptive_statistics(frame: pd.DataFrame, columns: list[str] | tuple[str, ...]) -> pd.DataFrame:
    """Create a robust descriptive-statistics table."""
    result = frame[list(columns)].describe(
        percentiles=[0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]
    ).T
    result.insert(0, "missing", frame[list(columns)].isna().sum())
    result.index.name = "parameter"
    return result.reset_index()


def create_eda_outputs(
    frame: pd.DataFrame,
    output_dir: str | Path,
    solar_features: tuple[str, ...] = SOLAR_WIND_FEATURES,
) -> dict[str, Path]:
    """Save summary tables, time-series panels and distributions."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    data = frame.copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True)
    available = [name for name in (*solar_features, "dst") if name in data.columns]
    paths: dict[str, Path] = {}

    stats = descriptive_statistics(data, available)
    stats_path = output_dir / "eda_summary.csv"
    stats.to_csv(stats_path, index=False)
    paths["summary"] = stats_path

    correlations = data[available].corr(method="spearman")
    correlation_path = output_dir / "spearman_correlations.csv"
    correlations.to_csv(correlation_path)
    paths["correlations"] = correlation_path

    plot_data = data.set_index("timestamp")[available].resample("D").median()
    figure, axes = plt.subplots(len(available), 1, figsize=(15, 2.5 * len(available)), sharex=True)
    if len(available) == 1:
        axes = [axes]
    for axis, column in zip(axes, available):
        axis.plot(plot_data.index, plot_data[column], linewidth=0.55, color="#176B87")
        axis.set_ylabel(DISPLAY_NAMES.get(column, column))
        axis.grid(alpha=0.25)
    axes[-1].set_xlabel("UTC time (daily median)")
    figure.suptitle("Solar-wind observations and geomagnetic context", y=1.002)
    figure.tight_layout()
    time_path = output_dir / "time_series_daily.png"
    figure.savefig(time_path, dpi=160, bbox_inches="tight")
    plt.close(figure)
    paths["time_series"] = time_path

    figure, axes = plt.subplots(len(available), 1, figsize=(10, 2.4 * len(available)))
    if len(available) == 1:
        axes = [axes]
    for axis, column in zip(axes, available):
        values = data[column].dropna()
        if column in {"np", "tp", "vsw", "b_mag"}:
            values = values[values > 0]
            axis.set_xscale("log")
        sns.histplot(values, bins=60, ax=axis, color="#1C7293")
        axis.set_title(DISPLAY_NAMES.get(column, column))
        axis.grid(alpha=0.2)
    figure.tight_layout()
    distribution_path = output_dir / "distributions.png"
    figure.savefig(distribution_path, dpi=160, bbox_inches="tight")
    plt.close(figure)
    paths["distributions"] = distribution_path

    figure, axis = plt.subplots(figsize=(8, 6))
    sns.heatmap(correlations, annot=True, fmt=".2f", center=0, cmap="vlag", square=True, ax=axis)
    axis.set_title("Spearman rank correlations")
    figure.tight_layout()
    corr_plot_path = output_dir / "correlation_heatmap.png"
    figure.savefig(corr_plot_path, dpi=160, bbox_inches="tight")
    plt.close(figure)
    paths["correlation_plot"] = corr_plot_path
    return paths
