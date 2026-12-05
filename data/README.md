# Data folder – inputs and schemas

The deployed dashboard reads **aggregated outputs only**. Never place raw DHS records (dhs_clean, *.dta, *.parquet with individual rows) here.

## Required (supplied)
| File | Columns | Notes |
|---|---|---|
| `county_summary.csv` | `county, n, weighted_pct, ci_low, ci_high, unweighted_pct, low_n` | 47 rows; weighted skilled-birth rate with 95% CI (notebook EDA Part 1) |
| `census_county_features.csv` | `County` + 11 `*_pct` indicators, `population_3plus`, `households` | 2019 census, 47 rows |
| `county_clusters.csv` | `County, cluster, cluster_hc, weighted_pct` | K-means / Ward labels |
| `cluster_profiles.csv` | `cluster` + standardised (z-score) indicator means + `weighted_pct` | exported by the clustering section |

## Generated from the notebook's saved outputs (`python scripts/extract_from_notebook.py <notebook>`)
`national_summary.csv`, `factor_rates.csv`, `factor_ranking.csv`, `adjusted_odds_ratios.csv`, `model_cv_results.csv`, `model_test_results.csv`,
`confusion_matrices.csv`, `importance_comparison.csv`, plus figures in `assets/notebook_figures/`.
Model metrics are transcribed from printed notebook results (cell outputs), not recomputed.

## Optional exports that need the private data (`scripts/export_private_aggregates.py`, run in the notebook environment)
| File | Columns | Enables |
|---|---|---|
| `child_county_rates.csv` | `county, outcome (immunisation\|stunting), n, weighted_pct, ci_low, ci_high, unweighted_pct` | Child Health page (county + cluster charts, Kruskal–Wallis) |
| `factor_rates_by_stratum.csv` | `stratifier (residence\|wealth_group\|mother_education\|county), stratum, factor, level, n, weighted_pct, ci_low, ci_high, unweighted_pct` | County/education/wealth/residence filters on Maternal Health |
| `kenya_counties.geojson` | polygons with a county-name property (`shapeName`, `COUNTY`, `NAME_1`, `ADM1_EN`, `name`…) | True choropleth on County Explorer (otherwise: bubble map) |

Not exported by the notebook and therefore **unavailable**: trained model files, ROC curve point data, SHAP values for Model A, weighted metrics for LR/tree models, held-out test results for LR/tree models.
