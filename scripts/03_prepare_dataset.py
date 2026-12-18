"""Create cleaned solar-wind, context-joined and model-ready datasets."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import PROCESSED_DIR, RESULTS_DIR, SOLAR_WIND_FEATURES  # noqa: E402
from src.io import write_frame  # noqa: E402
from src.preprocessing import validate_hourly_cadence  # noqa: E402
from src.quality import missingness_report  # noqa: E402
from src.solar_wind import standardize_solar_wind  # noqa: E402


def main() -> None:
    source_path = ROOT / "data" / "raw" / "omni2_hourly_2010_2020.csv"

    raw = pd.read_csv(source_path)
    column_map = {column: column for column in ["timestamp", *SOLAR_WIND_FEATURES, "dst"]}
    combined = standardize_solar_wind(raw, column_map)
    solar = combined[["timestamp", *SOLAR_WIND_FEATURES]].copy()

    model_ready = combined[["timestamp", *SOLAR_WIND_FEATURES]].dropna().reset_index(drop=True)
    write_frame(solar, PROCESSED_DIR / "solar_wind_cleaned.csv")
    write_frame(combined, PROCESSED_DIR / "solar_wind_with_dst.csv")
    write_frame(model_ready, PROCESSED_DIR / "solar_wind_model_ready.csv")

    quality = missingness_report(combined)
    quality.to_csv(RESULTS_DIR / "tables" / "preprocessing_quality.csv", index=False)
    print(f"Solar-wind rows: {len(solar):,}")
    print(f"OMNI2 rows with embedded Dst: {combined['dst'].notna().sum():,}")
    print(f"Complete model rows: {len(model_ready):,}")
    print(f"Solar cadence: {validate_hourly_cadence(solar)}")
    print(f"Dst coverage: {combined['dst'].notna().mean():.1%}")


if __name__ == "__main__":
    main()

