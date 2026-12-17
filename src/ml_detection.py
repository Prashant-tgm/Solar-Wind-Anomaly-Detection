"""Unsupervised multivariate anomaly detectors."""

from __future__ import annotations

import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler


def _complete_rows(frame: pd.DataFrame, features: list[str] | tuple[str, ...]) -> pd.Series:
    return frame[list(features)].notna().all(axis=1)


def isolation_forest_flags(
    frame: pd.DataFrame,
    features: list[str] | tuple[str, ...],
    contamination: float = "auto",
    random_state: int = 42,
) -> pd.DataFrame:
    """Fit Isolation Forest and return scores/flags aligned to the input."""
    result = frame.copy()
    valid = _complete_rows(result, features)
    result["isolation_score"] = pd.NA
    result["isolation_flag"] = False
    if valid.any():
        model = Pipeline(
            [
                ("scaler", RobustScaler()),
                (
                    "detector",
                    IsolationForest(
                        contamination=contamination,
                        random_state=random_state,
                        n_estimators=200,
                    ),
                ),
            ]
        )
        values = result.loc[valid, list(features)]
        model.fit(values)
        estimator = model.named_steps["detector"]
        result.loc[valid, "isolation_score"] = -estimator.score_samples(model.named_steps["scaler"].transform(values))
        result.loc[valid, "isolation_flag"] = estimator.predict(
            model.named_steps["scaler"].transform(values)
        ) == -1
    return result


def lof_flags(
    frame: pd.DataFrame,
    features: list[str] | tuple[str, ...],
    contamination: float = "auto",
    neighbors: int = 20,
) -> pd.DataFrame:
    """Fit Local Outlier Factor and return scores/flags aligned to the input."""
    result = frame.copy()
    valid = _complete_rows(result, features)
    result["lof_score"] = pd.NA
    result["lof_flag"] = False
    if valid.sum() > neighbors:
        values = RobustScaler().fit_transform(result.loc[valid, list(features)])
        detector = LocalOutlierFactor(
            n_neighbors=neighbors,
            contamination=contamination,
        )
        predictions = detector.fit_predict(values)
        result.loc[valid, "lof_score"] = -detector.negative_outlier_factor_
        result.loc[valid, "lof_flag"] = predictions == -1
    return result

