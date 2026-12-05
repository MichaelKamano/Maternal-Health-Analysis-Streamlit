"""Central configuration: paths, colours, labels and approximate county centroids."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
FIG_DIR = ROOT / "assets" / "notebook_figures"

NAVY, TEAL, EMERALD = "#0B2545", "#13A89E", "#0E8F6B"
SLATE, LIGHT, BORDER, AMBER, RED = "#4A5A6A", "#F4F6F9", "#DDE3EA", "#E8A33D", "#C0392B"
CLUSTER_COLOURS = ["#13A89E", "#0B2545", "#E8A33D", "#7A5195", "#C0392B", "#2E86C1"]
SBA_SCALE = [[0, "#C0392B"], [0.35, "#E8A33D"], [0.65, "#9FD8CF"], [1, "#0B2545"]]

REQUIRED_FILES = {
    "county_summary.csv": ["county", "n", "weighted_pct", "ci_low", "ci_high", "unweighted_pct", "low_n"],
    "census_county_features.csv": ["County", "edu_female_secondary_plus_pct", "edu_female_no_education_pct", "light_electricity_pct"],
    "county_clusters.csv": ["County", "cluster", "cluster_hc", "weighted_pct"],
    "cluster_profiles.csv": ["cluster", "weighted_pct"],
}
OPTIONAL_FILES = {
    "national_summary.csv": "National KPIs (births, weighted SBA, child outcomes)",
    "factor_rates.csv": "Weighted SBA by individual/household factor (national)",
    "factor_ranking.csv": "Factor ranking by spread",
    "adjusted_odds_ratios.csv": "Adjusted odds ratios (survey logistic model)",
    "model_cv_results.csv": "Group-CV results (LR, DT, RF, XGBoost)",
    "model_test_results.csv": "Held-out test results (MLP, embedding MLP)",
    "confusion_matrices.csv": "Test-set confusion matrices",
    "importance_comparison.csv": "SHAP vs permutation importance (MLP Model B)",
    "child_county_rates.csv": "County-level immunisation / stunting (export needed)",
    "factor_rates_by_stratum.csv": "Factor rates by county/residence/wealth/education (export needed)",
    "kenya_counties.geojson": "County boundaries for the choropleth (export needed)",
}

# Census indicators: column -> readable label, and which direction is "better"
INDICATORS = {
    "edu_female_secondary_plus_pct": "Women with secondary+ education (%)",
    "edu_female_no_education_pct": "Women with no education (%)",
    "ict_internet_female_pct": "Women using internet (%)",
    "ict_computer_female_pct": "Women using a computer (%)",
    "fuel_clean_pct": "Households using clean cooking fuel (%)",
    "fuel_firewood_pct": "Households cooking with firewood (%)",
    "water_improved_pct": "Households with improved water (%)",
    "water_piped_pct": "Households with piped water (%)",
    "water_surface_pct": "Households using surface water (%)",
    "light_electricity_pct": "Households with electricity lighting (%)",
    "light_paraffin_pct": "Households using paraffin lighting (%)",
}

# Approximate county centroids (lat, lon) -- used ONLY for the fallback bubble map when no boundary file is supplied.
CENTROIDS = {
    "baringo": (0.47, 35.97), "bomet": (-0.78, 35.34), "bungoma": (0.57, 34.56), "busia": (0.46, 34.11),
    "elgeyomarakwet": (0.88, 35.52), "embu": (-0.53, 37.46), "garissa": (-0.45, 39.65), "homabay": (-0.53, 34.46),
    "isiolo": (0.95, 38.98), "kajiado": (-2.10, 36.78), "kakamega": (0.28, 34.75), "kericho": (-0.37, 35.28),
    "kiambu": (-1.03, 36.83), "kilifi": (-3.51, 39.91), "kirinyaga": (-0.50, 37.28), "kisii": (-0.68, 34.77),
    "kisumu": (-0.09, 34.77), "kitui": (-1.37, 38.01), "kwale": (-4.17, 39.45), "laikipia": (0.36, 36.78),
    "lamu": (-2.27, 40.90), "machakos": (-1.52, 37.26), "makueni": (-2.26, 37.89), "mandera": (3.94, 41.86),
    "marsabit": (2.33, 37.99), "meru": (0.05, 37.65), "migori": (-1.06, 34.47), "mombasa": (-4.04, 39.67),
    "muranga": (-0.72, 37.15), "nairobi": (-1.29, 36.82), "nakuru": (-0.30, 36.07), "nandi": (0.18, 35.13),
    "narok": (-1.08, 35.87), "nyamira": (-0.57, 34.95), "nyandarua": (-0.40, 36.52), "nyeri": (-0.42, 36.95),
    "samburu": (1.22, 36.95), "siaya": (0.06, 34.29), "taitataveta": (-3.40, 38.36), "tanariver": (-1.65, 39.65),
    "tharakanithi": (-0.30, 37.97), "transnzoia": (1.02, 34.95), "turkana": (3.12, 35.60), "uasingishu": (0.55, 35.30),
    "vihiga": (0.07, 34.72), "wajir": (1.75, 40.06), "westpokot": (1.62, 35.12),
}
