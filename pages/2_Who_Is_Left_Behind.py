import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import NAVY, TEAL, AMBER, SLATE
from utils.data_loader import read_csv_safe, national
from utils.visualizations import style

ui.setup("Who Is Left Behind?", "Skilled birth attendance by mother and household characteristics", "👩‍👧")
fr = read_csv_safe("factor_rates.csv")
if fr is None:
    ui.unavailable("Factor results", "Run scripts/extract_from_notebook.py to create data/factor_rates.csv."); st.stop()
nat = national("weighted_sba_pct")

CHOICES = {"Mother's education": "mother_education", "Household wealth": "wealth_group", "Urban or rural": "residence",
           "Mother's age at birth": "mother_age_at_birth", "Birth order": "birth_order", "Marital status": "marital_status",
           "Household has electricity": "has_electricity", "Toilet type": "toilet_type", "Cooking fuel": "cooking_fuel", "Main water source": "water_source"}
with st.sidebar:
    label = st.selectbox("Compare by", list(CHOICES))
    weighted = st.toggle("Use survey weights (recommended)", value=True, help="Weighted figures represent all births in Kenya; unweighted figures only describe the survey sample.")

d = fr[(fr.factor == CHOICES[label]) & (fr.level != "Missing")].copy()
col = "weighted_pct" if weighted else "unweighted_pct"
d = d[d.n >= 30]
hi, lo = d.loc[d[col].idxmax()], d.loc[d[col].idxmin()]
c = st.columns(3)
ui.kpi(c[0], "Highest group", f"{hi[col]:.0f}%", str(hi.level))
ui.kpi(c[1], "Lowest group", f"{lo[col]:.0f}%", str(lo.level), warn=True)
ui.kpi(c[2], "Gap", f"{hi[col] - lo[col]:.0f} points", "between highest and lowest")
st.write("")

fig = go.Figure(go.Bar(x=d["level"], y=d[col], marker_color=[AMBER if v == lo[col] else TEAL for v in d[col]],
                       error_y=dict(type="data", symmetric=False, array=(d["ci_high"] - d[col]).clip(lower=0), arrayminus=(d[col] - d["ci_low"]).clip(lower=0),
                                    visible=weighted, color=SLATE),
                       text=d[col].round(0).astype(int).astype(str) + "%", textposition="outside", customdata=d[["n"]],
                       hovertemplate="%{x}<br>%{y:.1f}% (%{customdata[0]} births)<extra></extra>"))
fig.add_hline(y=nat, line_dash="dash", line_color=NAVY, annotation_text=f"Kenya {nat:.0f}%", annotation_position="top left")
fig.update_yaxes(range=[0, 115], title="Births with a skilled attendant (%)"); fig.update_xaxes(title="", tickangle=-25 if len(d) > 5 else 0)
ui.show(style(fig, label, 440), key="bar")
st.caption("Black lines show the 95% range of uncertainty. Groups with fewer than 30 births are hidden. Amber = lowest group.")

with st.expander("Which factors show the biggest gaps?"):
    rk = read_csv_safe("factor_ranking.csv")
    if rk is not None:
        r = rk[rk.group != "Antenatal"].sort_values("spread_pp").tail(10)
        fig = go.Figure(go.Bar(x=r["spread_pp"], y=r["factor"], orientation="h", marker_color=NAVY))
        fig.update_xaxes(title="Gap between best and worst group (percentage points)")
        ui.show(style(fig, "", 380), key="rank")
        st.caption("Factors overlap (wealthier homes also tend to have electricity and better toilets), so gaps should not be added together.")
with st.expander("About these results"):
    st.markdown("Weighted figures use the survey's sampling weights so they represent Kenya's births. These are associations only: a gap between groups does not prove one factor causes the other.")
ui.download_df(d[["level", "n", "weighted_pct", "ci_low", "ci_high", "unweighted_pct"]], f"{CHOICES[label]}.csv", "Download this table")
