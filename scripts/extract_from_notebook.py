"""
Extract AGGREGATED results from the *saved outputs* of Master_Final_Notebook.ipynb
into the CSV / PNG artifacts the dashboard reads. No raw DHS records are touched:
only tables and figures that were already printed/plotted in the notebook.

Usage:  python scripts/extract_from_notebook.py path/to/Master_Final_Notebook.ipynb

Parsed from printed tables:
    factor_rates.csv, factor_ranking.csv, adjusted_odds_ratios.csv, importance_comparison.csv
Transcribed from the notebook's printed metrics:
    model_cv_results.csv, model_test_results.csv, confusion_matrices.csv, national_summary.csv
Figures copied from cell outputs: assets/notebook_figures/*.png
"""
import base64, json, re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, FIG = ROOT / "data", ROOT / "assets" / "notebook_figures"
NB = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Master_Final_Notebook.ipynb"
cells = json.load(open(NB, encoding="utf-8"))["cells"]


def out_texts(i):
    """Text outputs (stream + text/plain) of code cell i."""
    res = []
    for o in cells[i].get("outputs", []):
        if o.get("output_type") == "stream":
            res.append("".join(o["text"]))
        elif "data" in o and "text/plain" in o["data"]:
            res.append("".join(o["data"]["text/plain"]))
    return res


FACTORS = {  # cell index -> [(column, group, label)] in the order analyze() was called
    47: [("mother_education", "Maternal", "Mother's education"), ("partner_education", "Maternal", "Partner's education")],
    49: [("mother_age_at_birth", "Maternal", "Mother's age at birth"), ("birth_order", "Maternal", "Birth order")],
    51: [("birth_interval", "Maternal", "Preceding birth interval"), ("marital_status", "Maternal", "Marital status")],
    53: [("health_decision_maker", "Maternal", "Who decides on mother's health care"), ("multiple_birth", "Maternal", "Multiple birth"), ("child_sex", "Maternal", "Child sex")],
    55: [("out_anc_visits", "Antenatal/postnatal", "Antenatal visits"), ("out_anc_first_month", "Antenatal/postnatal", "Month of first antenatal visit"),
         ("out_iron_in_pregnancy", "Antenatal/postnatal", "Iron in pregnancy"), ("out_pnc_mother_checked", "Antenatal/postnatal", "Postnatal check (mother)"),
         ("out_pnc_child_checked", "Antenatal/postnatal", "Postnatal check (child)")],
    58: [("wealth_group", "Household", "Household wealth group"), ("residence", "Household", "Place of residence")],
    60: [("household_size", "Household", "Household size"), ("water_source", "Household", "Main water source"),
         ("toilet_type", "Household", "Toilet type"), ("cooking_fuel", "Household", "Cooking fuel")],
    62: [("has_electricity", "Household", "Household has electricity"), ("has_mobile_phone", "Household", "Household has a mobile phone")],
    64: [("distance_problem_big", "Household", "Distance to facility is a big problem"), ("money_problem_big", "Household", "Money is a big problem for care")],
}
ROW = re.compile(r"^\s*(.+?)\s+(\d+)\s+([\d.]+|nan)\s+([\d.]+|nan)\s+([\d.]+|nan)\s+([\d.]+|nan)\s+([\d.]+|nan)\s+(True|False)\s*$")
rows = []
for cell, specs in FACTORS.items():
    tables = [t for t in out_texts(cell) if "weighted_pct" in t and "level" in t]
    assert len(tables) == len(specs), f"cell {cell}: expected {len(specs)} tables, found {len(tables)}"
    for (col, grp, label), txt in zip(specs, tables):
        for line in txt.splitlines():
            m = ROW.match(line)
            if m:
                lvl, n, sp, wp, lo, hi, up, low_n = m.groups()
                rows.append(dict(factor=col, factor_label=label, group=grp, level=lvl.strip(), n=int(n),
                                 sample_pct=float(sp), weighted_pct=float(wp), ci_low=float(lo), ci_high=float(hi),
                                 unweighted_pct=float(up), low_n=low_n == "True"))
pd.DataFrame(rows).to_csv(DATA / "factor_rates.csv", index=False)

rank = []
txt = [t for t in out_texts(69) if "spread_pp" in t][0]
for line in txt.splitlines():
    p = re.split(r"\s{2,}", line.strip())
    if len(p) == 11 and p[0].isdigit():
        rank.append(dict(factor=p[1], group=p[2], spread_pp=float(p[3]), highest_level=p[4], highest_pct=float(p[5]),
                         lowest_level=p[6], lowest_pct=float(p[7]), cramers_v=float(p[8]), chi2_p=float(p[9]), missing_pct=float(p[10])))
pd.DataFrame(rank).to_csv(DATA / "factor_ranking.csv", index=False)

orr = []
txt = [t for t in out_texts(71) if "odds_ratio" in t][0]
OR_ROW = re.compile(r"^\s*\d+\s+(\w+): (.+?)\s+\(vs .*?\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(-?[\d.]+)\s+(True|False)\s*$")
for line in txt.splitlines():
    m = OR_ROW.match(line)
    if m:
        f, lvl, o, lo, hi, z, sig = m.groups()
        orr.append(dict(factor=f, level=lvl.strip(), odds_ratio=float(o), or_low=float(lo), or_high=float(hi), z=float(z), significant_5pct=sig == "True"))
