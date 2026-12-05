import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import FIG_DIR, NAVY, TEAL, AMBER, SLATE
from utils.data_loader import read_csv_safe, national
from utils.visualizations import style, heatmap

ui.setup("Machine Learning Model Performance", "Do county-level census indicators improve prediction of skilled birth attendance?", "🤖")
cv, te, cm = read_csv_safe("model_cv_results.csv"), read_csv_safe("model_test_results.csv"), read_csv_safe("confusion_matrices.csv")
if cv is None and te is None:
    ui.unavailable("Model results", "Run <code>python scripts/extract_from_notebook.py</code> or supply model_cv_results.csv / model_test_results.csv."); st.stop()

ui.note("<b>Model A</b> = individual and household features (22 predictors). <b>Model B</b> = Model A + 11 county-level census indicators (33 predictors). "
        "Data were split by survey cluster (PSU) – 9,337 training births (1,344 PSUs) and 2,391 held-out test births (336 PSUs) – so no cluster appears on both sides.")
ui.note("<b>Two different evaluation protocols – do not compare across them directly.</b> Logistic regression, decision tree, random forest and XGBoost are reported as "
        "<b>5-fold group cross-validation on the training split</b> (unweighted, mean ROC-AUC). The MLP and categorical-embedding networks are reported on the "
        "<b>held-out test split</b>, both unweighted and survey-weighted. Weighted metrics are only available for the neural networks.", "caution")

with st.sidebar:
    st.markdown("#### Select")
    names = (cv.model.unique().tolist() if cv is not None else []) + (te.model.unique().tolist() if te is not None else [])
    chosen = st.selectbox("Model", names)
    fset = st.radio("Feature set", ["A", "B", "Both"], index=2, horizontal=True)

t1, t2, t3, t4 = st.tabs(["Comparison tables", "Model A vs Model B", "Curves & confusion matrices", "Selected model"])
with t1:
    if cv is not None:
        st.markdown("##### Group cross-validation (training split)")
        ui.table(cv.drop(columns="evaluation").rename(columns=lambda c: c.replace("cv_", "").replace("_", " ").upper() if c.startswith("cv_") else c).round(4))
        st.caption("'None' / blank = metric not reported in the notebook for that model. ROC-AUC std across folds was ≈0.012 for logistic regression.")
        fig = px.bar(cv, x="model", y="cv_roc_auc", color="feature_set", barmode="group", color_discrete_map={"A": NAVY, "B": TEAL}, text=cv["cv_roc_auc"].round(3))
        fig.update_yaxes(range=[0.78, 0.9], title="CV ROC-AUC"); fig.update_xaxes(title="")
        ui.show(style(fig, "Cross-validated ROC-AUC by model and feature set", 400), key="cvbar")
    if te is not None:
        st.markdown("##### Held-out test split")
        show = te.drop(columns="evaluation").round(4)
        ui.table(show)
        ui.download_df(te, "model_test_results.csv", "Download test results (CSV)")
        m1 = te.melt(id_vars=["model", "feature_set"], value_vars=["roc_auc", "w_roc_auc", "pr_auc", "w_pr_auc"], var_name="metric", value_name="value")
        m1["label"] = m1["model"] + " " + m1["feature_set"]
        lab = {"roc_auc": "ROC-AUC (unweighted)", "w_roc_auc": "ROC-AUC (weighted)", "pr_auc": "PR-AUC (unweighted)", "w_pr_auc": "PR-AUC (weighted)"}
        m1["metric"] = m1["metric"].map(lab)
        fig = px.bar(m1, x="label", y="value", color="metric", barmode="group", color_discrete_sequence=[NAVY, TEAL, AMBER, "#7A5195"])
        fig.update_yaxes(range=[0.8, 1.0], title="Score"); fig.update_xaxes(title="")
        ui.show(style(fig, "Neural networks – ROC-AUC and PR-AUC on the test split (weighted vs unweighted labelled)", 420), key="tebar")
    best_cv = cv.loc[cv.cv_roc_auc.idxmax()] if cv is not None else None
    best_te = te.loc[te.roc_auc.idxmax()] if te is not None else None
    c = st.columns(2)
    if best_cv is not None:
        ui.kpi(c[0], "Best in group CV", f"{best_cv.model} (Model {best_cv.feature_set})", f"ROC-AUC {best_cv.cv_roc_auc:.4f} (training-split CV)")
    if best_te is not None:
        ui.kpi(c[1], "Best on held-out test", f"{best_te.model} (Model {best_te.feature_set})", f"ROC-AUC {best_te.roc_auc:.4f} · weighted {best_te.w_roc_auc:.4f}")
    ui.note("The notebook's own tree-model summary names Random Forest (Model B) best under group CV. The embedding network B scores highest on the test split, but the test "
            "and CV figures come from different data and cannot be ranked against each other. Differences between the top models are small (≈0.002–0.01 AUC).")
