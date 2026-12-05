import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import NAVY, TEAL, AMBER, INDICATORS
from utils.data_loader import national, read_csv_safe
from utils.helpers import get_data
from utils.visualizations import style, county_bar, cluster_colour_map

ui.setup("Executive Overview", "How large are maternal and child health inequalities across Kenya's counties?", "📊")
m, names, prof = get_data()

sba = national("weighted_sba_pct"); lo = national("weighted_sba_ci_low"); hi = national("weighted_sba_ci_high")
births = national("births_analysed")
imm = national("immunisation_weighted_pct"); stunt = national("stunting_weighted_pct")

c = st.columns(4)
ui.kpi(c[0], "Counties covered", f"{len(m)}", "all with KDHS estimates")
ui.kpi(c[1], "Eligible births analysed", f"{int(births):,}" if births else "n/a", "recent births with delivery data")
ui.kpi(c[2], "Skilled birth attendance", ui.pct(sba), f"weighted · 95% CI {lo:.1f}–{hi:.1f}%" if lo else "weighted")
ui.kpi(c[3], "Unskilled attendance", ui.pct(100 - sba) if sba else "n/a", "weighted · 100 − skilled", warn=True)
c = st.columns(4)
ui.kpi(c[0], "County clusters", f"{m['cluster'].nunique()}", "K-means on census indicators + SBA")
ui.kpi(c[1], "Full immunisation", ui.pct(imm), f"weighted · children 12–23 months (n={int(national('immunisation_children', 0)):,})")
ui.kpi(c[2], "Child stunting", ui.pct(stunt), f"weighted · children 0–35 months (n={int(national('stunting_children', 0)):,})", warn=True)
ui.kpi(c[3], "Unweighted SBA", ui.pct(national("unweighted_sba_pct")), "raw sample share – NOT representative", warn=True)
st.write("")

hi_c, lo_c = m.loc[m.weighted_pct.idxmax()], m.loc[m.weighted_pct.idxmin()]
low_cl = m.groupby("cluster_name")["weighted_pct"].mean().idxmin()
below = m[m["ci_high"] < sba]
ui.note(f"<b>Key findings.</b> Nationally, {sba:.1f}% of births had a skilled attendant (weighted), but county rates range from "
        f"<b>{lo_c['weighted_pct']:.1f}% in {lo_c['county']}</b> to <b>{hi_c['weighted_pct']:.1f}% in {hi_c['county']}</b> – a gap of "
        f"{hi_c['weighted_pct'] - lo_c['weighted_pct']:.1f} percentage points. {len(below)} counties have confidence intervals entirely below the national "
        f"estimate. The group of {int((m['cluster_name'] == low_cl).sum())} '{low_cl}' averages {m.loc[m.cluster_name == low_cl, 'weighted_pct'].mean():.1f}%. "
        f"The raw (unweighted) rate is {national('unweighted_sba_pct'):.1f}% because the survey over-samples some areas; weighted estimates are used throughout.")

left, right = st.columns([1.1, 1])
with left:
    ui.show(county_bar(m, "Lowest 12 counties – skilled birth attendance", national=sba, n=12, ascending=True), key="low12")
with right:
    fig = go.Figure(go.Pie(labels=["Skilled attendant", "No skilled attendant"], values=[sba, 100 - sba], hole=.62,
                           marker=dict(colors=[TEAL, AMBER]), textinfo="label+percent"))
    fig.add_annotation(text=f"<b>{sba:.1f}%</b><br>skilled", showarrow=False, font=dict(size=20, color=NAVY))
    ui.show(style(fig, "Skilled vs unskilled deliveries (national, weighted)", 330), key="donut")
    sk, un = national("skilled_births"), national("unskilled_births")
    if sk:
        ui.note(f"Sample counts: {int(sk):,} skilled and {int(un):,} unskilled births ({100*sk/(sk+un):.1f}% unweighted).")

st.markdown("#### County comparison")
tab1, tab2, tab3 = st.tabs(["Top 12 counties", "Distribution of county rates", "Clusters"])
with tab1:
    ui.show(county_bar(m, "Highest 12 counties", national=sba, n=12, ascending=False), key="top12")
with tab2:
    fig = px.histogram(m, x="weighted_pct", nbins=12, color_discrete_sequence=[TEAL])
    fig.add_vline(x=sba, line_dash="dash", line_color=NAVY, annotation_text="National")
    fig.update_xaxes(title="County weighted SBA (%)"); fig.update_yaxes(title="Number of counties")
    ui.show(style(fig, "Distribution of county skilled birth attendance", 380), key="hist")
with tab3:
    cm = cluster_colour_map(names)
    g = m.groupby("cluster_name").agg(counties=("county", "count"), mean_sba=("weighted_pct", "mean")).reset_index()
    fig = px.bar(g, x="cluster_name", y="mean_sba", color="cluster_name", color_discrete_map=cm, text=g["counties"].map(lambda x: f"{x} counties"))
    fig.update_yaxes(range=[0, 100], title="Mean county SBA (%)"); fig.update_xaxes(title="")
    fig.update_layout(showlegend=False)
    ui.show(style(fig, "Average county skilled birth attendance by cluster", 380), key="clbar")

st.markdown("#### Socioeconomic conditions (2019 census)")
means = m[list(INDICATORS)].mean().rename(index=INDICATORS).sort_values()
fig = go.Figure(go.Bar(x=means.values, y=means.index, orientation="h", marker_color=NAVY, text=[f"{v:.1f}%" for v in means.values]))
fig.update_xaxes(title="Simple mean across 47 counties (%)", range=[0, 100])
ui.show(style(fig, "Average county living conditions (unweighted mean of counties, not population-weighted)", 420), key="socio")

out = m[["county", "weighted_pct", "ci_low", "ci_high", "n", "unweighted_pct", "cluster_name"]].sort_values("weighted_pct")
ui.download_df(out, "county_sba_summary.csv", "Download county summary (CSV)")
