import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import FIG_DIR, NAVY, TEAL, AMBER, SLATE
from utils.data_loader import read_csv_safe, national, county_key
from utils.helpers import get_data
from utils.visualizations import style

ui.setup("Child Health", "Childhood immunisation and stunting", "👶")
m, names, prof = get_data()
c = st.columns(2)
ui.kpi(c[0], "Fully immunised", ui.pct(national("immunisation_weighted_pct")), f"children aged 12–23 months (n={int(national('immunisation_children', 0)):,})")
ui.kpi(c[1], "Stunted", ui.pct(national("stunting_weighted_pct")), f"children aged 0–35 months (n={int(national('stunting_children', 0)):,})", warn=True)
st.write("")
ui.note("<b>Fully immunised:</b> BCG, measles, 3 doses of DPT/pentavalent and 3 of polio. <b>Stunted:</b> too short for age. Figures are survey-weighted.")

cr = read_csv_safe("child_county_rates.csv")
if cr is None:
    ui.unavailable("County-level child results", "These need <code>data/child_county_rates.csv</code>, created by <code>scripts/export_private_aggregates.py</code> in the notebook environment.")
    ui.image(FIG_DIR / "choropleth_maps_1.png", "County maps from the project notebook: skilled births, immunisation and stunting")
    st.stop()

cr = cr.copy(); cr["key"] = cr["county"].map(county_key)
cr = cr.merge(m[["key", "county", "cluster_name"]].rename(columns={"county": "County"}), on="key", how="left")
with st.sidebar:
    outcome = st.radio("Show", ["Fully immunised", "Stunted"])
k = "immunisation" if outcome.startswith("Fully") else "stunting"
d = cr[cr.outcome == k].sort_values("weighted_pct", ascending=False)
fig = go.Figure(go.Bar(x=d.County, y=d.weighted_pct, marker_color=TEAL if k == "immunisation" else AMBER,
                       error_y=dict(type="data", symmetric=False, array=d.ci_high - d.weighted_pct, arrayminus=d.weighted_pct - d.ci_low, color=SLATE)))
fig.add_hline(y=national(f"{k}_weighted_pct"), line_dash="dash", line_color=NAVY, annotation_text="Kenya")
fig.update_xaxes(tickangle=-60); fig.update_yaxes(title="%")
ui.show(style(fig, f"{outcome} by county", 460), key="cc")
st.caption("Few children per county, so ranges are wide.")
g = d.groupby("cluster_name").weighted_pct.mean().reset_index()
ui.show(style(go.Figure(go.Bar(x=g.cluster_name, y=g.weighted_pct, marker_color=NAVY)), f"{outcome}: average by county group", 340), key="cl")
ui.download_df(d[["County", "cluster_name", "n", "weighted_pct", "ci_low", "ci_high"]].round(1), f"{k}_by_county.csv")
