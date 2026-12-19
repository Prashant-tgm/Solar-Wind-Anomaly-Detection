import pandas as pd, numpy as np, streamlit as st, plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Solar-wind anomaly explorer", layout="wide")
VARS = ["Vsw", "Np", "Tp", "Bmag", "Bz", "Dst"]; UN = dict(Vsw="km/s", Np="cm-3", Tp="K", Bmag="nT", Bz="nT", Dst="nT")

@st.cache_data
def load():
    sw = pd.read_csv(ROOT / "data/processed/solar_wind_with_dst.csv", index_col=0, parse_dates=True)
    fl = pd.read_csv(ROOT / "results/anomaly_flags_pointlevel.csv", index_col=0, parse_dates=True)
    cat = pd.read_csv(ROOT / "results/anomaly_catalogue.csv", parse_dates=["start_utc", "end_utc"])
    return sw, fl, cat
sw, fl, cat = load()
dets = [c[5:] for c in fl.columns if c.startswith("flag_")]

st.title("Solar-wind anomaly explorer")
with st.sidebar:
    st.header("Filters")
    d0, d1 = st.date_input("Date range", (sw.index.min().date(), sw.index.max().date()))
    pick = st.multiselect("Detectors", dets, default=[d for d in dets if d in ("stat_rolling_mad", "ml_iforest")] or dets[:2])
    min_dur = st.slider("Minimum duration [h]", 1, int(cat.duration_hours.max()), 1)
    only_icme = st.checkbox("Catalogue-matched only"); only_geo = st.checkbox("Geoeffective only (Dst below threshold)")
c = cat[(cat.start_utc.dt.date >= d0) & (cat.end_utc.dt.date <= d1) & (cat.duration_hours >= min_dur)]
if only_icme: c = c[c.icme_match.fillna("") != ""]
if only_geo: c = c[c.geoeffective]
if pick: c = c[c.detectors_triggered.fillna("").apply(lambda s: any(p in s.split(", ") for p in pick))]
m1, m2, m3, m4 = st.columns(4)
m1.metric("Candidate intervals", len(c)); m2.metric("Geoeffective", int(c.geoeffective.sum())); m3.metric("Catalogue-matched", int((c.icme_match.fillna("") != "").sum())); m4.metric("Median duration [h]", float(c.duration_hours.median()) if len(c) else 0)

def stack(t0, t1, shade=None):
    w = sw.loc[t0:t1]; f = fl.loc[t0:t1]
    fig = make_subplots(rows=6, cols=1, shared_xaxes=True, vertical_spacing=0.02, subplot_titles=[f"{v} [{UN[v]}]" for v in VARS])
    for i, v in enumerate(VARS, 1):
        step = max(1, len(w) // 20000)
        fig.add_trace(go.Scattergl(x=w.index[::step], y=w[v].iloc[::step], mode="lines", line=dict(width=1, color="#444"), showlegend=False), row=i, col=1)
        if v == "Dst": continue
        for d in pick:
            m = f["flag_" + d].astype(bool)
            fig.add_trace(go.Scattergl(x=w.index[m], y=w.loc[m, v], mode="markers", marker=dict(size=5, symbol="circle" if d.startswith("stat") else "triangle-up", color="#257de0" if d.startswith("stat") else "#f47230"), name=d, legendgroup=d, showlegend=(i == 1)), row=i, col=1)
        if v in ("Np", "Tp"): fig.update_yaxes(type="log", row=i, col=1)
    if shade: fig.add_vrect(x0=shade[0], x1=shade[1], fillcolor="#6a4ce2", opacity=0.15, line_width=0)
    fig.update_layout(height=900, template="plotly_white", legend=dict(orientation="h", y=1.04), margin=dict(l=50, r=10, t=70, b=20)); return fig

tab1, tab2, tab3 = st.tabs(["Timeline", "Event explorer", "Interval table"])
with tab1: st.plotly_chart(stack(pd.Timestamp(d0, tz="UTC"), pd.Timestamp(d1, tz="UTC") + pd.Timedelta(days=1)), use_container_width=True)
with tab2:
    if len(c) == 0: st.info("No intervals match the filters.")
    else:
        ev = st.selectbox("Event", c.event_id.tolist()); r = c[c.event_id == ev].iloc[0]
        st.write(f"**{r.interpretation}**  (confidence: {r.confidence}) | duration {r.duration_hours} h | min Dst {r.minimum_dst:.0f} nT | detectors: {r.detectors_triggered}")
        st.caption(str(r.evidence_notes)); st.plotly_chart(stack(r.start_utc - pd.Timedelta(days=2), r.end_utc + pd.Timedelta(days=3), (r.start_utc, r.end_utc)), use_container_width=True)
with tab3:
    st.dataframe(c[["event_id", "start_utc", "end_utc", "duration_hours", "detectors_triggered", "peak_vsw", "peak_np", "peak_tp", "peak_bmag", "minimum_bz_gsm", "minimum_dst", "icme_match", "interpretation", "confidence"]], use_container_width=True)
    st.download_button("Download filtered catalogue (CSV)", c.to_csv(index=False), "anomaly_catalogue_filtered.csv")
