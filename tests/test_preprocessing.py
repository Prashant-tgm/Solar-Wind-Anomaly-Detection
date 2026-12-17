import pandas as pd

from src.preprocessing import clean_dst, validate_hourly_cadence


def test_clean_dst_filters_study_window_and_sorts():
    frame = pd.DataFrame(
        {
            "timestamp": [
                "2021-01-01T00:29:30Z",
                "2010-01-01T00:29:30Z",
                "2010-01-01T00:29:30Z",
            ],
            "dst": [1, -5, -5],
        }
    )
    cleaned = clean_dst(frame)
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["dst"] == -5


def test_validate_hourly_cadence():
    frame = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(
                ["2010-01-01T00:00:00Z", "2010-01-01T01:00:00Z", "2010-01-01T03:00:00Z"],
                utc=True,
            )
        }
    )
    diagnostics = validate_hourly_cadence(frame)
    assert diagnostics["rows"] == 3
    assert diagnostics["non_one_hour_gaps"] == 1

