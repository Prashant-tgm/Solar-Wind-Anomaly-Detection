"""Validate Dst carried in the single NASA OMNI2 dataset."""

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.preprocessing import validate_hourly_cadence  # noqa: E402


def main() -> None:
    source = ROOT / "data" / "raw" / "omni2_hourly_2010_2020.csv"
    frame = pd.read_csv(source, parse_dates=["timestamp"])
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True, errors="coerce")
    frame["dst"] = pd.to_numeric(frame["dst"], errors="coerce").mask(lambda values: values == 99999)
    dst = frame[["timestamp", "dst"]].dropna(subset=["timestamp"]).drop_duplicates("timestamp")

    print(f"Source: {source}")
    print("Source dataset: NASA OMNI2_H0_MRG1HR (embedded DST1800)")
    print(f"Rows read: {len(frame):,}")
    print(f"Valid Dst values: {dst['dst'].notna().sum():,}")
    print(f"Coverage: {dst['timestamp'].min()} to {dst['timestamp'].max()}")
    print(f"Cadence diagnostics: {validate_hourly_cadence(dst)}")


if __name__ == "__main__":
    main()

