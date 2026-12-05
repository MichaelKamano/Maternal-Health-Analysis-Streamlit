"""Home page: project story, data status and navigation guide."""
import streamlit as st
from utils import ui
from utils.data_loader import validate, load_master, national
from utils.config import DATA_DIR

ui.setup("Mapping Maternal and Child Health Inequalities in Kenya",
         "A county-level intelligence dashboard combining KDHS 2022 survey outcomes with 2019 Census living conditions", "🇰🇪")

m = load_master()
if m.empty:
    st.error("Core data files are missing. Place county_summary.csv, census_county_features.csv, county_clusters.csv and "
             "cluster_profiles.csv in the `data/` folder (see data/README.md).")
    st.dataframe(validate())
    st.stop()

c = st.columns(4)
ui.kpi(c[0], "Counties", f"{m['key'].nunique()}", "all 47 counties")
ui.kpi(c[1], "Births analysed", f"{int(national('births_analysed', 0)):,}", "KDHS 2022, births with delivery data")
ui.kpi(c[2], "Skilled birth attendance", ui.pct(national("weighted_sba_pct")), "survey-weighted, national")
ui.kpi(c[3], "County range", f"{m['weighted_pct'].min():.0f}–{m['weighted_pct'].max():.0f}%", f"{m.loc[m.weighted_pct.idxmin(),'county']} to {m.loc[m.weighted_pct.idxmax(),'county']}")

st.markdown("### The story this dashboard tells")
st.markdown("""
1. **The problem** – national skilled birth attendance is high, but it hides large county gaps *(Executive Overview)*.
2. **The geographical inequalities** – where the lagging counties are *(County Explorer)*.
3. **Who is affected** – individual and household factors linked to skilled delivery *(Maternal Health)*.
4. **The socioeconomic context** – county living conditions from the 2019 census *(Socioeconomic Factors)*.
5. **The predictive analysis** – do county indicators improve prediction, and which factors matter *(Model Performance, Interpretability)*.
6. **The county profiles** – groups of counties with similar conditions *(County Clustering)*.
7. **Child outcomes and action** – immunisation, stunting, and recommendations *(Child Health, Policy)*.
""")
ui.note("<b>Read with care.</b> All findings are <b>associations and predictive patterns, not causal effects</b>. County estimates come from a survey and carry "
        "uncertainty (95% confidence intervals are shown where available). The census (2019) and KDHS (2022) describe different moments. "
        "This is a planning aid, not a clinical tool.", "caution")

st.markdown("### Data status and validation")
v = validate()
ui.table(v)
st.caption("OK = present/valid · WARN = optional artifact missing or caution · FAIL = required input broken. Missing optional artifacts make the "
           "related sections show an explanation instead of invented numbers.")
ui.download_df(v, "data_validation_report.csv", "Download validation report")