with t2:
    rows = []
    if cv is not None:
        for mdl, g in cv.groupby("model"):
            a, b = g[g.feature_set == "A"].cv_roc_auc.iloc[0], g[g.feature_set == "B"].cv_roc_auc.iloc[0]
            rows.append({"Model": mdl, "Protocol": "Group CV (train)", "Model A": a, "Model B": b, "Δ (B−A)": b - a})
    if te is not None:
        for mdl, g in te.groupby("model"):
            for metric, nm in [("roc_auc", "Test ROC-AUC"), ("w_roc_auc", "Test weighted ROC-AUC")]:
                a, b = g[g.feature_set == "A"][metric].iloc[0], g[g.feature_set == "B"][metric].iloc[0]
                rows.append({"Model": mdl, "Protocol": nm, "Model A": a, "Model B": b, "Δ (B−A)": b - a})
    d = pd.DataFrame(rows)
    ui.table(d.round(4))
    fig = px.bar(d, x="Model", y="Δ (B−A)", color="Protocol", barmode="group", color_discrete_sequence=[NAVY, TEAL, AMBER])
    fig.add_hline(y=0, line_color=SLATE)
    ui.show(style(fig, "Change in ROC-AUC when county census indicators are added (Model B − Model A)", 420), key="delta")
    pos = (d["Δ (B−A)"] > 0).sum()
    ui.note(f"<b>Does county context help?</b> Model B scores higher than Model A in {pos} of {len(d)} comparisons, with gains of about "
            f"{d['Δ (B−A)'].min():+.3f} to {d['Δ (B−A)'].max():+.3f} ROC-AUC. The improvement is consistent in direction but <b>small</b>: for logistic regression, "
            "the fold-to-fold standard deviation of AUC (≈0.012) is larger than the gain (+0.005), so with this evidence county indicators add modest, not decisive, predictive value. "
            "Individual and household factors already carry most of the signal. This is predictive performance, not proof that county conditions cause better access.")
with t3:
    c1, c2 = st.columns(2)
    with c1:
        ui.image(FIG_DIR / "logistic_cv_roc_pr_1.png", "Logistic regression ROC (out-of-fold, training split)")
        ui.image(FIG_DIR / "mlp_curves_2.png", "MLP ROC curves (held-out test split)")
    with c2:
        ui.image(FIG_DIR / "logistic_cv_roc_pr_2.png", "Logistic regression precision–recall (out-of-fold)")
        ui.image(FIG_DIR / "mlp_curves_3.png", "MLP precision–recall curves (held-out test split)")
    st.caption("ROC/PR curves are shown as the notebook's own figures: point-level curve data was not exported. Curves for the tree models are not available.")
    if cm is not None:
        st.markdown("##### Confusion matrices – test split (unweighted counts)")
        cols = st.columns(len(cm))
        for col, (_, r) in zip(cols, cm.iterrows()):
            z = [[r.tn, r.fp], [r.fn, r.tp]]
            fig = go.Figure(go.Heatmap(z=z, x=["Pred. unskilled", "Pred. skilled"], y=["Actual unskilled", "Actual skilled"], colorscale=[[0, "#EAF6F5"], [1, NAVY]],
                                       text=z, texttemplate="%{text}", showscale=False))
            fig.update_yaxes(autorange="reversed")
            with col:
                ui.show(style(fig, f"{r.model} {r.feature_set}", 300), key=f"cm_{r.model}_{r.feature_set}")
        ui.note("The networks were trained with class weights, so they catch most unskilled births (recall for the minority class is high) at the cost of flagging many skilled births as unskilled – accuracy (≈0.75) is below the ≈0.79 share of skilled births in the test split, which is the accuracy of always predicting 'skilled'. Accuracy alone is therefore misleading here; recall, PR-AUC and weighted metrics matter more.")
with t4:
    st.markdown(f"##### {chosen}")
    pieces = []
    if cv is not None and chosen in cv.model.values:
        d = cv[cv.model == chosen]; d = d if fset == "Both" else d[d.feature_set == fset]
        st.markdown("Group cross-validation (training split)"); ui.table(d.drop(columns="evaluation").round(4))
    if te is not None and chosen in te.model.values:
        d = te[te.model == chosen]; d = d if fset == "Both" else d[d.feature_set == fset]
        st.markdown("Held-out test split"); ui.table(d.drop(columns="evaluation").round(4))
    notes = {"Logistic Regression": "Interpretable baseline; weighted logistic odds ratios are on the Maternal Health page.",
             "MLP": "PyTorch multilayer perceptron with class-weighted loss and early stopping.",
             "Embedding MLP": "MLP with learned embeddings for county and mother's education (transfer-style experiment). Gains over the plain MLP are modest."}
    st.caption(notes.get(chosen, "Tuned with grid search and group cross-validation."))
    ui.image(FIG_DIR / "mlp_curves_1.png", "MLP training curves") if chosen == "MLP" else None

with st.expander("Reproducibility notes – discrepancies inside the notebook"):
    st.markdown("""
- Markdown commentary in the notebook quotes **older** numbers (e.g. logistic ROC-AUC 0.843/0.851 with 29/40 features; random forest 0.8568/0.8603; XGBoost parameters that differ from the executed cell). 
  This dashboard uses the **executed cell outputs** (22 features in Model A, 33 in Model B; logistic 0.8509/0.8556; RF 0.8557/0.8619; XGBoost 0.8522/0.8598).
- The logistic-regression commentary mentions ≈99.9% accuracy and delivery-attendant variables (doctor, nurse/midwife) as the main drivers. That does not match the executed outputs (≈85% accuracy; wealth and education among the top coefficients) and looks like text from an earlier version of the analysis. The executed leakage audit passed for the final run.
- Only the MLP and embedding networks have both unweighted and survey-weighted test metrics. Precision/recall/F1 for tree models and test-set results for LR/tree models are not in the notebook outputs.
- Please re-run and update the notebook text so the report and dashboard agree.
""")
