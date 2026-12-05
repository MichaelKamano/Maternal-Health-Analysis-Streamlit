import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import DATA_DIR, INDICATORS, NAVY, TEAL, AMBER
from utils.data_loader import national
from utils.helpers import get_data, interval_overlap_note
from utils.visualizations import county_map, county_bar, style, cluster_colour_map

ui.setup("County Health Explorer", "Select a county to compare its skilled birth attendance, living conditions and cluster", "🗺️")
m, names, prof = get_data()
nat = national("weighted_sba_pct")

with st.sidebar:
    st.markdown("#### Filters")
    if "county_sel" not in st.session_state:
        st.session_state.county_sel = "Turkana"
    sel = st.selectbox("County", sorted(m["county"]), key="county_sel")
    cl_filter = st.multiselect("Cluster", sorted(m["cluster_name"].unique()), default=[], placeholder="All clusters")
    lo_r, hi_r = st.slider("SBA range (%)", 0.0, 100.0, (float(m.weighted_pct.min()) // 1, 100.0))
    if st.button("Reset filters"):
        for k in ("county_sel",):
            st.session_state.pop(k, None)
        st.rerun()

row = m[m["county"] == sel].iloc[0]
fm = m[(m.weighted_pct.between(lo_r, hi_r)) & (m.cluster_name.isin(cl_filter) if cl_filter else True)]

c = st.columns(4)
ui.kpi(c[0], f"{sel} – skilled births", ui.pct(row.weighted_pct), f"95% CI {row.ci_low:.1f}–{row.ci_high:.1f}% · n={int(row.n)}")
ui.kpi(c[1], "National (weighted)", ui.pct(nat), f"gap: {row.weighted_pct - nat:+.1f} pp", warn=row.weighted_pct < nat)
ui.kpi(c[2], "Rank", f"{int(row.rank_high_to_low)} of 47", "1 = highest SBA")
ui.kpi(c[3], "Cluster", row.cluster_name, f"cluster {int(row.cluster)} · {int((m.cluster == row.cluster).sum())} counties")
ui.note(f"{sel} is {interval_overlap_note(row, nat)}. " + ("<b>Low sample size</b> – interpret with caution." if str(row.low_n).lower() == "true" else ""))

fig, mode = county_map(fm if len(fm) else m, selected=sel, geojson_path=DATA_DIR / "kenya_counties.geojson")
left, right = st.columns([1.35, 1])
with left:
    ui.show(fig, key="map")
    if mode == "bubble":
        ui.note("<b>Mapping limitation.</b> No county boundary file (<code>data/kenya_counties.geojson</code>) was supplied, so counties are shown as "
                "bubbles at approximate centroids rather than as filled polygons. Add the file (see data/README.md) and this becomes a true choropleth. "
                "The notebook's own choropleth is shown below.", "caution")
    ui.download_fig(fig, "kenya_sba_map.html")
with right:
    st.markdown(f"##### {sel}: living conditions vs all counties")
    rows = []
    for col, lab in INDICATORS.items():
        rows.append({"Indicator": lab, sel: round(row[col], 1), "Median county": round(m[col].median(), 1),
                     "Cluster mean": round(m.loc[m.cluster == row.cluster, col].mean(), 1)})
    ui.table(pd.DataFrame(rows))

if mode == "bubble":
    with st.expander("Static choropleth maps produced in the project notebook (SBA, immunisation, stunting)"):
        ui.image(__import__("utils.config", fromlist=["FIG_DIR"]).FIG_DIR / "choropleth_maps_1.png")

st.markdown("#### How does it compare with other counties?")
ui.show(county_bar(m, f"All counties ranked – {sel} highlighted", national=nat, highlight=sel), key="rank_bar")

st.markdown("#### County ranking table")
tcols = ["county", "weighted_pct", "ci_low", "ci_high", "unweighted_pct", "n", "cluster_name"] + list(INDICATORS)
tbl = fm[tcols].sort_values("weighted_pct", ascending=False).rename(columns={"county": "County", "weighted_pct": "Weighted SBA %", "ci_low": "CI low",
        "ci_high": "CI high", "unweighted_pct": "Unweighted %", "n": "Births (n)", "cluster_name": "Cluster", **INDICATORS}).round(1)
order = st.radio("Show", ["All filtered", "Lowest 10", "Highest 10"], horizontal=True)
if order == "Lowest 10":
    tbl = tbl.sort_values("Weighted SBA %").head(10)
elif order == "Highest 10":
    tbl = tbl.head(10)
ui.table(tbl)
ui.download_df(tbl, "county_ranking_filtered.csv", "Download filtered table (CSV)")
st.caption("Click a column header to sort. Weighted estimates use DHS sampling weights; CIs account for stratification and clustering.")
