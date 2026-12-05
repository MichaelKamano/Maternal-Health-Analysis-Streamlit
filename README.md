# Mapping Maternal and Child Health Inequalities in Kenya – Streamlit Dashboard

An interactive dashboard that communicates the completed research project: skilled birth attendance (SBA) across Kenya's 47 counties
from the **KDHS 2022**, linked to **2019 Census** county living conditions, with predictive models, SHAP interpretation, county clusters,
child outcomes and policy-oriented recommendations.

> **Associations, not causes.** All findings describe patterns and predictive relationships. The dashboard is a planning aid, not a clinical tool.

## Problem statement and objectives
Maternal and child health has improved in Kenya, but unevenly. Survey outcomes (KDHS) and living conditions (Census) are usually read separately.
The project (1) maps weighted SBA with uncertainty by county, (2) identifies individual/household factors linked to skilled delivery,
(3) tests whether county census indicators add predictive value (Model A vs Model B), (4) groups counties into profiles, and
(5) compares models (logistic regression, decision tree, random forest, XGBoost, MLP, embedding network), uses SHAP, and translates findings into recommendations.

## Data sources
- KDHS 2022 (births, children, cluster GPS) – individual microdata used **only inside the private notebook**.
- Kenya Population and Housing Census 2019 (county indicators).
- County boundaries (optional file; see `data/README.md`).

## Pages
1. Executive Overview – KPIs, national vs county SBA, auto-generated key findings
2. County Health Explorer – map, county selector, comparison with national estimate, ranking table with filters
3. Maternal Health Analysis – weighted vs unweighted SBA by education, wealth, residence, age, birth order/interval, marital status, household conditions; factor ranking; adjusted odds ratios
4. Socioeconomic Factors – census indicator scatter plots, Spearman correlations, heatmap, distributions
5. Model Performance – CV vs held-out results (clearly labelled), Model A vs B, confusion matrices, curves
6. Model Interpretability – SHAP and permutation importance (MLP Model B), tree importances for A and B
7. County Clustering – cluster names derived from data, PCA, profile heatmap, membership, elbow/silhouette
8. Child Health – national immunisation and stunting; county/cluster views when the optional export is supplied
9. Insights and Policy – observed findings vs proposed interventions, priority counties

## Project structure
```
app.py                     home page, data validation report
pages/1_…9_*.py            the nine pages
utils/                     config, data_loader (+validation), data_processing, visualizations, ui, helpers
data/                      aggregated inputs (+ README.md with schemas)
assets/notebook_figures/   figures taken from the notebook's saved outputs
scripts/extract_from_notebook.py        builds aggregated CSVs/figures from the notebook's saved outputs
scripts/export_private_aggregates.py    OPTIONAL; run inside the notebook environment to add child, strata, boundary files
```

## Run locally
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
If you change the notebook, refresh the derived files with:
```bash
python scripts/extract_from_notebook.py path/to/Master_Final_Notebook.ipynb
```

## Dataset preparation
See `data/README.md` for exact file names and columns. To enable the child-outcome county/cluster views, the filter-by-county/wealth/education options and the true choropleth,
run `scripts/export_private_aggregates.py` as a last cell in the notebook and copy the three output files into `data/`.

## What is and is not available (honest status)
| Item | Status |
|---|---|
| County SBA with CI, census indicators, clusters, profiles | Available (supplied CSVs) |
| Factor-level weighted SBA, ranking, adjusted odds ratios | Available (parsed from notebook outputs) |
| CV results LR/DT/RF/XGBoost; test results MLP/embedding MLP | Available (ROC-AUC for all; accuracy/precision/recall/F1/PR-AUC only where printed) |
| Weighted metrics | Neural networks only |
| ROC / PR curves | Notebook figures only (LR out-of-fold; MLP test); no curve data exported |
| SHAP | MLP Model B only, 100 explained observations; top-15 combined ranking |
| County child outcomes, cluster child comparison | **Missing** – needs optional export |
| County boundary file | **Missing** – bubble map used instead (clearly labelled) |
| Trained model files | **Not available**; dashboard does not retrain models |

## Deployment (Streamlit Community Cloud)
1. Push this folder to a **public or private GitHub repo** – only `data/` aggregates and `assets/`; the `.gitignore` blocks raw survey files and the notebook.
2. At share.streamlit.io choose the repo, branch and `app.py` as the main file.
3. Python dependencies come from `requirements.txt`. Keep the repo small (Community Cloud has repository and memory limits; this app is a few MB).
4. The map uses online basemap tiles (carto-positron) – the host needs internet access.

## Privacy and ethics
- No individual-level DHS records, GPS points or case IDs are in this repository. Follow the DHS Program data-use terms; do not attempt re-identification.
- **Do not commit the notebook with outputs**: it prints individual-level rows (case IDs, cluster IDs, GPS coordinates). It is git-ignored for that reason.
- Small-cell suppression (n < 10) is applied in the optional export; counties with low sample size are flagged.
- Limitations: survey county estimates can be imprecise; census (2019) and survey (2022) differ in time; no miscarriage/stillbirth data; ecological (county-level) correlations cannot describe individuals.

## Known issues to resolve in the notebook
Markdown commentary in the notebook is out of date relative to executed outputs (e.g. logistic AUC 0.843/0.851 and 29/40 features vs executed 0.8509/0.8556 and 22/33; random forest 0.8568/0.8603 vs 0.8557/0.8619).
The dashboard uses executed outputs. Silhouette is highest at k=3 (0.361), not k=4 (0.335).
