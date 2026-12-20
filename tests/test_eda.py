import numpy as np
import pandas as pd

from src.eda import create_eda_outputs


def test_eda_exports_covariance_and_pca_matrices(tmp_path):
    rng = np.random.default_rng(42)
    rows = 40
    frame = pd.DataFrame(
        {
            "timestamp": pd.date_range("2020-01-01", periods=rows, freq="h", tz="UTC"),
            "vsw": rng.normal(400, 30, rows),
            "np": rng.normal(5, 1, rows),
            "tp": rng.normal(100_000, 10_000, rows),
            "b_mag": rng.normal(5, 0.5, rows),
            "bz_gsm": rng.normal(0, 2, rows),
            "dst": rng.normal(-10, 5, rows),
        }
    )
    table_dir = tmp_path / "tables"

    paths = create_eda_outputs(
        frame,
        tmp_path / "figures",
        table_dir=table_dir,
    )

    covariance = pd.read_csv(paths["covariance_matrix"], index_col=0)
    components = pd.read_csv(paths["pca_components"], index_col=0)
    projections = pd.read_csv(paths["pca_projection_scores"])
    explained = pd.read_csv(paths["pca_explained_variance"])

    assert covariance.shape == (5, 5)
    assert list(covariance.columns) == ["vsw", "np", "tp", "b_mag", "bz_gsm"]
    assert components.shape == (5, 5)
    assert "dst" not in components.columns
    assert projections.shape == (rows, 6)  # timestamp plus five PC scores
    assert np.isclose(explained["explained_variance_ratio"].sum(), 1.0)
