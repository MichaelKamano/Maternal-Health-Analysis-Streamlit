import pandas as pd
import streamlit as st
from utils import ui
from utils.data_loader import read_csv_safe, national
from utils.helpers import get_data

ui.setup("Recommendations", "Where to act first, and what to try", "📌")
m, names, prof = get_data()
nat = national("weighted_sba_pct")
fr = read_csv_safe("factor_rates.csv")

def rate(factor, level):
    if fr is None: return None
    r = fr[(fr.factor == factor) & (fr.level == level)]
    return None if r.empty else float(r.weighted_pct.iloc[0])
f = lambda x: "n/a" if x is None else f"{x:.0f}%"

under = [c for c, n in names.items() if n == "Underserved counties"][0]
u = m[m.cluster == under].sort_values("weighted_pct"); o = m[m.cluster != under]

st.markdown("### Priority counties")
ui.note(f"These {len(u)} counties average <b>{u.weighted_pct.mean():.0f}%</b> skilled birth attendance, against <b>{nat:.0f}%</b> for Kenya.")
pr = u[["county", "weighted_pct", "ci_low", "ci_high", "edu_female_no_education_pct", "light_electricity_pct", "water_piped_pct"]].round(0)
pr.columns = ["County", "Skilled births %", "Low", "High", "Women with no schooling %", "Homes with electricity %", "Homes with piped water %"]
ui.table(pr); ui.download_df(pr, "priority_counties.csv")

st.markdown("### What to do")
st.caption("**Evidence** comes from the project data. **Suggested action** is a proposal, not a proven result.")
recs = [
 ("Reach mothers who deliver without skilled help", f"Lowest county rates: " + ", ".join(f"{r.county} {r.weighted_pct:.0f}%" for r in m.nsmallest(3, 'weighted_pct').itertuples()),
  "More skilled staff and maternity capacity; outreach and transport support; link community health workers to facilities."),
 ("Keep girls in school", f"Mothers with no schooling: {f(rate('mother_education','no education'))} skilled births; with higher education: {f(rate('mother_education','higher'))}. "
  f"{u.edu_female_no_education_pct.mean():.0f}% of women have no schooling in priority counties vs {o.edu_female_no_education_pct.mean():.0f}% elsewhere.",
  "Pair health programmes with schooling and adult literacy; share health information at antenatal visits."),
 ("Ease the cost of care", f"Poorest households: {f(rate('wealth_group','poorest'))}; richest: {f(rate('wealth_group','richest'))}.",
  "Targeted vouchers or insurance enrolment for poor households; community transport."),
 ("Improve water, sanitation and power", f"Homes with electricity: {f(rate('has_electricity','Yes'))} vs {f(rate('has_electricity','No'))} without. "
  f"Priority counties: {u.light_electricity_pct.mean():.0f}% have electricity lighting, {u.water_piped_pct.mean():.0f}% piped water (others {o.light_electricity_pct.mean():.0f}% / {o.water_piped_pct.mean():.0f}%).",
  "Prioritise electricity and clean water at rural health facilities and nearby homes."),
 ("Use county-specific targets", f"County rates range from {m.weighted_pct.min():.0f}% to {m.weighted_pct.max():.0f}%; rural {f(rate('residence','rural'))} vs urban {f(rate('residence','urban'))}.",
  "Set targets per county rather than one national figure, and watch for pockets of low coverage inside high-performing counties."),
]
for title, ev, act in recs:
    with st.expander(title):
        a, b = st.columns(2)
        a.markdown(f"**Evidence**  \n{ev}")
        b.markdown(f"**Suggested action**  \n{act}")

st.markdown("### By county group")
CL = {"Underserved counties": "Expand skilled workforce and maternity facilities; outreach and transport; community health workers; schooling and basic services.",
      "Moderate-access counties": "Follow up women who deliver at home; improve water and sanitation; support clean cooking and electrification.",
      "Urban high-access counties": "Focus on quality and equity: informal settlements, poorer households, digital reminders.",
      "Higher-access counties": "Maintain performance; share lessons with other groups; watch for local pockets of low coverage."}
rows = []
for cid, nm in sorted(names.items(), key=lambda kv: m[m.cluster == kv[0]].weighted_pct.mean()):
    g = m[m.cluster == cid]
    rows.append({"Group": nm, "Counties": len(g), "Skilled births %": round(g.weighted_pct.mean()), "Suggested focus": CL.get(nm, "")})
t = pd.DataFrame(rows); ui.table(t); ui.download_df(t, "group_recommendations.csv")
ui.note("Survey estimates are uncertain, the census (2019) predates the survey (2022), and all findings are associations. Validate locally before acting.", "caution")
