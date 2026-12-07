import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy.stats import spearmanr
from utils import ui
from utils.config import INDICATORS, NAVY, TEAL, AMBER
from utils.data_processing import spearman_table
from utils.helpers import get_data
from utils.visualizations import style, heatmap, cluster_colour_map

ui.setup("Living Conditions", "How county water, power, schooling and internet relate to skilled birth attendance", "🏘️")
m, names, prof = get_data()
with st.sidebar:
    ind = st.selectbox("Living condition", list(INDICATORS), format_func=INDICATORS.get)

x, y = m[ind], m.weighted_pct
rho, p = spearmanr(x, y)
strength = "strong" if abs(rho) >= .6 else "moderate" if abs(rho) >= .4 else "weak"
direction = "higher" if rho > 0 else "lower"
ui.note(f"<b>{INDICATORS[ind]}:</b> counties with a higher value tend to have <b>{direction}</b> skilled birth attendance. The link is <b>{strength}</b> (correlation {rho:+.2f}, 47 counties).")

fig = px.scatter(m, x=ind, y="weighted_pct", color="cluster_name", color_discrete_map=cluster_colour_map(names), hover_name="county",
                 labels={ind: INDICATORS[ind], "weighted_pct": "Skilled birth attendance (%)", "cluster_name": "County group"})
fig.update_traces(marker=dict(size=11, line=dict(width=0.5, color="white")))
b, a = np.polyfit(x, y, 1); xs = np.linspace(x.min(), x.max(), 40)
fig.add_trace(go.Scatter(x=xs, y=a + b * xs, mode="lines", line=dict(color=NAVY, dash="dash"), name="Trend"))
ui.show(style(fig, "", 480), key="sc")

st.markdown("#### All living conditions at a glance")
t = spearman_table(m).sort_values("spearman_rho")
fig = go.Figure(go.Bar(x=t.spearman_rho, y=t.label, orientation="h", marker_color=[TEAL if v > 0 else AMBER for v in t.spearman_rho]))
fig.update_xaxes(title="Correlation with skilled birth attendance (−1 to +1)", range=[-1, 1])
ui.show(style(fig, "", 420), key="corr")
st.caption("Teal = higher value goes with higher attendance; amber = higher value goes with lower attendance.")

with st.expander("How to read this page"):
    st.markdown("""
- Each dot is a **county**. These figures describe counties, not individual women.
- Many conditions rise together (electricity, internet, clean fuel, schooling), so they should not be read as separate effects.
- A pattern across counties does **not** prove that improving the condition would raise attendance.
""")
with st.expander("Correlation heatmap"):
    cols = list(INDICATORS) + ["weighted_pct"]
    labels = [INDICATORS.get(c, "Skilled births").replace(" (%)", "") for c in cols]
    ui.show(heatmap(m[cols].corr(method="spearman").values, labels, labels, "", zmid=0, zmin=-1, zmax=1, height=620), key="hm")
ui.download_df(m[["county", "cluster_name", "weighted_pct"] + list(INDICATORS)].round(1), "county_living_conditions.csv", "Download county data")
