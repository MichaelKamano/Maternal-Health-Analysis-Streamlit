import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import FIG_DIR, INDICATORS, NAVY, TEAL, AMBER, DATA_DIR
from utils.data_processing import pca_projection, cluster_selection
from utils.helpers import get_data
from utils.visualizations import style, heatmap, cluster_colour_map, county_map

ui.setup("County Clustering and Profiles", "Counties grouped by census living conditions and skilled birth attendance", "🧩")
m, names, prof = get_data()
cm = cluster_colour_map(names)
nat_sel = st.sidebar.selectbox("County", sorted(m.county), index=sorted(m.county).index("Turkana"))
cl_sel = st.sidebar.multiselect("Clusters shown", sorted(m.cluster_name.unique()), default=sorted(m.cluster_name.unique()))
fm = m[m.cluster_name.isin(cl_sel)]

row = m[m.county == nat_sel].iloc[0]
c = st.columns(3)
ui.kpi(c[0], f"{nat_sel}", row.cluster_name, f"cluster {int(row.cluster)} (K-means) · hierarchical label {int(row.cluster_hc)}")
ui.kpi(c[1], "Cluster mean SBA", ui.pct(m[m.cluster == row.cluster].weighted_pct.mean()), f"{nat_sel}: {row.weighted_pct:.1f}%")
ui.kpi(c[2], "Counties in cluster", f"{int((m.cluster == row.cluster).sum())}", "of 47")
ui.note("<b>Method.</b> K-means (k=4) on 12 standardised variables: 11 census indicators plus the county skilled-birth rate (population and household counts excluded). "
        "Ward hierarchical clustering with 4 groups gave identical groupings (Adjusted Rand Index = 1.0). Because the clustering includes the county skilled-birth rate, "
        "the clusters partly <i>reflect</i> that outcome – they describe counties, they do not explain it. Cluster names below are derived from each cluster's actual averages.")

t1, t2, t3, t4, t5 = st.tabs(["Overview", "PCA map", "Profile heatmap", "Cluster comparison", "Membership & selection"])
with t1:
    g = m.groupby("cluster_name").agg(counties=("county", "count"), mean_sba=("weighted_pct", "mean"), min_sba=("weighted_pct", "min"), max_sba=("weighted_pct", "max")).reset_index()
    a, b = st.columns(2)
    with a:
        fig = px.pie(g, names="cluster_name", values="counties", hole=.55, color="cluster_name", color_discrete_map=cm)
        fig.update_traces(textinfo="label+value")
        ui.show(style(fig, "Number of counties per cluster", 380), key="pie")
    with b:
        fig = px.bar(g.sort_values("mean_sba"), x="mean_sba", y="cluster_name", orientation="h", color="cluster_name", color_discrete_map=cm, text=g.sort_values("mean_sba")["mean_sba"].round(1))
        fig.update_layout(showlegend=False); fig.update_xaxes(range=[0, 100], title="Mean county SBA (%)"); fig.update_yaxes(title="")
        ui.show(style(fig, "Average skilled birth attendance by cluster", 380), key="cbar")
    st.markdown("##### Where the clusters are")
    cmap = px.scatter_mapbox(m, lat="lat", lon="lon", color="cluster_name", color_discrete_map=cm, hover_name="county", hover_data={"weighted_pct": ":.1f", "lat": False, "lon": False},
                             mapbox_style="carto-positron", zoom=4.9, center={"lat": 0.2, "lon": 37.9}, size=[14] * len(m))
    cmap.update_layout(height=520, margin=dict(l=0, r=0, t=0, b=0), legend=dict(orientation="h", y=-0.05))
    ui.show(cmap, key="cmap")
    st.caption("Bubbles at approximate county centroids (no boundary file supplied).")
    g["pct_of_counties"] = (g["counties"] / 47 * 100).round(0)
    ui.table(g.round(1))
