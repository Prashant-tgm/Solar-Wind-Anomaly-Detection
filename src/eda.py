"""Exploratory summaries and figures for the prepared dataset."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.decomposition import PCA
from sklearn.preprocessing import RobustScaler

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
    table_dir: str | Path | None = None,
) -> dict[str, Path]:
    """Save EDA figures, summary tables, covariance, and PCA matrix exports."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    table_dir = Path(table_dir) if table_dir is not None else output_dir
    table_dir.mkdir(parents=True, exist_ok=True)
    data = frame.copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True)
    available = [name for name in (*solar_features, "dst") if name in data.columns]
    paths: dict[str, Path] = {}

    stats = descriptive_statistics(data, available)
    stats_path = output_dir / "eda_summary.csv"
    stats.to_csv(stats_path, index=False)
    paths["summary"] = stats_path

    correlations = data[available].corr(method="spearman")
    correlation_path = table_dir / "spearman_correlations.csv"
    correlations.to_csv(correlation_path)
    paths["correlations"] = correlation_path

    # Export interpretable matrix artifacts from the five detector features only.
    # Dst is retained as context and deliberately excluded from covariance/PCA.
    matrix_data = data[list(solar_features)].dropna()
    if matrix_data.empty:
        raise ValueError("Cannot export covariance/PCA matrices: no complete feature rows.")

    covariance_path = table_dir / "feature_covariance_matrix.csv"
    matrix_data.cov().to_csv(covariance_path)
    paths["covariance_matrix"] = covariance_path

    scaler = RobustScaler()
    scaled = scaler.fit_transform(matrix_data)
    pca = PCA(n_components=len(solar_features), svd_solver="full")
    projected = pca.fit_transform(scaled)
    components = pd.DataFrame(
        pca.components_,
        index=[f"PC{i}" for i in range(1, len(solar_features) + 1)],
        columns=list(solar_features),
    )
    components.index.name = "component"
    components_path = table_dir / "pca_components.csv"
    components.to_csv(components_path)
    paths["pca_components"] = components_path

    projection = pd.DataFrame(
        projected,
        columns=[f"PC{i}" for i in range(1, len(solar_features) + 1)],
        index=matrix_data.index,
    )
    projection.insert(0, "timestamp", data.loc[matrix_data.index, "timestamp"].to_numpy())
    projection_path = table_dir / "pca_projection_scores.csv"
    projection.to_csv(projection_path, index=False)
    paths["pca_projection_scores"] = projection_path

    explained = pd.DataFrame(
        {
            "component": [f"PC{i}" for i in range(1, len(solar_features) + 1)],
            "explained_variance": pca.explained_variance_,
            "explained_variance_ratio": pca.explained_variance_ratio_,
            "cumulative_explained_variance_ratio": np.cumsum(pca.explained_variance_ratio_),
            "n_complete_rows": len(matrix_data),
        }
    )
    explained_path = table_dir / "pca_explained_variance.csv"
    explained.to_csv(explained_path, index=False)
    paths["pca_explained_variance"] = explained_path

    scaler_params = pd.DataFrame(
        {"feature": list(solar_features), "robust_center": scaler.center_, "robust_scale": scaler.scale_}
    )
    scaler_path = table_dir / "pca_robust_scaler_parameters.csv"
    scaler_params.to_csv(scaler_path, index=False)
    paths["pca_scaler_parameters"] = scaler_path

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