pd.DataFrame(orr).to_csv(DATA / "adjusted_odds_ratios.csv", index=False)

imp = []
txt = [t for t in out_texts(202) if "shap_importance" in t][0]
for line in txt.splitlines():
    p = line.split()
    if len(p) == 8 and p[0].isdigit():
        imp.append(dict(predictor=p[1], permutation_importance=float(p[2]), shap_importance=float(p[3]),
                        permutation_rank=int(float(p[4])), shap_rank=int(float(p[5])), average_rank=float(p[6]), final_rank=int(p[7])))
pd.DataFrame(imp).to_csv(DATA / "importance_comparison.csv", index=False)

# Model metrics transcribed from printed outputs.
# Logistic / tree models: 5-fold GROUP CV on the training split (9,337 births, 1,344 PSUs).
# MLP / embedding MLP: HELD-OUT TEST split (2,391 births, 336 PSUs).
cv = pd.DataFrame([
    ("Logistic Regression", "A", 22, .8509, .8508, .8802, .9490, .9132, .9616),
    ("Logistic Regression", "B", 33, .8556, .8517, .8861, .9419, .9130, .9629),
    ("Decision Tree", "A", 22, .8308, None, None, None, None, None),
    ("Decision Tree", "B", 33, .8345, None, None, None, None, None),
    ("Random Forest", "A", 22, .8557, None, None, None, None, None),
    ("Random Forest", "B", 33, .8619, None, None, None, None, None),
    ("XGBoost", "A", 22, .8522, None, None, None, None, None),
    ("XGBoost", "B", 33, .8598, None, None, None, None, None),
], columns=["model", "feature_set", "n_features", "cv_roc_auc", "cv_accuracy", "cv_precision", "cv_recall", "cv_f1", "cv_pr_auc"])
cv["evaluation"] = "5-fold group CV on training split (unweighted)"
cv.to_csv(DATA / "model_cv_results.csv", index=False)

test = pd.DataFrame([
    ("MLP", "A", .8728, .9612, .7436, .9520, .7124, .8150, .8606, .9776, .7858, .9620, .7888, .8668),
    ("MLP", "B", .8800, .9627, .7499, .9609, .7135, .8189, .8725, .9788, .8089, .9663, .8121, .8825),
    ("Embedding MLP", "A", .8748, .9612, .7562, .9581, .7240, .8248, .8658, .9779, .8009, .9674, .8016, .8768),
    ("Embedding MLP", "B", .8812, .9614, .7553, .9632, .7187, .8232, .8770, .9796, .8069, .9685, .8078, .8809),
], columns=["model", "feature_set", "roc_auc", "pr_auc", "accuracy", "precision", "recall", "f1",
            "w_roc_auc", "w_pr_auc", "w_accuracy", "w_precision", "w_recall", "w_f1"])
test["evaluation"] = "held-out test split (2,391 births)"
test.to_csv(DATA / "model_test_results.csv", index=False)

pd.DataFrame([("MLP", "A", 428, 68, 545, 1350), ("MLP", "B", 441, 55, 543, 1352),
              ("Embedding MLP", "A", 436, 60, 523, 1372), ("Embedding MLP", "B", 444, 52, 533, 1362)],
             columns=["model", "feature_set", "tn", "fp", "fn", "tp"]).to_csv(DATA / "confusion_matrices.csv", index=False)

pd.DataFrame([
    ("births_analysed", 11728), ("skilled_births", 9635), ("unskilled_births", 2093),
    ("weighted_sba_pct", 89.02), ("weighted_sba_ci_low", 88.20), ("weighted_sba_ci_high", 89.79), ("unweighted_sba_pct", 82.15),
    ("immunisation_children", 3679), ("immunisation_weighted_pct", 68.56), ("immunisation_unweighted_pct", 63.55),
    ("stunting_children", 10721), ("stunting_weighted_pct", 18.87), ("stunting_unweighted_pct", 19.18),
    ("women", 10412), ("survey_clusters", 1680), ("train_births", 9337), ("test_births", 2391),
], columns=["metric", "value"]).to_csv(DATA / "national_summary.csv", index=False)

FIGS = {19: "county_sba_chart", 66: "household_cramers_v", 67: "household_spearman", 119: "choropleth_maps", 140: "logistic_cv_roc_pr", 147: "decision_tree_importance", 151: "random_forest_importance",
        155: "xgboost_importance", 167: "mlp_curves", 195: "shap_model_b", 211: "cluster_selection", 215: "cluster_profile_heatmap"}
for cell, name in FIGS.items():
    k = 0
    for o in cells[cell].get("outputs", []):
        if "data" in o and "image/png" in o["data"]:
            k += 1
            (FIG / f"{name}_{k}.png").write_bytes(base64.b64decode(o["data"]["image/png"]))
print("done")
