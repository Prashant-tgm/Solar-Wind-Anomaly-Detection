"""Create cleaned solar-wind, context-joined and model-ready datasets."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import PROCESSED_DIR, RESULTS_DIR, SOLAR_WIND_FEATURES  # noqa: E402
from src.io import read_hapi_csv, write_frame  # noqa: E402
from src.preprocessing import align_context, clean_dst, validate_hourly_cadence  # noqa: E402
from src.quality import missingness_report  # noqa: E402
from src.solar_wind import standardize_solar_wind  # noqa: E402


def main() -> None:
    solar_path = ROOT / "data" / "raw" / "omni_hourly_2010_2020.csv"
    dst_path = ROOT / "data" / "raw" / "hour_dst_2010-11-01T000000Z_2026-12-01T000000Z.csv"

    solar_raw = pd.read_csv(solar_path)
    identity_map = {column: column for column in ["timestamp", *SOLAR_WIND_FEATURES]}
    solar = standardize_solar_wind(solar_raw, identity_map)

    dst_raw, _ = read_hapi_csv(dst_path, value_name="dst")
    dst = clean_dst(dst_raw)
    combined = align_context(solar, dst)
    combined = combined.loc[combined["dst"].notna()].reset_index(drop=True)

    model_ready = combined[["timestamp", *SOLAR_WIND_FEATURES]].dropna().reset_index(drop=True)
    write_frame(solar, PROCESSED_DIR / "solar_wind_cleaned.csv")
    write_frame(combined, PROCESSED_DIR / "solar_wind_with_dst.csv")
    write_frame(model_ready, PROCESSED_DIR / "solar_wind_model_ready.csv")

    quality = missingness_report(combined)
    quality.to_csv(RESULTS_DIR / "tables" / "preprocessing_quality.csv", index=False)
    print(f"Solar-wind rows: {len(solar):,}")
    print(f"Aligned rows with Dst: {len(combined):,}")
    print(f"Complete model rows: {len(model_ready):,}")
    print(f"Solar cadence: {validate_hourly_cadence(solar)}")
    print(f"Maximum Dst offset: {combined['dst_offset_minutes'].max():.2f} minutes")


if __name__ == "__main__":
    main()

