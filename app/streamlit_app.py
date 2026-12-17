"""Interactive browser for solar-wind anomaly candidates."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "solar_wind_with_dst.csv"
SCORES_PATH = ROOT / "results" / "tables" / "detector_scores.csv"
CATALOGUE_PATH = ROOT / "results" / "tables" / "anomaly_catalogue.csv"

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
    return observations, scores, catalogue


st.set_page_config(page_title="Solar-Wind Anomaly Explorer", layout="wide")
st.title("Solar-Wind Anomaly Explorer")
st.caption("Historical anomaly candidates, not event diagnoses or forecasts.")

required = [DATA_PATH, SCORES_PATH, CATALOGUE_PATH]
if not all(path.exists() for path in required):
    st.error("Run scripts 03, 05 and 07 before launching the dashboard.")
    st.stop()

observations, scores, catalogue = load_data()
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
    default=["vsw", "b_mag", "bz_gsm", "dst"],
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
st.plotly_chart(figure, use_container_width=True)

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
st.dataframe(intervals[columns].sort_values("start"), use_container_width=True, hide_index=True)
st.info(
    "Catalogue overlap is supporting evidence only. Dst is shown as geomagnetic context "
    "and was not included in the anomaly-model features."
)
