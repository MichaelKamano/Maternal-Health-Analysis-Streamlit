import streamlit as st
from utils import ui
from utils.config import DATA_DIR, INDICATORS, TEAL, SBA_SCALE
from utils.data_loader import national
from utils.helpers import get_data, interval_overlap_note
from utils.visualizations import county_map, clicked_county, county_bar, cluster_colour_map

ui.setup("Map Explorer", "Click a county on the map, or choose one from the list", "🗺️")
m, names, prof = get_data()
nat = national("weighted_sba_pct")

if "county_sel" not in st.session_state:
    st.session_state["county_sel"] = "Turkana"

def pick_from_map():
    """Callback: a click on the map selects that county."""
    ev = st.session_state.get("explorer_map")
    c = clicked_county(ev)
    if c in set(m.county):
        st.session_state["county_sel"] = c

with st.sidebar:
    st.selectbox("County", sorted(m.county), key="county_sel")
    view = st.radio("Colour the map by", ["Skilled birth attendance", "County group", "Living condition…"])
    ind = None
    if view.startswith("Living"):
        ind = st.selectbox("Indicator", list(INDICATORS), format_func=INDICATORS.get)
sel = st.session_state["county_sel"]
row = m[m.county == sel].iloc[0]

teal_scale = [[0, "#EAF6F5"], [1, "#0B2545"]]
if view == "County group":
    fig, mode = county_map(m, selected=sel, geojson_path=DATA_DIR / "kenya_counties.geojson", categorical="cluster_name", cmap=cluster_colour_map(names))
elif ind:
    fig, mode = county_map(m, selected=sel, geojson_path=DATA_DIR / "kenya_counties.geojson", value=ind, label=INDICATORS[ind],
                           rng=(float(m[ind].min()), float(m[ind].max())), scale=teal_scale)
else:
    fig, mode = county_map(m, selected=sel, geojson_path=DATA_DIR / "kenya_counties.geojson")

left, right = st.columns([1.5, 1])
with left:
    ui.map_chart(fig, "explorer_map", on_pick=pick_from_map)
    if mode == "bubble":
        st.caption("Circles mark approximate county locations. Add `data/kenya_counties.geojson` for filled county shapes.")
with right:
    st.markdown(f"## {sel}")
    ui.kpi(st.container(), "Skilled birth attendance", ui.pct(row.weighted_pct), f"95% range {row.ci_low:.0f}–{row.ci_high:.0f}%")
    st.write("")
    gap = row.weighted_pct - nat
    ui.kpi(st.container(), "Compared with Kenya", f"{gap:+.1f} points", f"national average {nat:.1f}%", warn=gap < 0)
    st.write("")
    st.markdown(f"**Group:** {row.cluster_name}  \n**Rank:** {int(row.rank_high_to_low)} of 47")
    st.caption(f"{sel} is {interval_overlap_note(row, nat)}.")
    st.markdown("**Living conditions**")
    for col in ["edu_female_secondary_plus_pct", "light_electricity_pct", "water_piped_pct", "fuel_clean_pct"]:
        v, avg = row[col], m[col].mean()
        st.progress(min(max(v / 100, 0), 1.0), text=f"{INDICATORS[col].replace(' (%)', '')}: {v:.0f}%  (county average {avg:.0f}%)")

st.markdown("### How does it compare?")
show = st.radio("Show", ["Lowest 10 counties", "Highest 10 counties"], horizontal=True)
ui.show(county_bar(m, "", national=nat, highlight=sel, n=10, ascending=show.startswith("Lowest")), key="bar")
with st.expander("Full county table"):
    t = m[["county", "weighted_pct", "ci_low", "ci_high", "cluster_name"]].sort_values("weighted_pct").round(1)
    t.columns = ["County", "Skilled births %", "Low", "High", "Group"]
    ui.table(t); ui.download_df(t, "county_skilled_birth_attendance.csv")
