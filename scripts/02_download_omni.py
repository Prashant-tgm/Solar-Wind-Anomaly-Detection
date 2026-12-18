"""Download hourly OMNI solar-wind data from NASA CDAWeb HAPI.

The optional proxy is useful in restricted networks where the CDAWeb host
cannot be reached directly. It still retrieves the requested data from the
NASA CDAWeb HAPI endpoint.
"""

from __future__ import annotations

import argparse
import csv
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
NASA_HAPI = "https://cdaweb.gsfc.nasa.gov/hapi/data"
JINA_PROXY = "https://r.jina.ai/http://cdaweb.gsfc.nasa.gov/hapi/data"
OUTPUT_COLUMNS = ["timestamp", "b_mag", "bz_gsm", "tp", "np", "vsw", "dst"]


def fetch_year(
    year: int,
    session: requests.Session,
    use_proxy: bool = False,
    attempts: int = 4,
) -> pd.DataFrame:
    """Fetch one calendar year of the selected OMNI HAPI parameters."""
    start = f"{year}-01-01T00:00:00Z"
    end = f"{year}-12-31T23:00:00Z"
    query = {
        "id": "OMNI2_H0_MRG1HR",
        "time.min": start,
        "time.max": end,
        "parameters": "Time,ABS_B1800,BZ_GSM1800,T1800,N1800,V1800,DST1800",
        "format": "csv",
    }
    endpoint = JINA_PROXY if use_proxy else NASA_HAPI
    response = None
    for attempt in range(1, attempts + 1):
        try:
            response = session.get(endpoint, params=query, timeout=180)
            response.raise_for_status()
            break
        except requests.RequestException:
            if attempt == attempts:
                raise
            wait_seconds = 5 * attempt
            print(f"  Temporary download failure; retrying in {wait_seconds}s...")
            time.sleep(wait_seconds)
    assert response is not None

    rows: list[list[str]] = []
    for line in response.text.splitlines():
        line = line.strip()
        if not line or not line[0].isdigit():
            continue
        values = next(csv.reader([line]))
        if len(values) == len(OUTPUT_COLUMNS):
            rows.append(values)

    if not rows:
        raise RuntimeError(f"No data rows returned for {year}")
    frame = pd.DataFrame(rows, columns=OUTPUT_COLUMNS)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True, errors="coerce")
    for column in OUTPUT_COLUMNS[1:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame.dropna(subset=["timestamp"]).drop_duplicates("timestamp")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-year", type=int, default=2010)
    parser.add_argument("--end-year", type=int, default=2020)
    parser.add_argument("--proxy", action="store_true")
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=ROOT / "data" / "raw" / "omni_yearly_with_dst",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data" / "raw" / "omni2_hourly_2010_2020.csv",
    )
    args = parser.parse_args()

    frames = []
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    with requests.Session() as session:
        session.headers["User-Agent"] = "helios-research-project/0.1"
        for year in range(args.start_year, args.end_year + 1):
            cache_file = args.cache_dir / f"omni_{year}.csv"
            if cache_file.exists():
                print(f"Reading cached NASA OMNI {year}...")
                frames.append(pd.read_csv(cache_file, parse_dates=["timestamp"]))
                continue
            print(f"Downloading NASA OMNI {year}...")
            year_frame = fetch_year(year, session, use_proxy=args.proxy)
            year_frame.to_csv(cache_file, index=False)
            frames.append(year_frame)

    result = (
        pd.concat(frames, ignore_index=True)
        .sort_values("timestamp")
        .drop_duplicates("timestamp")
        .reset_index(drop=True)
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)
    print(f"Wrote {len(result):,} rows to {args.output}")
    print(f"Coverage: {result['timestamp'].min()} to {result['timestamp'].max()}")


if __name__ == "__main__":
    main()

