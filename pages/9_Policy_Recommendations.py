import pandas as pd
import streamlit as st
from utils import ui
from utils.data_loader import read_csv_safe, national
from utils.helpers import get_data

ui.setup("Insights and Policy Recommendations", "From observed evidence to proposed action for county health planners", "📌")
m, names, prof = get_data()
nat = national("weighted_sba_pct")
fr = read_csv_safe("factor_rates.csv")

def rate(factor, level):
    if fr is None: return None
    r = fr[(fr.factor == factor) & (fr.level == level)]
    return None if r.empty else float(r.weighted_pct.iloc[0])

under = [c for c, n in names.items() if n == "Underserved counties"][0]
u = m[m.cluster == under].sort_values("weighted_pct")
ulist = ", ".join(u.county)
um = u[["edu_female_no_education_pct", "edu_female_secondary_plus_pct", "light_electricity_pct", "water_piped_pct", "water_surface_pct", "fuel_firewood_pct"]].mean()
om = m[m.cluster != under][["edu_female_no_education_pct", "edu_female_secondary_plus_pct", "light_electricity_pct", "water_piped_pct", "water_surface_pct", "fuel_firewood_pct"]].mean()
low = m.nsmallest(5, "weighted_pct")

ui.note("<b>How to read this page.</b> The <b>Observed finding</b> columns come from the project's data. <b>Suggested intervention</b> and <b>Why relevant</b> are <i>proposals</i> "
        "for discussion – the analysis shows associations, not that an intervention will work. Priority = counties in the lowest-coverage cluster, ordered by skilled birth attendance.", "caution")

st.markdown("#### Priority counties")
pr = u[["county", "weighted_pct", "ci_low", "ci_high", "n", "edu_female_no_education_pct", "light_electricity_pct", "water_surface_pct"]].round(1)
ui.table(pr.rename(columns={"county": "County", "weighted_pct": "Weighted SBA %", "ci_low": "CI low", "ci_high": "CI high", "n": "Births (n)",
                            "edu_female_no_education_pct": "Women no education %", "light_electricity_pct": "Electricity %", "water_surface_pct": "Surface water %"}))
ui.download_df(pr, "priority_counties.csv")

ed_lo, ed_hi = rate("mother_education", "no education"), rate("mother_education", "higher")
w_lo, w_hi = rate("wealth_group", "poorest"), rate("wealth_group", "richest")
t_lo, t_hi = rate("toilet_type", "no facility/bush/field"), rate("toilet_type", "flush to septic tank")
e_no, e_yes = rate("has_electricity", "No"), rate("has_electricity", "Yes")
r_ru, r_ur = rate("residence", "rural"), rate("residence", "urban")
f = lambda x: "n/a" if x is None else f"{x:.1f}%"

