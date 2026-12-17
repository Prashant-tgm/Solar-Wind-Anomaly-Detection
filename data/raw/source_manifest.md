# Source manifest

## Supplied Dst dataset

- **File:** `hour_dst_2010-11-01T000000Z_2026-12-01T000000Z.csv`
- **Source:** World Data Center for Geomagnetism, Kyoto
- **Dataset:** Dst Index (Best Available, 1-hour)
- **Cadence:** 1 hour
- **Timestamp convention:** UTC bin centre (`HH:29:30`)
- **Units:** nT
- **Coverage in source:** 2010-11-01 through 2026-11-30
- **Study-window use:** 2010-01-01 through 2020-12-31, limited by available data
- **Resource DOI:** `10.17593/14515-74000`
- **Notes:** The first line is HAPI JSON metadata. The original file is
  immutable and remains at the project root for now.

## Solar-wind data

- **Source:** NASA CDAWeb HAPI
- **Dataset:** `OMNI2_H0_MRG1HR`
- **Endpoint:** `https://cdaweb.gsfc.nasa.gov/hapi/data`
- **Cadence:** 1 hour
- **Selected fields:** `ABS_B1800` (|B|, nT), `BZ_GSM1800` (GSM Bz, nT),
  `T1800` (proton temperature, K), `N1800` (proton density, cm^-3), and
  `V1800` (solar-wind speed, km/s)
- **Timestamp convention:** UTC half-hour midpoint (`HH:30:00`)
- **Requested period:** 2010-01-01 through 2020-12-31
- **Retrieval script:** `scripts/02_download_omni.py`
- **Retrieved rows:** 96,421
- **Retrieved coverage:** 2010-01-01 00:30 UTC through 2020-12-31 22:30 UTC
- **Retrieval date:** 2026-12-17
- **Notes:** NASA HAPI fill values are converted to numeric missing values by
  the downstream processing step. In this environment, the downloader uses the
  `--proxy` option because direct CDAWeb connections time out. The raw download
  is excluded from Git because source data files are large; the script is the
  reproducible acquisition record.

