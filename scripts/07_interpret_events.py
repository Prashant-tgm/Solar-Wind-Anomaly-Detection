"""Cross-match anomaly intervals with ICMEs and summarize Dst context."""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUTPUT = ROOT / "results" / "tables"
CATALOGUE = ROOT / "data" / "external" / "richardson_cane_icme.csv"
FEATURES = ["vsw", "np", "tp", "b_mag", "bz_gsm", "dst"]
LABELS = {
    "vsw": "Solar-wind speed (km/s)",
    "np": "Proton density (cm^-3)",
    "tp": "Proton temperature (K)",
    "b_mag": "|B| (nT)",
    "bz_gsm": "GSM Bz (nT)",
    "dst": "Dst (nT)",
}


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
                "points": anomaly.points,
                "start": anomaly.start,
                "end": anomaly.end,
                "duration_hours": anomaly.duration_hours,
                "detector_agreement": anomaly.detector_agreement,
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
                    else (
                        "Dst unavailable for interval"
                        if pd.isna(anomaly.dst_min)
                        else "no storm-level Dst in interval"
                    )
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
            intervals_with_dst_le_minus50=("dst_geoeffective_context", lambda values: values.str.startswith("storm-level").sum()),
        )
    )
    summary["icme_overlap_percent"] = summary["icme_overlaps"] / summary["intervals"] * 100
    matched_medians = (
        crossmatch.loc[crossmatch["overlapping_icme"]]
        .groupby("detector")["candidate_overlap_fraction"]
        .median()
        .rename("median_overlap_fraction_when_matched")
    )
    summary = summary.join(matched_medians, on="detector")
    summary.to_csv(OUTPUT / "physical_context_summary.csv", index=False)

    dst_only = crossmatch.loc[
        crossmatch["detector"].isin(["detector_union_flag", "detector_consensus_flag"])
    ].copy()
    dst_only.to_csv(OUTPUT / "dst_association_candidates.csv", index=False)

    case_candidates = []
    consensus = crossmatch.loc[crossmatch["detector"] == "detector_consensus_flag"]
    matched = consensus.loc[consensus["overlapping_icme"]]
    if not matched.empty:
        case_candidates.append(("catalogue-matched candidate", matched.sort_values("icme_overlap_hours").iloc[-1]))

    dst_events = consensus.loc[consensus["dst_min"] <= -50]
    if not dst_events.empty:
        case_candidates.append(("Dst-associated candidate", dst_events.sort_values("dst_min").iloc[0]))

    ml_only = crossmatch.loc[
        crossmatch["detector"].isin(["isolation_flag", "lof_flag"])
        & (crossmatch["detector_agreement"] == 1)
    ]
    if not ml_only.empty:
        case_candidates.append(("ML-only candidate", ml_only.sort_values("duration_hours").iloc[-1]))

    statistical_only = crossmatch.loc[
        (crossmatch["detector"] == "statistical_flag")
        & (crossmatch["detector_agreement"] == 1)
    ]
    if not statistical_only.empty:
        case_candidates.append(
            ("statistical-only candidate", statistical_only.sort_values("duration_hours").iloc[-1])
        )

    unresolved = consensus.loc[
        (~consensus["overlapping_icme"])
        & (consensus["dst_min"].isna() | (consensus["dst_min"] > -50))
    ]
    if not unresolved.empty:
        case_candidates.append(("unresolved consensus candidate", unresolved.iloc[0]))

    observations = pd.read_csv(
        ROOT / "data" / "processed" / "solar_wind_with_dst.csv",
        parse_dates=["timestamp"],
    )
    case_records = []
    case_figure_dir = ROOT / "results" / "figures" / "case_studies"
    case_figure_dir.mkdir(parents=True, exist_ok=True)
    for index, (case_type, event) in enumerate(case_candidates, start=1):
        case_id = f"CS{index:02d}"
        record = event.to_dict()
        record["case_id"] = case_id
        record["case_type"] = case_type
        record["figure"] = f"results/figures/case_studies/{case_id}.png"
        case_records.append(record)

        start = pd.Timestamp(event["start"]) - pd.Timedelta(hours=24)
        end = pd.Timestamp(event["end"]) + pd.Timedelta(hours=24)
        subset = observations.loc[observations["timestamp"].between(start, end)]
        figure, axes = plt.subplots(len(FEATURES), 1, figsize=(13, 12), sharex=True)
        for axis, feature in zip(axes, FEATURES):
            axis.plot(subset["timestamp"], subset[feature], linewidth=0.8, color="#176B87")
            axis.axvspan(event["start"], event["end"], alpha=0.2, color="#e63946")
            axis.set_ylabel(LABELS[feature])
            axis.grid(alpha=0.2)
        figure.suptitle(f"{case_id}: {case_type} — {event['start']} to {event['end']}")
        figure.tight_layout()
        figure.savefig(case_figure_dir / f"{case_id}.png", dpi=140, bbox_inches="tight")
        plt.close(figure)

    pd.DataFrame(case_records).to_csv(OUTPUT / "case_studies.csv", index=False)
    print(summary.to_string(index=False))
    print(
        "Interpretation note: temporal overlap and negative Dst indicate context/association; "
        "they do not establish event classification or causality."
    )


if __name__ == "__main__":
    main()
