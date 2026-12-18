import pandas as pd
import pytest

from src.solar_wind import standardize_solar_wind


def test_standardize_solar_wind():
    frame = pd.DataFrame(
        {
            "Time": ["2010-01-01T00:00:00Z"],
            "Speed": [400],
            "Density": [5],
            "Temperature": [100000],
            "B": [4],
            "Bz": [-2],
        }
    )
    result = standardize_solar_wind(
        frame,
        {
            "timestamp": "Time",
            "vsw": "Speed",
            "np": "Density",
            "tp": "Temperature",
            "b_mag": "B",
            "bz_gsm": "Bz",
        },
    )
    assert list(result.columns) == ["timestamp", "vsw", "np", "tp", "b_mag", "bz_gsm"]
    assert result.iloc[0]["vsw"] == 400


def test_standardize_converts_omni_fill_values():
    frame = pd.DataFrame(
        {
            "Time": ["2010-01-01T00:00:00Z"],
            "Speed": [9999],
            "Density": [5],
            "Temperature": [100000],
            "B": [4],
            "Bz": [-2],
        }
    )
    result = standardize_solar_wind(
        frame,
        {
            "timestamp": "Time",
            "vsw": "Speed",
            "np": "Density",
            "tp": "Temperature",
            "b_mag": "B",
            "bz_gsm": "Bz",
        },
    )
    assert pd.isna(result.iloc[0]["vsw"])


def test_standardize_preserves_embedded_dst_context():
    frame = pd.DataFrame(
        {
            "Time": ["2010-11-01T00:30:00Z"],
            "Speed": [400],
            "Density": [5],
            "Temperature": [100000],
            "B": [4],
            "Bz": [-2],
            "Dst": [-35],
        }
    )
    result = standardize_solar_wind(
        frame,
        {
            "timestamp": "Time",
            "vsw": "Speed",
            "np": "Density",
            "tp": "Temperature",
            "b_mag": "B",
            "bz_gsm": "Bz",
            "dst": "Dst",
        },
    )
    assert result.iloc[0]["dst"] == -35


def test_standardize_requires_all_features():
    with pytest.raises(ValueError, match="missing canonical fields"):
        standardize_solar_wind(pd.DataFrame(), {"timestamp": "Time"})