recs = [
 ("1. Maternal healthcare access", f"Lowest-coverage cluster averages {u.weighted_pct.mean():.1f}% vs {nat:.1f}% nationally; lowest counties: " + ", ".join(f"{r.county} ({r.weighted_pct:.0f}%)" for r in low.itertuples()),
  ulist, "County skilled-birth rate (KDHS)", "Expand skilled birth workforce and maternity capacity; mobile outreach and transport support for remote/pastoralist areas; link community health workers to facility delivery.",
  "Targets the counties furthest below the national figure, where the confidence intervals sit clearly under the national estimate."),
 ("2. Female education", f"Weighted SBA: {f(ed_lo)} for mothers with no education vs {f(ed_hi)} with higher education. Priority-cluster counties average {um.edu_female_no_education_pct:.1f}% of women with no education (other counties {om.edu_female_no_education_pct:.1f}%).",
  ulist, "Women with no education (%), secondary+ (%)", "Pair health programmes with girls' schooling retention and adult literacy; health-literacy sessions at antenatal contacts.",
  "Education is among the strongest individual-level associations and stays significant after adjustment for wealth and residence."),
 ("3. Household economic conditions", f"Weighted SBA: {f(w_lo)} in the poorest wealth group vs {f(w_hi)} in the richest.",
  "Counties with high poverty (see Maternal Health page)", "Household wealth group (KDHS)", "Reduce cost and transport barriers: targeted maternity vouchers/insurance enrolment for poorest households; community transport schemes.",
  "The wealth gap persists in the adjusted analysis (odds ratios of 1.4–4.2 for richer groups vs the poorest)."),
 ("4. Water and sanitation", f"Weighted SBA: {f(t_lo)} where households have no toilet facility vs {f(t_hi)} with flush-to-septic. Priority cluster: {um.water_piped_pct:.1f}% piped water, {um.water_surface_pct:.1f}% surface water (others {om.water_piped_pct:.1f}% / {om.water_surface_pct:.1f}%).",
  ulist, "Piped water %, surface water %, toilet type", "Invest in water and sanitation at facilities and households alongside maternal programmes.",
  "Sanitation/water indicators mark general service deprivation; facility WASH also supports safe delivery. Association only."),
 ("5. Electricity and infrastructure", f"Weighted SBA: {f(e_yes)} with household electricity vs {f(e_no)} without. Priority cluster: {um.light_electricity_pct:.1f}% electricity lighting vs {om.light_electricity_pct:.1f}% elsewhere; {um.fuel_firewood_pct:.1f}% cook with firewood.",
  ulist, "Electricity lighting %, firewood %", "Prioritise electrification and clean-energy upgrades at rural health facilities; extend mobile/phone coverage for emergency contact.",
  "Electricity access is a marker of infrastructure reach and appears among top SHAP/permutation predictors."),
 ("6. Geographical inequalities", f"County rates span {m.weighted_pct.min():.1f}% ({m.loc[m.weighted_pct.idxmin(),'county']}) to {m.weighted_pct.max():.1f}% ({m.loc[m.weighted_pct.idxmax(),'county']}). Rural {f(r_ru)} vs urban {f(r_ur)}.",
  ulist, "Residence, county SBA", "Use county-specific targets rather than one national figure; monitor pockets of low coverage inside high-performing counties.",
  "Averages hide variation; survey CIs show which county gaps are reliably below the national estimate."),
]
st.markdown("#### Recommendations by theme")
rec = pd.DataFrame(recs, columns=["Theme", "Observed finding (data)", "Affected counties / clusters", "Supporting indicator", "Suggested intervention (proposal)", "Why it may be relevant"])
for _, r in rec.iterrows():
    with st.expander(r["Theme"], expanded=r["Theme"].startswith("1")):
        a, b = st.columns(2)
        a.markdown(f"**Observed finding**  \n{r['Observed finding (data)']}")
        a.markdown(f"**Affected counties/clusters**  \n{r['Affected counties / clusters']}")
        a.markdown(f"**Supporting indicator**  \n{r['Supporting indicator']}")
        b.markdown(f"**Suggested intervention** *(proposal)*  \n{r['Suggested intervention (proposal)']}")
        b.markdown(f"**Why it may be relevant**  \n{r['Why it may be relevant']}")

st.markdown("#### 7. Cluster-specific interventions")
CL_INT = {  # interventions as proposed in the notebook's 'Intervention recommendations' section
    "Underserved counties": "Expand skilled workforce and upgrade maternity facilities; mobile outreach and transport support; train and link community health workers; pair with female education/literacy; basic services (electricity, water) at facilities.",
    "Moderate-access counties": "Close the remaining gap: community health worker follow-up for women who deliver at home; improve water and sanitation; awareness on risks of home delivery; support clean cooking and electrification.",
    "Urban high-access counties": "Coverage already high - focus on quality and equity: target informal settlements and poorer households; digital tools (SMS reminders, telehealth, antenatal tracking); monitor within-county gaps.",
    "Higher-access counties": "Maintain performance; share lessons with lower-performing clusters; keep monitoring for pockets of low coverage; use as peer-learning sites.",
}
rows = []
for cid, nm in sorted(names.items(), key=lambda kv: m[m.cluster == kv[0]].weighted_pct.mean()):
    g = m[m.cluster == cid]
    rows.append({"Cluster": nm, "Counties": len(g), "Mean SBA %": round(g.weighted_pct.mean(), 1), "Members": ", ".join(g.sort_values("weighted_pct").county),
                 "No-education %": round(g.edu_female_no_education_pct.mean(), 1), "Electricity %": round(g.light_electricity_pct.mean(), 1), "Piped water %": round(g.water_piped_pct.mean(), 1),
                 "Proposed intervention (from notebook)": CL_INT.get(nm, "")})
ct = pd.DataFrame(rows); ui.table(ct)
ui.download_df(ct, "cluster_interventions.csv"); ui.download_df(rec, "recommendations.csv", "Download recommendations (CSV)")
ui.note("<b>Limits.</b> Survey county estimates are uncertain; the census (2019) predates the survey (2022); the analysis lacks miscarriage/stillbirth data; "
        "model and correlation results describe associations. Use these as a starting point for local validation, not as a substitute for it.")
