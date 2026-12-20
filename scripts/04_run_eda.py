"""Generate exploratory statistics and figures."""

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.eda import create_eda_outputs  # noqa: E402
from src.config import RESULTS_DIR  # noqa: E402


def main() -> None:
    source = ROOT / "data" / "processed" / "solar_wind_with_dst.csv"
    frame = pd.read_csv(source, parse_dates=["timestamp"])
    paths = create_eda_outputs(
        frame,
        ROOT / "results" / "figures",
        table_dir=RESULTS_DIR / "tables",
    )
    for label, path in paths.items():
        print(f"{label}: {path}")


if __name__ == "__main__":
    main()
