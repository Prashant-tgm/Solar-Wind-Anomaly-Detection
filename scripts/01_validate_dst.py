"""Validate and export the supplied Dst dataset."""

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import PROCESSED_DIR  # noqa: E402
from src.io import read_hapi_csv, write_frame  # noqa: E402
from src.preprocessing import clean_dst, validate_hourly_cadence  # noqa: E402


def main() -> None:
    source = ROOT / "data" / "raw" / "hour_dst_2010-11-01T000000Z_2026-12-01T000000Z.csv"
    if not source.exists():
        source = ROOT / "hour_dst_2010-11-01T000000Z_2026-12-01T000000Z.csv"
    frame, metadata = read_hapi_csv(source, value_name="dst")
    cleaned = clean_dst(frame)
    output = PROCESSED_DIR / "dst_cleaned.csv"
    write_frame(cleaned, output)

    print(f"Source: {source}")
    print(f"Metadata title: {metadata.get('title')}")
    print(f"Rows read: {len(frame):,}")
    print(f"Rows in 2010–2020 study window: {len(cleaned):,}")
    print(f"Coverage: {cleaned['timestamp'].min()} to {cleaned['timestamp'].max()}")
    print(f"Missing Dst values: {cleaned['dst'].isna().sum():,}")
    print(f"Cadence diagnostics: {validate_hourly_cadence(cleaned)}")
    print(f"Written: {output}")


if __name__ == "__main__":
    main()

