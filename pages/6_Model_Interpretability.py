import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from utils import ui
from utils.config import FIG_DIR, NAVY, TEAL, AMBER, SLATE
from utils.data_loader import read_csv_safe
from utils.visualizations import style

ui.setup("Model Interpretability (SHAP)", "Which factors contribute most to the neural-network predictions?", "🔍")
imp = read_csv_safe("importance_comparison.csv")
if imp is None:
    ui.unavailable("SHAP / permutation comparison", "Run scripts/extract_from_notebook.py to create importance_comparison.csv."); st.stop()

ui.note("<b>What was interpreted.</b> SHAP and permutation importance were computed for the <b>Model B neural network (MLP)</b> only, using a 100-observation SHAP explanation sample "
        "and permutation importance measured as the drop in weighted ROC-AUC. The table below lists the notebook's <b>top 15 predictors</b> (the printed ranking). "
        "<b>SHAP for Model A and for the tree models was not run</b>; for those the notebook provides Gini importances (shown at the bottom).", "info")

tab1, tab2, tab3, tab4 = st.tabs(["Combined ranking", "SHAP vs permutation", "SHAP beeswarm", "Model A vs B (tree importances)"])
with tab1:
    d = imp.sort_values("final_rank")
    fig = go.Figure(go.Bar(x=d["average_rank"], y=d["predictor"], orientation="h", marker_color=TEAL, text=d["final_rank"].map(lambda r: f"#{r}"), textposition="outside"))
    fig.update_yaxes(autorange="reversed"); fig.update_xaxes(title="Average of SHAP rank and permutation rank (lower = more important)")
    ui.show(style(fig, "Combined predictor ranking – MLP Model B", 520), key="comb")
    ui.table(d.round(4)); ui.download_df(d, "importance_comparison.csv")
with tab2:
    metric = st.radio("Show", ["SHAP importance (mean |SHAP|, grouped by predictor)", "Permutation importance (drop in weighted ROC-AUC)"], horizontal=True)
    col = "shap_importance" if metric.startswith("SHAP") else "permutation_importance"
    d = imp.sort_values(col)
    fig = go.Figure(go.Bar(x=d[col], y=d["predictor"], orientation="h", marker_color=NAVY if col == "shap_importance" else AMBER))
    ui.show(style(fig, metric, 500), key="one")
    fig = px.scatter(imp, x="shap_rank", y="permutation_rank", text="predictor", color_discrete_sequence=[TEAL])
    fig.update_traces(textposition="top center", marker_size=10)
    fig.add_shape(type="line", x0=1, y0=1, x1=21, y1=21, line=dict(dash="dash", color=SLATE))
    fig.update_xaxes(title="SHAP rank (1 = most important)"); fig.update_yaxes(title="Permutation rank")
    ui.show(style(fig, "Agreement between the two methods (points near the dashed line agree)", 520), key="agree")
    ui.note("Birth order, light-paraffin share and partner's education rank high under both methods. Methods differ by design: SHAP attributes each prediction to features "
            "(grouped here by original predictor), permutation importance measures how much held-out performance drops when a predictor is shuffled – so rankings need not match "
            "(e.g. clean-fuel share is #4 by permutation but #17 by SHAP).")
with tab3:
    c1, c2 = st.columns([1.2, 1])
    with c1:
        ui.image(FIG_DIR / "shap_model_b_1.png", "SHAP summary (beeswarm) – MLP Model B")
    with c2:
        ui.image(FIG_DIR / "shap_model_b_2.png", "Mean |SHAP| importance – MLP Model B")
    st.markdown("##### Plain-language reading (supported by the notebook's SHAP plot)")
    st.markdown("""
- **Birth order:** higher birth order pushes predictions toward *no skilled attendant*, lower birth orders toward skilled. Consistent with the 5th+ birth gap in the Maternal Health page.
- **Electricity access (household) and mobile phone:** having them pushes predictions toward skilled attendance.
- **County share of women with no education:** higher values push predictions toward unskilled; county internet use pushes the other way.
- **Education, wealth, residence:** having no education (mother or partner) or being in the poorest wealth group lowers the predicted chance; secondary/higher education and urban residence raise it.
- **Light-paraffin share (county):** higher values push toward skilled attendance. This is **counter-intuitive** and may reflect overlap (collinearity) with the other county indicators rather than a protective effect of paraffin – do not read it as such.
""")
    ui.note("<b>Importance ≠ causation.</b> These plots show what the model relies on to predict, given correlated inputs. They do not show that changing a factor would change a woman's chance of a skilled delivery. "
            "SHAP was computed on only 100 explained observations, so rankings below the top few are unstable.", "caution")
with tab4:
    which = st.selectbox("Model", ["Random Forest", "XGBoost", "Decision Tree"])
    key = {"Random Forest": "random_forest", "XGBoost": "xgboost", "Decision Tree": "decision_tree"}[which]
    c1, c2 = st.columns(2)
    with c1:
        ui.image(FIG_DIR / f"{key}_importance_1.png", f"{which} – Model A (individual/household)")
    with c2:
        ui.image(FIG_DIR / f"{key}_importance_2.png", f"{which} – Model B (+ county census indicators)")
    ui.note("Gini importances are tree-structure based and favour high-cardinality or correlated variables. In Model A, poorest wealth group, mother's education and electricity lead; "
            "compare Model B to see whether county indicators (e.g. women's internet use, no-education share) enter the top predictors.")
