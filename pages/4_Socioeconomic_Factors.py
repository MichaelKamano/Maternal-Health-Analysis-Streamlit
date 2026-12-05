import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import INDICATORS, NAVY, TEAL, AMBER, SLATE
from utils.data_processing import spearman_table
from utils.helpers import get_data
from utils.visualizations import style, heatmap, cluster_colour_map

ui.setup("Socioeconomic Factors", "How do county living conditions (2019 census) relate to skilled birth attendance (KDHS 2022)?", "🏘️")
m, names, prof = get_data()

with st.sidebar:
    st.markdown("#### Filters")
    ind = st.selectbox("Census indicator", list(INDICATORS), format_func=INDICATORS.get)
    cl = st.multiselect("Clusters", sorted(m.cluster_name.unique()), default=sorted(m.cluster_name.unique()))
    size_ci = st.checkbox("Size points by sample size (n)", value=False)
fm = m[m.cluster_name.isin(cl)]
if fm.empty:
    st.warning("Select at least one cluster."); st.stop()

ui.note("<b>Individual-level vs county-level predictors.</b> <i>Individual-level</i> predictors (mother's education, household wealth, residence) describe each woman's own household. "
        "<i>County-level contextual</i> predictors (the census indicators here) describe the average conditions in the county where she lives – the same value is shared by every birth in that county. "
        "With only 47 counties, relationships are <b>ecological</b>: they cannot show how any individual woman is affected, and they are <b>not causal</b>.")

tab1, tab2, tab3, tab4 = st.tabs(["Scatter & relationship", "Correlation heatmap", "County comparison", "Distributions"])
with tab1:
    x, y = fm[ind], fm["weighted_pct"]
    fig = px.scatter(fm, x=ind, y="weighted_pct", color="cluster_name", color_discrete_map=cluster_colour_map(names),
                     size="n" if size_ci else None, hover_name="county", labels={ind: INDICATORS[ind], "weighted_pct": "County weighted SBA (%)", "cluster_name": "Cluster"},
                     error_y=fm["ci_high"] - fm["weighted_pct"], error_y_minus=fm["weighted_pct"] - fm["ci_low"])
    fig.update_traces(error_y=dict(thickness=0.6, color="#B8C2CC"))
    if len(fm) > 2:
        b, a = np.polyfit(x, y, 1); xs = np.linspace(x.min(), x.max(), 50)
        fig.add_trace(go.Scatter(x=xs, y=a + b * xs, mode="lines", line=dict(color=NAVY, dash="dash"), name="Linear trend (descriptive)"))
    ui.show(style(fig, f"{INDICATORS[ind]} vs skilled birth attendance", 520), key="sc")
    from scipy.stats import spearmanr
    if len(fm) > 3:
        rho, p = spearmanr(x, y)
        c = st.columns(3)
        ui.kpi(c[0], "Spearman ρ", f"{rho:+.2f}", f"{len(fm)} counties in view")
        ui.kpi(c[1], "p-value", f"{p:.3f}" if p >= 0.001 else "<0.001", "exploratory; no multiplicity correction")
        ui.kpi(c[2], "Strength", "strong" if abs(rho) >= .6 else "moderate" if abs(rho) >= .4 else "weak", "|ρ| ≥ .6 strong · ≥ .4 moderate")
        st.caption("Interpretation: counties with higher values of this indicator tend to have " + ("higher" if rho > 0 else "lower") +
                   " skilled birth attendance. This is a pattern across counties, not evidence that changing the indicator would change SBA.")
    t = spearman_table(m)
    ui.download_df(t, "indicator_correlations.csv", "Download all indicator correlations (CSV)")
with tab2:
    cols = list(INDICATORS) + ["weighted_pct"]
    corr = m[cols].corr(method="spearman")
    labels = [INDICATORS.get(c, "County SBA (%)").replace(" (%)", "") for c in cols]
    ui.show(heatmap(corr.values, labels, labels, "Spearman correlation among census indicators and county SBA (47 counties)", zmid=0, zmin=-1, zmax=1, height=640), key="hm")
    ui.note("Indicators overlap heavily: internet, computer use, secondary education, clean fuel and electricity rise together, so their individual correlations with SBA should not be read as independent effects.")
    t = spearman_table(m)
    fig = px.bar(t.sort_values("spearman_rho"), x="spearman_rho", y="label", orientation="h", color="spearman_rho", color_continuous_scale="RdBu", range_color=(-1, 1))
    fig.update_layout(coloraxis_showscale=False); fig.update_yaxes(title=""); fig.update_xaxes(title="Spearman ρ with county SBA")
    ui.show(style(fig, "Relationship summary: each indicator vs county skilled birth attendance", 460), key="rho")
with tab3:
    n = st.slider("Counties to show per side", 5, 20, 10)
    d = m.sort_values(ind)
    show = pd.concat([d.head(n).assign(side="Lowest on indicator"), d.tail(n).assign(side="Highest on indicator")])
    fig = px.bar(show, x="county", y=ind, color="side", color_discrete_sequence=[AMBER, TEAL], hover_data={"weighted_pct": ":.1f"})
    fig.update_yaxes(title=INDICATORS[ind]); fig.update_xaxes(title="", tickangle=-45)
    ui.show(style(fig, f"Counties at the extremes of '{INDICATORS[ind]}' (hover for SBA)", 460), key="cmp")
    ui.table(d[["county", ind, "weighted_pct", "cluster_name"]].rename(columns={ind: INDICATORS[ind], "weighted_pct": "Weighted SBA %", "cluster_name": "Cluster", "county": "County"}).round(1))
with tab4:
    fig = px.histogram(m, x=ind, nbins=15, color_discrete_sequence=[TEAL], labels={ind: INDICATORS[ind]})
    fig.update_yaxes(title="Number of counties")
    ui.show(style(fig, f"Distribution of {INDICATORS[ind]} across 47 counties", 360), key="dist")
    fig = px.box(m, x="cluster_name", y=ind, color="cluster_name", color_discrete_map=cluster_colour_map(names), points="all", hover_name="county")
    fig.update_layout(showlegend=False); fig.update_xaxes(title="")
    ui.show(style(fig, "…by county cluster", 380), key="box")
    ui.download_df(m[["county", "cluster_name", "weighted_pct"] + list(INDICATORS)].round(2), "county_indicators.csv", "Download county indicators (CSV)")
