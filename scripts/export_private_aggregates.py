"""
RUN INSIDE THE NOTEBOOK ENVIRONMENT (where the private KDHS data is loaded) -- NOT on the deployed app.
Paste as a final cell of Master_Final_Notebook.ipynb, after:
  * the EDA helper cells that define  d, raw, weighted_share, prep_factor, MIN_N   (EDA Part 2), and
  * the child-outcome section that defines  births  (dhs_clean) and  counties_gdf  (county boundaries).

It writes ONLY aggregated tables (no individual records), with small cells (n < 10) suppressed:
    data/child_county_rates.csv        county x outcome estimates with 95% CI
    data/factor_rates_by_stratum.csv   factor rates within residence / wealth / mother's education / county
    data/kenya_counties.geojson        simplified county boundaries (public information)
Copy the three files into the dashboard's data/ folder.
"""
import numpy as np
import pandas as pd
from pathlib import Path

OUT_DIR = Path("dashboard_data"); OUT_DIR.mkdir(exist_ok=True)
SUPPRESS_BELOW = 10


def share(df, y, w="weight", cl="cluster", st="strata", mask=None):
    """Weighted share with Taylor-linearised 95% CI (same estimator as `weighted_share` in the notebook)."""
    dd = pd.DataFrame({"y": df[y].values, "w": df[w].values, "cl": df[cl].values, "st": df[st].values})
    return weighted_share(dd, mask)


# ---- 1. child outcomes by county ------------------------------------------------------
# Immunisation: children 12-23 months with a valid outcome. Stunting: children 0-35 months with a valid outcome.
rows = []
for outcome, col in [("immunisation", "out_fully_immunised_basic"), ("stunting", "out_stunted")]:
    sub = births[births[col].notna()].reset_index(drop=True)
    for county, g in sub.groupby("county"):
        r = share(sub, col, mask=(sub["county"] == county).values)
        if r["n"] >= SUPPRESS_BELOW:
            rows.append(dict(county=county, outcome=outcome, **{k: r[k] for k in ["n", "weighted_pct", "ci_low", "ci_high", "unweighted_pct"]}))
pd.DataFrame(rows).to_csv(OUT_DIR / "child_county_rates.csv", index=False)

# ---- 2. skilled birth attendance by factor, within strata -----------------------------
strat_cols = {"residence": "residence", "wealth_group": "wealth_group", "mother_education": "mother_education", "county": "county"}
factors = [c for c in ["mother_education", "partner_education", "mother_age_at_birth", "birth_order", "birth_interval", "marital_status",
                       "wealth_group", "residence", "water_source", "toilet_type", "cooking_fuel", "has_electricity", "has_mobile_phone"] if c in raw.columns]
rows = []
for fcol in factors:
    flab, _ = prep_factor(fcol)
    for sname, scol in strat_cols.items():
        slab = raw[scol].astype(str).str.strip()
        for sv in slab.unique():
            for lv in flab.unique():
                mask = ((slab == sv) & (flab == lv)).values
                if mask.sum() < SUPPRESS_BELOW:
                    continue
                r = weighted_share(d, mask)
                rows.append(dict(stratifier=sname, stratum=sv, factor=fcol, level=lv, n=r["n"], weighted_pct=r["weighted_pct"],
                                 ci_low=r["ci_low"], ci_high=r["ci_high"], unweighted_pct=r["unweighted_pct"]))
pd.DataFrame(rows).to_csv(OUT_DIR / "factor_rates_by_stratum.csv", index=False)

# ---- 3. boundaries ---------------------------------------------------------------------
g = counties_gdf[["geometry"] + [c for c in counties_gdf.columns if c.lower() in ("shapename", "county", "name", "name_1", "adm1_en")][:1]].copy()
g["geometry"] = g.geometry.simplify(0.01)
g.to_file(OUT_DIR / "kenya_counties.geojson", driver="GeoJSON")
print("Wrote:", sorted(p.name for p in OUT_DIR.iterdir()))
