"""Project paths and analysis constants."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = ROOT / "configs"
DATA_DIR = ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"
RESULTS_DIR = ROOT / "results"

SOLAR_WIND_FEATURES = ("vsw", "np", "tp", "b_mag", "bz_gsm")
CONTEXT_FEATURES = ("dst",)

STUDY_START = "2010-01-01T00:00:00Z"
STUDY_END = "2020-12-31T23:00:00Z"

