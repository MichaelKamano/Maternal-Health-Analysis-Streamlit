"""Home page content (run through app.py navigation)."""
import streamlit as st
from utils import ui
from utils.config import DATA_DIR
from utils.data_loader import validate, national
from utils.helpers import get_data
from utils.visualizations import county_map, clicked_county, boundary_status

ui.setup("Maternal & Child Health Inequalities in Kenya",
         "Where do mothers lack a skilled birth attendant, and what do those counties have in common?", "🇰🇪")
m, names, prof = get_data()
nat = national("weighted_sba_pct")
low, high = m.loc[m.weighted_pct.idxmin()], m.loc[m.weighted_pct.idxmax()]
under = [c for c, n in names.items() if n == "Underserved counties"]

c = st.columns(4)
ui.kpi(c[0], "Births with a skilled attendant", ui.pct(nat), "Kenya, 2022 survey")
ui.kpi(c[1], "Lowest county", f"{low.weighted_pct:.0f}%", low.county, warn=True)
ui.kpi(c[2], "Highest county", f"{high.weighted_pct:.0f}%", high.county)
ui.kpi(c[3], "County groups", f"{m.cluster.nunique()}", "counties with similar conditions")
st.write("")

st.markdown("### Three things to know")
a, b, d = st.columns(3)
with a:
    ui.note(f"<b>1. Big gaps between counties.</b><br>{high.county} reaches {high.weighted_pct:.0f}% while {low.county} reaches {low.weighted_pct:.0f}%.")
with b:
    ui.note("<b>2. Education and wealth go with skilled delivery.</b><br>Mothers with no schooling are far less likely to have a skilled attendant than mothers with higher education.")
with d:
    ui.note("<b>3. County conditions add a little.</b><br>Adding census data on water, power and schooling improves predictions only slightly.")

st.markdown("### Map of skilled birth attendance")
st.caption("Hover over a county for details. Open **Map Explorer** to select a county and compare it.")
fig, mode = county_map(m, geojson_path=DATA_DIR / "kenya_counties.geojson", height=520)
ui.map_chart(fig, "home_map")
if mode == "bubble":
    st.caption("Showing circles at approximate locations. " + (boundary_status(DATA_DIR / "kenya_counties.geojson") or ""))

st.markdown("### Explore")
cols = st.columns(3)
links = [("pages/1_Map_Explorer.py", "🗺️ Map Explorer", "Pick a county and compare it"),
         ("pages/2_Who_Is_Left_Behind.py", "👩‍👧 Who is left behind", "Education, wealth, residence"),
         ("pages/3_Living_Conditions.py", "🏘️ Living conditions", "Water, power, schooling by county"),
         ("pages/4_Models_A_vs_B.py", "🤖 Models: A vs B", "Do county data improve prediction?"),
         ("pages/5_County_Groups.py", "🧩 County groups", "Counties with similar profiles"),
         ("pages/6_Child_Health.py", "👶 Child health", "Immunisation and stunting"),
         ("pages/7_Recommendations.py", "📌 Recommendations", "Where to act first")]
for i, (path, label, sub) in enumerate(links):
    with cols[i % 3]:
        try:
            st.page_link(path, label=label, help=sub)
        except Exception:
            st.markdown(f"**{label}**")
        st.caption(sub)

ui.note("These results show <b>patterns, not causes</b>. County figures come from a survey, so they carry uncertainty. This is a planning aid, not a clinical tool.", "caution")
with st.expander("Data checks"):
    v = validate(); ui.table(v)