with t2:
    pcs, ev = pca_projection(m)
    p = m.assign(PC1=pcs[:, 0], PC2=pcs[:, 1])
    p = p[p.cluster_name.isin(cl_sel)]
    fig = px.scatter(p, x="PC1", y="PC2", color="cluster_name", color_discrete_map=cm, hover_name="county", text="county", hover_data={"weighted_pct": ":.1f", "PC1": False, "PC2": False})
    fig.update_traces(textposition="top center", textfont_size=9, marker_size=11)
    hi = p[p.county == nat_sel]
    fig.add_trace(go.Scatter(x=hi.PC1, y=hi.PC2, mode="markers", marker=dict(size=22, color="rgba(0,0,0,0)", line=dict(width=3, color=AMBER)), name=nat_sel, hoverinfo="skip"))
    fig.update_xaxes(title=f"PC1 ({ev[0]*100:.0f}% of variance)"); fig.update_yaxes(title=f"PC2 ({ev[1]*100:.0f}% of variance)")
    ui.show(style(fig, "Counties in PCA space (recomputed from the same 12 standardised features)", 620), key="pca")
    st.caption(f"The first two components capture {sum(ev)*100:.0f}% of variance. Counties close together have similar profiles; groups that overlap are less distinct.")
with t3:
    pz = prof.set_index("cluster")
    pz.index = [f"{names.get(int(i), i)} (cluster {int(i)})" for i in pz.index]
    pz.columns = [INDICATORS.get(c, "County skilled birth rate").replace(" (%)", "") for c in pz.columns]
    ui.show(heatmap(pz.values, list(pz.columns), list(pz.index), "Cluster profiles – standard deviations from the national county average", zmid=0, zmin=-3, zmax=3, height=420), key="prof")
    st.caption("Red = above the all-county average, blue = below. Note 'no education', 'firewood' and 'surface water' are *adverse* indicators: red there means worse conditions.")
    ui.image(FIG_DIR / "cluster_profile_heatmap_1.png", "Notebook version of the profile heatmap (with cluster sizes and counties)")
with t4:
    ind = st.multiselect("Indicators to compare", list(INDICATORS), default=["edu_female_no_education_pct", "light_electricity_pct", "water_piped_pct", "fuel_clean_pct"], format_func=INDICATORS.get)
    if ind:
        mm = m.groupby("cluster_name")[ind].mean().reset_index().melt(id_vars="cluster_name", var_name="indicator", value_name="mean")
        mm["indicator"] = mm["indicator"].map(INDICATORS)
        fig = px.bar(mm, x="indicator", y="mean", color="cluster_name", barmode="group", color_discrete_map=cm)
        fig.update_xaxes(title="", tickangle=-20); fig.update_yaxes(title="Cluster mean (%)")
        ui.show(style(fig, "Cluster means of selected census indicators (simple mean of counties)", 440), key="cmpc")
    tab = m.groupby("cluster_name")[["weighted_pct"] + list(INDICATORS)].mean().round(1).rename(columns={"weighted_pct": "Mean county SBA %", **INDICATORS}).reset_index()
    ui.table(tab)
    ui.download_df(tab, "cluster_comparison.csv", "Download cluster comparison (CSV)")
with t5:
    mem = fm[["county", "cluster", "cluster_name", "weighted_pct", "ci_low", "ci_high"]].sort_values(["cluster", "weighted_pct"]).round(1)
    ui.table(mem.rename(columns={"county": "County", "cluster": "Cluster id", "cluster_name": "Cluster", "weighted_pct": "Weighted SBA %", "ci_low": "CI low", "ci_high": "CI high"}))
    ui.download_df(mem, "county_cluster_membership.csv", "Download membership (CSV)")
    sel = cluster_selection(m)
    a, b = st.columns(2)
    with a:
        fig = px.line(sel, x="k", y="inertia", markers=True, color_discrete_sequence=[NAVY]); fig.update_xaxes(title="k"); fig.update_yaxes(title="Inertia")
        ui.show(style(fig, "Elbow analysis (recomputed)", 340), key="elbow")
    with b:
        fig = px.line(sel, x="k", y="silhouette", markers=True, color_discrete_sequence=[TEAL]); fig.update_xaxes(title="k"); fig.update_yaxes(title="Silhouette")
        ui.show(style(fig, "Silhouette scores (recomputed)", 340), key="sil")
    k4 = sel.loc[sel.k == 4, "silhouette"].iloc[0]; best = sel.loc[sel.silhouette.idxmax()]
    ui.note(f"<b>Honest caveat on choosing k.</b> The silhouette score for k=4 is {k4:.3f} (matches the notebook's 0.335), which indicates only modest cluster separation. "
            f"Silhouette is actually highest at k={int(best.k)} ({best.silhouette:.3f}); the notebook chose k=4 because K-means and Ward hierarchical clustering agree most closely at k=4 and k=5. "
            "Treat the clusters as a practical grouping device rather than sharply distinct types.", "caution")
