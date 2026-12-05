import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import FIG_DIR, NAVY, TEAL, AMBER, SLATE
from utils.data_loader import read_csv_safe, national, county_key, pretty_county
from utils.helpers import get_data
from utils.visualizations import style, cluster_colour_map

ui.setup("Child Health Outcomes", "Childhood immunisation (12–23 months) and stunting (0–35 months)", "👶")
m, names, prof = get_data()
cr = read_csv_safe("child_county_rates.csv")

c = st.columns(4)
ui.kpi(c[0], "Full basic immunisation", ui.pct(national("immunisation_weighted_pct")), f"weighted · n={int(national('immunisation_children', 0)):,} children 12–23 mo")
ui.kpi(c[1], "Immunisation (unweighted)", ui.pct(national("immunisation_unweighted_pct")), "sample only")
ui.kpi(c[2], "Child stunting", ui.pct(national("stunting_weighted_pct")), f"weighted · n={int(national('stunting_children', 0)):,} children 0–35 mo", warn=True)
ui.kpi(c[3], "Stunting (unweighted)", ui.pct(national("stunting_unweighted_pct")), "sample only", warn=True)
ui.note("<b>Definitions.</b> <i>Fully immunised</i>: a child aged 12–23 months who received BCG, measles, three DPT/pentavalent doses and three polio doses (third polio dose oral or injected). "
        "<i>Stunted</i>: low height-for-age per the DHS indicator, analysed here for children aged <b>0–35 months</b> (not the full under-five range, because the births file covers recent births). "
        "County immunisation estimates rest on few children per county, so confidence intervals are wide.")

if cr is None:
    ui.unavailable("County- and cluster-level child outcome estimates (child_county_rates.csv)",
                   "The notebook computed them but only printed five counties, so they cannot be reconstructed from the uploaded files. "
                   "Run <code>scripts/export_private_aggregates.py</code> inside the notebook environment (it needs the private dhs_clean file and writes only aggregated rows) and place the output in <code>data/</code>.")
    st.markdown("##### What the notebook produced (static figure)")
    ui.image(FIG_DIR / "choropleth_maps_1.png", "County maps: skilled birth attendance, full immunisation and stunting (notebook output)")
    st.markdown("##### Cluster comparison")
    ui.unavailable("Cluster comparison and Kruskal–Wallis test", "These need the county-level child rates above.")
    st.stop()

# ---- county-level data available -------------------------------------------------------
cr = cr.copy(); cr["key"] = cr["county"].map(county_key)
cr = cr.merge(m[["key", "county", "cluster", "cluster_name"]].rename(columns={"county": "County"}), on="key", how="left")
with st.sidebar:
    outcome = st.selectbox("Outcome", ["Full immunisation", "Stunting"])
    cl = st.multiselect("Clusters", sorted(m.cluster_name.unique()), default=sorted(m.cluster_name.unique()))
    sort_desc = st.checkbox("Highest first", True)
key_out = "immunisation" if outcome.startswith("Full") else "stunting"
d = cr[(cr["outcome"] == key_out) & cr["cluster_name"].isin(cl)].sort_values("weighted_pct", ascending=not sort_desc)
nat = national(f"{key_out}_weighted_pct")
fig = go.Figure(go.Bar(x=d["County"], y=d["weighted_pct"], marker_color=TEAL if key_out == "immunisation" else AMBER,
                       error_y=dict(type="data", symmetric=False, array=d["ci_high"] - d["weighted_pct"], arrayminus=d["weighted_pct"] - d["ci_low"], color=SLATE)))
if nat: fig.add_hline(y=nat, line_dash="dash", line_color=NAVY, annotation_text=f"National {nat:.1f}%")
fig.update_xaxes(tickangle=-60); fig.update_yaxes(title="Weighted prevalence (%) with 95% CI")
ui.show(style(fig, f"{outcome} by county", 480), key="cc")
g = d.groupby("cluster_name").apply(lambda x: pd.Series({"counties": len(x), "mean_county_rate": x.weighted_pct.mean()}), include_groups=False).reset_index()
fig = px.bar(g, x="cluster_name", y="mean_county_rate", color="cluster_name", color_discrete_map=cluster_colour_map(names), text=g.mean_county_rate.round(1))
fig.update_layout(showlegend=False); fig.update_xaxes(title="")
ui.show(style(fig, f"{outcome}: mean county rate by cluster", 380), key="cl")
try:
    from scipy.stats import kruskal
    groups = [x.weighted_pct.values for _, x in cr[cr.outcome == key_out].groupby("cluster")]
    h, p = kruskal(*groups)
    ui.note(f"Kruskal–Wallis test across the four clusters (county rates): H = {h:.2f}, p = {p:.3f}. " + ("Differences between clusters are statistically detectable." if p < .05 else "No statistically clear difference between clusters."))
except Exception:
    pass
ui.table(d[["County", "cluster_name", "n", "weighted_pct", "ci_low", "ci_high", "unweighted_pct"]].round(1))
ui.download_df(d, f"{key_out}_county_rates.csv")
