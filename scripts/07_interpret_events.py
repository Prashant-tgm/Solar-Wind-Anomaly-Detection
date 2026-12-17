"""Cross-match anomaly intervals with ICMEs and summarize Dst context."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT = ROOT / "results" / "tables"
CATALOGUE = ROOT / "data" / "external" / "richardson_cane_icme.csv"


def overlap_hours(start_a: pd.Timestamp, end_a: pd.Timestamp, start_b: pd.Timestamp, end_b: pd.Timestamp) -> float:
    start = max(start_a, start_b)
    end = min(end_a, end_b)
    return max(0.0, (end - start).total_seconds() / 3600)


def main() -> None:
    anomalies = pd.read_csv(
        OUTPUT / "anomaly_catalogue.csv",
        parse_dates=["start", "end"],
    )
    icmes = pd.read_csv(CATALOGUE, parse_dates=["icme_start", "icme_end"])

    matches = []
    for anomaly in anomalies.itertuples(index=False):
        best_match = None
        best_overlap = 0.0
        for icme in icmes.itertuples(index=False):
            overlap = overlap_hours(anomaly.start, anomaly.end, icme.icme_start, icme.icme_end)
            if overlap > best_overlap:
                best_overlap = overlap
                best_match = icme
        candidate_hours = max(
            1.0,
            (anomaly.end - anomaly.start).total_seconds() / 3600 + 1,
        )
        evidence = []
        if best_match is not None:
            evidence.append("overlaps Richardson-Cane ICME interval")
        if pd.notna(anomaly.vsw_max) and anomaly.vsw_max >= 500 and anomaly.duration_hours >= 12:
            evidence.append("sustained high-speed-flow signature; HSS candidate for review")
        if pd.notna(anomaly.bz_gsm_min) and anomaly.bz_gsm_min <= -10:
            evidence.append("strong southward GSM Bz within interval")
        if pd.notna(anomaly.dst_min) and anomaly.dst_min <= -50:
            evidence.append("storm-level Dst context within interval")
        if not evidence:
            evidence.append("unclassified candidate; inspect parameter evolution and data quality")
        matches.append(
            {
                "detector": anomaly.detector,
                "event_id": anomaly.event_id,
                "start": anomaly.start,
                "end": anomaly.end,
                "duration_hours": anomaly.duration_hours,
                "overlapping_icme": best_match is not None,
                "icme_overlap_hours": best_overlap,
                "candidate_overlap_fraction": best_overlap / candidate_hours,
                "icme_start": best_match.icme_start if best_match else pd.NaT,
                "icme_end": best_match.icme_end if best_match else pd.NaT,
                "icme_quality": best_match.quality if best_match else "",
                "icme_maximum_speed_km_s": best_match.maximum_speed_km_s if best_match else pd.NA,
                "vsw_max": anomaly.vsw_max,
                "np_max": anomaly.np_max,
                "tp_max": anomaly.tp_max,
                "b_mag_max": anomaly.b_mag_max,
                "bz_gsm_min": anomaly.bz_gsm_min,
                "dst_min": anomaly.dst_min,
                "dst_mean": anomaly.dst_mean,
                "screening_evidence": "; ".join(evidence),
                "dst_geoeffective_context": (
                    "storm-level Dst context (<= -50 nT)"
                    if pd.notna(anomaly.dst_min) and anomaly.dst_min <= -50
                    else "no storm-level Dst in interval"
                ),
            }
        )

    crossmatch = pd.DataFrame(matches)
    crossmatch.to_csv(OUTPUT / "catalogue_crossmatch.csv", index=False)

    summary = (
        crossmatch.groupby("detector", as_index=False)
        .agg(
            intervals=("event_id", "count"),
            icme_overlaps=("overlapping_icme", "sum"),
            median_icme_overlap_fraction=("candidate_overlap_fraction", "median"),
            intervals_with_dst_le_minus50=("dst_geoeffective_context", lambda values: values.str.startswith("storm-level").sum()),
        )
    )
    summary["icme_overlap_percent"] = summary["icme_overlaps"] / summary["intervals"] * 100
    summary.to_csv(OUTPUT / "physical_context_summary.csv", index=False)

    dst_only = crossmatch.loc[
        crossmatch["detector"].isin(["detector_union_flag", "detector_consensus_flag"])
    ].copy()
    dst_only.to_csv(OUTPUT / "dst_association_candidates.csv", index=False)
    print(summary.to_string(index=False))
    print(
        "Interpretation note: temporal overlap and negative Dst indicate context/association; "
        "they do not establish event classification or causality."
    )


if __name__ == "__main__":
    main()
