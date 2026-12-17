import pandas as pd

from src.event_grouping import group_anomalies
from src.statistical_detection import robust_z_score


def test_robust_z_score_is_centered():
    scores = robust_z_score(pd.Series([1, 2, 3, 4, 10]))
    assert scores.iloc[-1] > scores.iloc[-2]


def test_group_anomalies_merges_allowed_gap():
    frame = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(
                [
                    "2010-01-01T00:00:00Z",
                    "2010-01-01T01:00:00Z",
                    "2010-01-01T02:00:00Z",
                ],
                utc=True,
            ),
            "flag": [True, True, True],
        }
    )
    intervals = group_anomalies(frame, "flag", allowed_gap_hours=1)
    assert len(intervals) == 1
    assert intervals.iloc[0]["duration_hours"] == 3


def test_group_anomalies_bridges_one_unflagged_hour():
    frame = pd.DataFrame(
        {
            "timestamp": pd.to_datetime(
                [
                    "2010-01-01T00:00:00Z",
                    "2010-01-01T02:00:00Z",
                ],
                utc=True,
            ),
            "flag": [True, True],
        }
    )
    intervals = group_anomalies(frame, "flag", allowed_gap_hours=1)
    assert len(intervals) == 1
    assert intervals.iloc[0]["duration_hours"] == 3
    assert intervals.iloc[0]["points"] == 2

