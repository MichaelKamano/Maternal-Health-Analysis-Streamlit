import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import FIG_DIR, NAVY, TEAL, AMBER, SLATE
from utils.data_loader import read_csv_safe
from utils.visualizations import style

ui.setup("Models: A vs B", "Does adding county census data help predict skilled birth attendance?", "🤖")
cv, te, cm = read_csv_safe("model_cv_results.csv"), read_csv_safe("model_test_results.csv"), read_csv_safe("confusion_matrices.csv")
imp = read_csv_safe("importance_comparison.csv")
if cv is None and te is None:
    ui.unavailable("Model results", "Run scripts/extract_from_notebook.py to create the model result files."); st.stop()

# ---- Model A / Model B cards ------------------------------------------------------------
a, b = st.columns(2)
a.markdown(f"""<div style="border:2px solid {NAVY};border-radius:12px;padding:1rem 1.2rem;background:white;height:100%">
<span class="chip" style="background:{NAVY}">MODEL A</span>
<h3 style="margin:.4rem 0">Personal &amp; household factors</h3>
<p style="margin:0;color:#4A5A6A">22 predictors about the mother and her home: education, wealth, urban/rural, birth order, age, toilet, electricity, cooking fuel…</p></div>""", unsafe_allow_html=True)
b.markdown(f"""<div style="border:2px solid {TEAL};border-radius:12px;padding:1rem 1.2rem;background:white;height:100%">
<span class="chip" style="background:{TEAL}">MODEL B</span>
<h3 style="margin:.4rem 0">Model A + county census data</h3>
<p style="margin:0;color:#4A5A6A">33 predictors: everything in Model A <b>plus 11 county conditions</b> from the 2019 census (water, electricity, clean fuel, internet, women's schooling).</p></div>""", unsafe_allow_html=True)
st.write("")

# ---- A vs B chart -----------------------------------------------------------------------
rows = []
if cv is not None:
    for _, r in cv.iterrows():
        rows.append({"Model": f"{r.model}", "Tested by": "cross-validation", "Set": r.feature_set, "AUC": r.cv_roc_auc})
if te is not None:
    for _, r in te.iterrows():
        rows.append({"Model": f"{r.model}", "Tested by": "held-out test", "Set": r.feature_set, "AUC": r.roc_auc})
d = pd.DataFrame(rows)
d["Model set"] = d["Set"].map({"A": "Model A", "B": "Model B"})
d["label"] = d["Model"] + "<br><sub>" + d["Tested by"] + "</sub>"
fig = px.bar(d, x="label", y="AUC", color="Model set", barmode="group", color_discrete_map={"Model A": NAVY, "Model B": TEAL}, text=d["AUC"].round(3))
fig.update_yaxes(range=[0.8, 0.9], title="AUC score (1 = perfect, 0.5 = guessing)"); fig.update_xaxes(title="")
ui.show(style(fig, "Model A vs Model B", 430), key="ab")

pair = d.pivot_table(index=["Model", "Tested by"], columns="Set", values="AUC").reset_index()
pair["gain"] = pair["B"] - pair["A"]
best = d.loc[d.AUC.idxmax()]
c = st.columns(3)
ui.kpi(c[0], "Models where B beats A", f"{int((pair.gain > 0).sum())} of {len(pair)}", "county data helped every time" if (pair.gain > 0).all() else "")
ui.kpi(c[1], "Typical gain from county data", f"+{pair.gain.mean():.3f} AUC", f"range +{pair.gain.min():.3f} to +{pair.gain.max():.3f}")
ui.kpi(c[2], "Highest score", f"{best.AUC:.3f}", f"{best.Model} (Model {best.Set}, {best['Tested by']})")
ui.note("<b>In short:</b> adding county census data improves prediction slightly, but most of the signal is already in personal and household factors. "
        "Scores from <i>cross-validation</i> and the <i>held-out test</i> come from different data, so compare A with B within a model, not across the two groups.")

# ---- What drives predictions ------------------------------------------------------------
st.markdown("### What drives the predictions?")
if imp is not None:
    top = imp.sort_values("final_rank").head(10).iloc[::-1]
    nice = lambda s: s.replace("_pct", " (county)").replace("_", " ")
    fig = go.Figure(go.Bar(x=top["average_rank"].max() + 1 - top["average_rank"], y=top["predictor"].map(nice), orientation="h", marker_color=TEAL))
    fig.update_xaxes(title="Importance (longer bar = more important)", showticklabels=False)
    ui.show(style(fig, "Top 10 predictors in Model B (neural network)", 400), key="imp")
    st.markdown("- **Education:** having no schooling (mother or partner) lowers the predicted chance; secondary or higher raises it.\n"
                "- **Birth order:** later births are less likely to have a skilled attendant.\n"
                "- **Electricity:** homes with electricity are more likely to.\n"
                "- Importance shows what the model uses, **not what causes** better care.")
else:
    ui.unavailable("Predictor importance", "importance_comparison.csv is missing.")

# ---- Detail on demand -------------------------------------------------------------------
with st.expander("Full results table"):
    if cv is not None:
        st.markdown("**Cross-validation (training data)**"); ui.table(cv.drop(columns="evaluation").round(3))
    if te is not None:
        st.markdown("**Held-out test (weighted columns start with w_)**"); ui.table(te.drop(columns="evaluation").round(3))
        ui.download_df(te, "model_test_results.csv")
with st.expander("Confusion matrices and curves"):
    if cm is not None:
        cols = st.columns(len(cm))
        for col, (_, r) in zip(cols, cm.iterrows()):
            z = [[r.tn, r.fp], [r.fn, r.tp]]
            fig = go.Figure(go.Heatmap(z=z, x=["Pred. no", "Pred. yes"], y=["Actual no", "Actual yes"], colorscale=[[0, "#EAF6F5"], [1, NAVY]], text=z, texttemplate="%{text}", showscale=False))
            fig.update_yaxes(autorange="reversed")
            with col:
                ui.show(style(fig, f"{r.model} {r.feature_set}", 260), key=f"cm_{r.model}_{r.feature_set}")
    c1, c2 = st.columns(2)
    with c1: ui.image(FIG_DIR / "mlp_curves_2.png", "ROC curves (neural network, test data)")
    with c2: ui.image(FIG_DIR / "mlp_curves_3.png", "Precision–recall curves (neural network, test data)")
with st.expander("About these results"):
    st.markdown("""
- Data were split by survey cluster so no cluster appears in both training and test data (9,337 training and 2,391 test births).
- Cross-validation applies to logistic regression, decision tree, random forest and XGBoost. The neural networks are scored on the held-out test data.
- Importance (SHAP and permutation) was computed for the Model B neural network only, on 100 explained births.
- Some notebook text quotes older numbers; this page uses the executed notebook outputs.
""")
