"""Download and normalize the Richardson/Cane near-Earth ICME catalogue."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import re
import sys

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
SOURCE_URL = "https://izw1.caltech.edu/ACE/ASC/DATA/level3/icmetable2.htm"
OUTPUT = ROOT / "data" / "external" / "richardson_cane_icme.csv"
TIME_FORMAT = "%Y/%m/%d %H%M"


class TableRows(HTMLParser):
    """Extract plain-text cells from HTML table rows."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._in_row = False
        self._in_cell = False
        self._row: list[str] = []
        self._cell: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() == "tr":
            self._in_row = True
            self._row = []
        elif tag.lower() in {"td", "th"} and self._in_row:
            self._in_cell = True
            self._cell = []

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"td", "th"} and self._in_cell:
            self._row.append(" ".join("".join(self._cell).split()))
            self._in_cell = False
        elif tag == "tr" and self._in_row:
            if self._row:
                self.rows.append(self._row)
            self._in_row = False


def parse_event_time(value: str) -> pd.Timestamp:
    """Parse an ICME boundary; return NaT for ellipses or absent values."""
    value = value.replace("\xa0", " ").strip()
    if not value or value in {"...", "&nbsp;"}:
        return pd.NaT
    value = re.sub(r"\s+", " ", value)
    try:
        return pd.to_datetime(value, format=TIME_FORMAT, utc=True)
    except ValueError:
        return pd.NaT


def download_catalogue() -> pd.DataFrame:
    response = requests.get(SOURCE_URL, timeout=60)
    response.raise_for_status()
    parser = TableRows()
    parser.feed(response.text)

    records = []
    for row in parser.rows:
        if len(row) < 18 or not re.match(r"^\d{4}/\d{2}/\d{2}", row[0]):
            continue
        start = parse_event_time(row[1])
        end = parse_event_time(row[2])
        if pd.isna(start) or pd.isna(end):
            continue
        records.append(
            {
                "disturbance_time": parse_event_time(row[0]),
                "icme_start": start,
                "icme_end": end,
                "quality": row[9],
                "speed_change_km_s": pd.to_numeric(row[10], errors="coerce"),
                "icme_speed_km_s": pd.to_numeric(row[11], errors="coerce"),
                "maximum_speed_km_s": pd.to_numeric(row[12], errors="coerce"),
                "magnetic_field_nT": pd.to_numeric(row[13], errors="coerce"),
                "magnetic_cloud": row[14],
                "catalogue_dst_nT": pd.to_numeric(row[15], errors="coerce"),
            }
        )
    return pd.DataFrame(records).drop_duplicates(["icme_start", "icme_end"]).sort_values("icme_start")


def main() -> None:
    catalogue = download_catalogue()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    catalogue.to_csv(OUTPUT, index=False)
    print(f"Saved {len(catalogue)} ICME intervals to {OUTPUT}")
    if not catalogue.empty:
        print(f"Coverage: {catalogue['icme_start'].min()} to {catalogue['icme_end'].max()}")


if __name__ == "__main__":
    sys.exit(main())
