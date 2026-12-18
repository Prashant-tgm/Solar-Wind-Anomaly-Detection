"""Interactive browser for solar-wind anomaly candidates."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "solar_wind_processed.csv"
SCORES_PATH = ROOT / "results" / "tables" / "detector_scores.csv"
CATALOGUE_PATH = ROOT / "results" / "tables" / "anomaly_catalogue.csv"
COMPARISON_PATH = ROOT / "results" / "tables" / "detector_comparison.csv"
CASES_PATH = ROOT / "results" / "tables" / "case_studies.csv"

FEATURES = {
    "vsw": "Solar-wind speed (km/s)",
    "np": "Proton density (cm^-3)",
    "tp": "Proton temperature (K)",
    "b_mag": "|B| (nT)",
    "bz_gsm": "GSM Bz (nT)",
    "dst": "Dst (nT)",
}
FLAG_COLUMNS = [
    "statistical_flag",
    "isolation_flag",
    "lof_flag",
    "detector_union_flag",
    "detector_consensus_flag",
]


@st.cache_data
def load_data():
    observations = pd.read_csv(DATA_PATH, parse_dates=["timestamp"])
    scores = pd.read_csv(SCORES_PATH, parse_dates=["timestamp"])
    catalogue = pd.read_csv(CATALOGUE_PATH, parse_dates=["start", "end"])
    comparison = pd.read_csv(COMPARISON_PATH)
    cases = pd.read_csv(CASES_PATH, parse_dates=["start", "end"])
    return observations, scores, catalogue, comparison, cases


st.set_page_config(page_title="Solar-Wind Anomaly Explorer", layout="wide")
st.title("Solar-Wind Anomaly Explorer")
st.caption("Historical anomaly candidates, not event diagnoses or forecasts.")

required = [DATA_PATH, SCORES_PATH, CATALOGUE_PATH, COMPARISON_PATH, CASES_PATH]
if not all(path.exists() for path in required):
    st.error("Required processed data and results are included in the submission bundle.")
    st.stop()

observations, scores, catalogue, comparison, cases = load_data()
available_detectors = [column for column in FLAG_COLUMNS if column in scores]
detector = st.sidebar.selectbox("Detection view", available_detectors, index=4)
start_min = observations["timestamp"].min().date()
end_max = observations["timestamp"].max().date()
date_range = st.sidebar.date_input(
    "UTC date range",
    value=(start_min, end_max),
    min_value=start_min,
    max_value=end_max,
)
if len(date_range) != 2:
    st.stop()

start = pd.Timestamp(date_range[0], tz="UTC")
end = pd.Timestamp(date_range[1], tz="UTC") + pd.Timedelta(days=1)
view = observations.loc[observations["timestamp"].between(start, end)].copy()
score_view = scores.loc[scores["timestamp"].between(start, end)].copy()
flagged = score_view.loc[score_view[detector].fillna(False)]

left, middle, right = st.columns(3)
left.metric("Hours shown", f"{len(view):,}")
middle.metric("Flagged hours", f"{len(flagged):,}")
right.metric("Flag rate", f"{100 * len(flagged) / max(1, len(score_view)):.2f}%")

selected_columns = st.multiselect(
    "Time-series parameters",
    list(FEATURES),
    default=["vsw", "np", "b_mag", "dst"],
    format_func=lambda key: FEATURES[key],
)

figure = make_subplots(
    rows=max(1, len(selected_columns)),
    cols=1,
    shared_xaxes=True,
    vertical_spacing=0.025,
    subplot_titles=[FEATURES[column] for column in selected_columns],
)
for row, column in enumerate(selected_columns, start=1):
    figure.add_trace(
        go.Scattergl(
            x=view["timestamp"],
            y=view[column],
            name=FEATURES[column],
            mode="lines",
            line={"width": 1},
        ),
        row=row,
        col=1,
    )
    selected_flags = score_view.loc[score_view[detector].fillna(False)]
    if not selected_flags.empty:
        anomaly_values = selected_flags[["timestamp", column]].merge(
            view[["timestamp", column]],
            on="timestamp",
            how="inner",
            suffixes=("_score", "_observed"),
        )
        figure.add_trace(
            go.Scattergl(
                x=anomaly_values["timestamp"],
                y=anomaly_values[f"{column}_observed"],
                name=f"{detector}: {FEATURES[column]}",
                mode="markers",
                marker={"size": 5, "color": "#e63946"},
                showlegend=row == 1,
            ),
            row=row,
            col=1,
        )
figure.update_layout(height=max(500, 210 * len(selected_columns)), hovermode="x unified")
st.plotly_chart(figure, width="stretch")

st.subheader("Candidate intervals")
intervals = catalogue.loc[
    (catalogue["detector"] == detector)
    & (catalogue["end"] >= start)
    & (catalogue["start"] < end)
]
columns = [
    name
    for name in [
        "event_id",
        "start",
        "end",
        "duration_hours",
        "points",
        "detector_agreement",
        "dst_min",
        "vsw_max",
        "np_max",
        "tp_max",
        "b_mag_max",
        "bz_gsm_min",
    ]
    if name in intervals
]
interval_view = intervals[columns].sort_values("start").rename(
    columns={
        "start": "Start time (UTC)",
        "end": "End time (UTC)",
        "duration_hours": "Duration (h)",
        "points": "Anomalous observations",
        "detector_agreement": "Detector agreement",
        "dst_min": "Minimum Dst (nT)",
        "vsw_max": "Maximum speed (km/s)",
        "np_max": "Maximum density (cm^-3)",
        "tp_max": "Maximum temperature (K)",
        "b_mag_max": "Maximum |B| (nT)",
        "bz_gsm_min": "Minimum GSM Bz (nT)",
    }
)
st.dataframe(interval_view, width="stretch", hide_index=True)
st.caption(
    "The interval summary includes start and end times in UTC, duration, detector "
    "agreement, solar-wind extremes, and minimum Dst."
)
st.info(
    "Catalogue overlap is supporting evidence only. Dst is shown as geomagnetic context "
    "and was not included in the anomaly-model features."
)

st.divider()
overview_tab, comparison_tab, cases_tab = st.tabs(
    ["Project overview", "Detector comparison", "Selected case studies"]
)

with overview_tab:
    st.subheader("Dataset and analysis summary")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Study period", "2010–2020")
    c2.metric("Hourly observations", f"{len(observations):,}")
    c3.metric("Dst coverage", f"{100 * observations['dst'].notna().mean():.1f}%")
    c4.metric("Candidate intervals", f"{len(catalogue):,}")
    st.write(
        "The detector features are solar-wind speed, proton density, proton "
        "temperature, |B|, and GSM Bz. Dst is from the same OMNI2 dataset and is "
        "used only as geomagnetic context."
    )
    st.caption(
        "Anomaly flags are screening candidates. The catalogue is incomplete, "
        "and coincidence does not establish event attribution or causality."
    )

with comparison_tab:
    st.subheader("Statistical vs. machine-learning methods")
    family_filter = st.selectbox("Detector family", ["All methods", "Statistical", "Machine learning"])
    shown = comparison.copy()
    shown["family"] = shown["detector"].map(
        lambda name: (
            "Machine learning"
            if any(token in name.lower() for token in ["isolation", "lof"])
            else "Statistical"
            if any(token in name.lower() for token in ["statistical", "robust", "iqr"])
            else "Combined"
        )
    )
    if family_filter == "Statistical":
        shown = shown[shown["family"] == "Statistical"]
    elif family_filter == "Machine learning":
        shown = shown[shown["family"] == "Machine learning"]
    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.caption("Flagged observations (%)")
        rate_chart = go.Figure()
        for family, group in shown.groupby("family"):
            rate_chart.add_trace(
                go.Bar(
                    x=group["detector"],
                    y=group["flagged_percent"],
                    name=family,
                    hovertemplate="%{x}<br>%{y:.2f}% flagged<extra></extra>",
                )
            )
        rate_chart.update_layout(
            barmode="group",
            xaxis_title="Detection method",
            yaxis_title="Flagged observations (%)",
            height=360,
            margin={"b": 110},
        )
        st.plotly_chart(rate_chart, width="stretch")
    with chart_right:
        st.caption("Continuous candidate intervals")
        interval_chart = go.Figure()
        for family, group in shown.groupby("family"):
            interval_chart.add_trace(
                go.Bar(
                    x=group["detector"],
                    y=group["candidate_intervals"],
                    name=family,
                    hovertemplate="%{x}<br>%{y} intervals<extra></extra>",
                )
            )
        interval_chart.update_layout(
            barmode="group",
            xaxis_title="Detection method",
            yaxis_title="Candidate intervals",
            height=360,
            margin={"b": 110},
        )
        st.plotly_chart(interval_chart, width="stretch")
    metric_cols = [
        column for column in
        ["detector", "flagged_points", "flagged_percent", "candidate_intervals", "median_interval_hours"]
        if column in shown
    ]
    st.dataframe(
        shown[metric_cols].rename(
            columns={
                "detector": "Method",
                "flagged_points": "Flagged hours",
                "flagged_percent": "Flag rate (%)",
                "candidate_intervals": "Intervals",
                "median_interval_hours": "Median duration (h)",
            }
        ),
        width="stretch",
        hide_index=True,
    )
    st.caption(
        "Flag counts are not an accuracy ranking: methods use different assumptions, "
        "and no complete independently labelled event set is available."
    )

with cases_tab:
    st.subheader("Selected intervals for manual review")
    if cases.empty:
        st.info("No selected case studies are available.")
    else:
        case_id = st.selectbox("Case study", cases["case_id"].tolist())
        case = cases.loc[cases["case_id"] == case_id].iloc[0]
        st.markdown(f"**{case['case_type']}** · {case['start']} to {case['end']}")
        left, middle, right = st.columns(3)
        left.metric("Duration", f"{case['duration_hours']:.0f} h")
        middle.metric("Minimum Dst", f"{case['dst_min']:.0f} nT")
        right.metric("ICME catalogue overlap", "Yes" if case["overlapping_icme"] else "No")
        st.write(case["screening_evidence"])
        case_figure = ROOT / "results" / "figures" / "case_studies" / f"{case_id}.png"
        if case_figure.exists():
            st.image(str(case_figure), caption=f"{case_id}: context around the candidate interval")
        else:
            st.warning(f"Case-study plot not found: {case_figure.name}")
