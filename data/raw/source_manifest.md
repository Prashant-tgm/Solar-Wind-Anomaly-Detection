# Source manifest

## Sole measurement dataset: NASA OMNI2

- **Dataset:** `OMNI2_H0_MRG1HR`
- **Source:** NASA CDAWeb HAPI
- **Endpoint:** `https://cdaweb.gsfc.nasa.gov/hapi/data`
- **Cadence:** 1 hour
- **Requested interval:** 2010-01-01 through 2020-12-31
- **Fields:** solar-wind speed (`V1800`, km/s), proton density (`N1800`,
  cm^-3), proton temperature (`T1800`, K), IMF magnitude (`ABS_B1800`, nT),
  GSM Bz (`BZ_GSM1800`, nT), and embedded Dst (`DST1800`, nT).
- **Timestamp convention:** UTC half-hour midpoint (`HH:30:00`) for all six
  values. The same timestamp is retained for direct alignment; no external Dst
  join is performed.
- **Fill values:** OMNI HAPI metadata values are converted to missing values
  during standardization (`9999` for speed, `999.9` for density and field,
  `9999999` for temperature, `99999` for Dst).
- **Retrieval script:** `scripts/02_download_omni.py`
- **Raw output:** `data/raw/omni2_hourly_2010_2020.csv`
- **Retrieved rows:** 96,421 across the requested period
- **Observed timestamps:** 2010-01-01 00:30 UTC through 2020-12-31 22:30 UTC
- **Dst completeness in the response:** all 96,421 returned records have a
  numeric Dst value; the hourly grid audit accounts for the source's omitted
  edge-hour records and does not interpolate them.
- **Retrieval date:** 2026-12-18
- **Notes:** The environment requires `--proxy` because direct access to NASA
  endpoints may time out. Dst is used only as independent context after
  detection, never as a model feature. Some HAPI metadata text describes gaps
  in Dst coverage, but queries for the study years returned hourly values;
  the downloaded file's actual missingness is audited during preprocessing.

## Optional event reference

The Richardson/Cane ICME catalogue is retained in
`data/external/richardson_cane_icme.csv` solely for post-detection interval
cross-checking. It is not a measurement dataset or a model input. DOI:
`10.7910/DVN/C2MHTH`.

The separately supplied Kyoto Dst file remains unmodified at the project root
as a source artifact but is not used by the single-dataset pipeline.

