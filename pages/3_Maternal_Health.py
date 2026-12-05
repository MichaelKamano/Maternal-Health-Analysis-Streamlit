import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import FIG_DIR, NAVY, TEAL, AMBER, SLATE
from utils.data_loader import read_csv_safe, have, national
from utils.visualizations import style, forest

ui.setup("Maternal Health Analysis", "Which personal and household characteristics are associated with skilled birth attendance?", "🤱")
fr = read_csv_safe("factor_rates.csv")
if fr is None:
    ui.unavailable("Factor-level estimates (factor_rates.csv)", "Run <code>python scripts/extract_from_notebook.py &lt;notebook&gt;</code> to create it from the notebook's saved outputs.")
    st.stop()
nat = national("weighted_sba_pct")
strat = read_csv_safe("factor_rates_by_stratum.csv")

ui.note("<b>Weighted vs unweighted.</b> <b>Weighted</b> rates (DHS sampling weights, 95% CIs allowing for clustering) estimate the national population of recent births; "
        "<b>unweighted</b> rates only describe the sample. They can differ a lot (e.g. 89.0% weighted vs 82.2% unweighted overall). "
        "Differences below describe associations – they do not show that any factor <i>causes</i> skilled delivery, and factors overlap (wealth, education, residence).")

with st.sidebar:
    st.markdown("#### Filters")
    group = st.selectbox("Factor group", ["Maternal", "Household", "Antenatal/postnatal"])
    facs = fr[fr.group == group][["factor", "factor_label"]].drop_duplicates()
    label = st.selectbox("Factor", facs.factor_label.tolist())
    basis = st.radio("Estimate", ["Weighted (recommended)", "Unweighted"])
    subset_label, subset_val, subset_col = "All births (national)", None, None
    if strat is not None:
        subset_col = st.selectbox("Restrict to", ["All births (national)"] + sorted(strat.stratifier.unique()))
        if subset_col != "All births (national)":
            subset_val = st.selectbox(f"{subset_col} =", sorted(strat[strat.stratifier == subset_col].stratum.unique()))
    else:
        st.caption("County / education / wealth / residence filters need `data/factor_rates_by_stratum.csv` (see README → optional exports).")

fcode = facs.loc[facs.factor_label == label, "factor"].iloc[0]
if subset_val is not None:
    d = strat[(strat.stratifier == subset_col) & (strat.stratum == subset_val) & (strat.factor == fcode)].copy()
    d["sample_pct"] = d["n"] / d["n"].sum() * 100 if len(d) else d.get("sample_pct")
    scope = f"{subset_col} = {subset_val}"
else:
    d = fr[fr.factor == fcode].copy(); scope = "all births"
if d.empty:
    ui.unavailable("This factor for the chosen subset", "Try another subset or factor."); st.stop()

col = "weighted_pct" if basis.startswith("Weighted") else "unweighted_pct"
d = d.reset_index(drop=True)
t1, t2, t3, t4 = st.tabs(["Comparison", "Composition", "Factor ranking & adjusted effects", "Correlation of household variables"])
with t1:
    fig = go.Figure(go.Bar(x=d["level"], y=d[col], marker_color=[AMBER if l else TEAL for l in d["low_n"]],
                           error_y=dict(type="data", symmetric=False, array=(d["ci_high"] - d[col]).clip(lower=0), arrayminus=(d[col] - d["ci_low"]).clip(lower=0),
                                        visible=col == "weighted_pct", color=SLATE),
                           text=d[col].round(1).astype(str) + "%", textposition="outside", customdata=d[["n"]],
                           hovertemplate="%{x}<br>%{y:.1f}% (n=%{customdata[0]})<extra></extra>"))
    if nat and subset_val is None:
        fig.add_hline(y=nat, line_dash="dash", line_color=NAVY, annotation_text=f"National weighted {nat:.1f}%")
    fig.update_yaxes(range=[0, 112], title=f"{'Weighted' if col == 'weighted_pct' else 'Unweighted'} skilled birth attendance (%)")
    ui.show(style(fig, f"{label} – {scope}", 450), key="cmp")
    st.caption("Amber bars = small groups (low n flag). Error bars: 95% CI (weighted only; not available for subset estimates unless exported).")
    ui.table(d[["level", "n", "sample_pct", "weighted_pct", "ci_low", "ci_high", "unweighted_pct", "low_n"]].rename(columns={"level": label}))
    ui.download_df(d, f"{fcode}_rates.csv", "Download this table (CSV)")
with t2:
    s = d.copy(); s["Unskilled"] = 100 - s[col]
    fig = go.Figure([go.Bar(name="Skilled attendant", x=s["level"], y=s[col], marker_color=TEAL),
                     go.Bar(name="No skilled attendant", x=s["level"], y=s["Unskilled"], marker_color=AMBER)])
    fig.update_layout(barmode="stack"); fig.update_yaxes(title="% of births in group", range=[0, 100])
    ui.show(style(fig, f"Skilled vs unskilled share within each {label.lower()} group", 400), key="stk")
    fig = px.bar(d, x="level", y="sample_pct", color_discrete_sequence=[NAVY])
    fig.update_yaxes(title="% of sample births"); fig.update_xaxes(title="")
    ui.show(style(fig, "How many births fall in each group (sample distribution)", 340), key="dist")
with t3:
    rk = read_csv_safe("factor_ranking.csv")
    if rk is not None:
        r = rk.sort_values("spread_pp")
        fig = go.Figure(go.Bar(x=r["spread_pp"], y=r["factor"], orientation="h", marker_color=[TEAL if g != "Antenatal" else AMBER for g in r["group"]],
                               customdata=r[["highest_level", "highest_pct", "lowest_level", "lowest_pct"]],
                               hovertemplate="%{y}<br>Spread %{x:.1f} pp<br>Highest: %{customdata[0]} (%{customdata[1]:.1f}%)<br>Lowest: %{customdata[2]} (%{customdata[3]:.1f}%)<extra></extra>"))
        fig.update_xaxes(title="Gap between best and worst group (percentage points)")
        ui.show(style(fig, "Which factors separate skilled from unskilled births most? (one factor at a time)", 640), key="rank")
        ui.note("Antenatal/postnatal variables (e.g. postnatal checks) are recorded <i>after or around</i> the birth and are strongly tied to health-facility use; "
                "treat them as markers of care contact rather than independent risk factors.", "caution")
    orr = read_csv_safe("adjusted_odds_ratios.csv")
    if orr is not None:
        orr = orr.assign(term=orr["factor"] + ": " + orr["level"])
        pick = st.multiselect("Show factors in adjusted model", orr.factor.unique().tolist(), default=["mother_education", "wealth_group", "partner_education", "birth_order"])
        o = orr[orr.factor.isin(pick)]
        if len(o):
            ui.show(forest(o, "term", "odds_ratio", "or_low", "or_high", "Adjusted odds ratios for skilled delivery (survey-weighted logistic regression)"), key="forest")
            st.caption("Teal = 95% CI excludes 1. Reference categories are the first/lowest level of each factor (see the notebook section 'Do the patterns hold up when factors are combined?'). Associations, not causes.")
with t4:
    c1, c2 = st.columns(2)
    with c1:
        ui.image(FIG_DIR / "household_cramers_v_1.png", "Association between household variables (Cramér's V) – notebook output")
    with c2:
        ui.image(FIG_DIR / "household_spearman_1.png", "Spearman correlation among ordered household variables – notebook output")
    ui.note("Many household variables measure nearly the same thing (a wealthy home usually has electricity, a better toilet and cleaner fuel), so single-factor gaps overlap.")
