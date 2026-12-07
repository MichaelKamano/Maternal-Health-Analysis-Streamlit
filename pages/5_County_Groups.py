import plotly.express as px
import streamlit as st
from utils import ui
from utils.config import DATA_DIR, INDICATORS, FIG_DIR
from utils.data_processing import pca_projection
from utils.helpers import get_data
from utils.visualizations import style, heatmap, cluster_colour_map, county_map, clicked_county

ui.setup("County Groups", "Counties with similar living conditions and birth-attendance levels", "🧩")
m, names, prof = get_data()
cmap = cluster_colour_map(names)
order = m.groupby("cluster_name").weighted_pct.mean().sort_values().index.tolist()

cols = st.columns(len(order))
for col, nm in zip(cols, order):
    g = m[m.cluster_name == nm]
    ui.kpi(col, nm, f"{g.weighted_pct.mean():.0f}%", f"{len(g)} counties · average skilled births", warn=(nm == "Underserved counties"))
st.write("")

if "grp_county" not in st.session_state:
    st.session_state["grp_county"] = "Turkana"
def pick():
    c = clicked_county(st.session_state.get("grp_map"))
    if c in set(m.county):
        st.session_state["grp_county"] = c
with st.sidebar:
    st.selectbox("Look up a county", sorted(m.county), key="grp_county")
sel = st.session_state["grp_county"]
row = m[m.county == sel].iloc[0]

left, right = st.columns([1.5, 1])
with left:
    fig, mode = county_map(m, selected=sel, geojson_path=DATA_DIR / "kenya_counties.geojson", categorical="cluster_name", cmap=cmap, height=520)
    ui.map_chart(fig, "grp_map", on_pick=pick)
with right:
    st.markdown(f"## {sel}")
    st.markdown(f"**Group:** {row.cluster_name}")
    st.markdown(f"**Skilled birth attendance:** {row.weighted_pct:.0f}%")
    members = m[m.cluster_name == row.cluster_name].sort_values("weighted_pct")
    st.markdown("**Counties in this group**")
    st.write(", ".join(members.county))
    ui.download_df(m[["county", "cluster_name", "weighted_pct"]].sort_values(["cluster_name", "weighted_pct"]), "county_groups.csv", "Download all groups")

st.markdown("### What makes each group different?")
pz = prof.set_index("cluster")
pz.index = [names.get(int(i), str(i)) for i in pz.index]
pz = pz.loc[order]
pz.columns = [INDICATORS.get(c, "Skilled births").replace(" (%)", "") for c in pz.columns]
ui.show(heatmap(pz.values, list(pz.columns), list(pz.index), "", zmid=0, zmin=-3, zmax=3, height=360), key="prof")
st.caption("Red = above the all-county average, blue = below. For 'no education', 'firewood' and 'surface water', red means worse conditions.")

with st.expander("Technical details"):
    pcs, ev = pca_projection(m)
    p = m.assign(PC1=pcs[:, 0], PC2=pcs[:, 1])
    fig = px.scatter(p, x="PC1", y="PC2", color="cluster_name", color_discrete_map=cmap, hover_name="county")
    ui.show(style(fig, f"Counties plotted on two summary axes ({sum(ev)*100:.0f}% of variation)", 420), key="pca")
    st.markdown("Method: K-means (4 groups) on 11 census indicators and the county skilled-birth rate; a second method (Ward hierarchical clustering) gave identical groups. "
                "Group separation is moderate (silhouette 0.335), so treat the groups as a practical guide, not sharp categories. Group names come from each group's actual averages.")
    ui.image(FIG_DIR / "cluster_selection_1.png", "Choosing the number of groups (notebook)")
