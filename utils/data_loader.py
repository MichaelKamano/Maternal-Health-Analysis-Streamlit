"""Loading, name standardisation and validation of the dashboard's aggregated inputs."""
import re
import pandas as pd

try:
    import streamlit as st
    cache = st.cache_data(show_spinner=False)
except Exception:  # lets the module be imported/tested outside Streamlit
    def cache(f):
        return f

from utils.config import DATA_DIR, REQUIRED_FILES, OPTIONAL_FILES, CENTROIDS


def county_key(name) -> str:
    """Canonical county key shared by KDHS, census and boundary files
    (same rule as the notebook: lower-case, drop 'county'/'city', keep letters only)."""
    s = str(name).lower().replace(" county", "").replace("city", "")
    return re.sub(r"[^a-z]", "", s)


def pretty_county(name) -> str:
    s = str(name).replace("/", "-")
    return " ".join("-".join(p.capitalize() for p in w.split("-")) for w in s.split(" "))


@cache
def read_csv_safe(filename: str):
    """Return a DataFrame, or None if the file is missing/unreadable."""
    path = DATA_DIR / filename
    if not path.exists():
        return None
    try:
        return pd.read_csv(path)
    except Exception:
        return None


def have(filename: str) -> bool:
    return (DATA_DIR / filename).exists()


@cache
def load_master() -> pd.DataFrame:
    """One row per county: weighted SBA (+CI), census indicators, cluster labels, centroids."""
    summ = read_csv_safe("county_summary.csv")
    cens = read_csv_safe("census_county_features.csv")
    clus = read_csv_safe("county_clusters.csv")
    if summ is None or cens is None or clus is None:
        return pd.DataFrame()
    summ = summ.copy(); cens = cens.copy(); clus = clus.copy()
    summ["key"] = summ["county"].map(county_key)
    cens["key"] = cens["County"].map(county_key)
    clus["key"] = clus["County"].map(county_key)
    m = summ.merge(cens.drop(columns="County"), on="key", how="left")
    m = m.merge(clus[["key", "cluster", "cluster_hc"]], on="key", how="left")
    m["county"] = m["county"].map(pretty_county)
    m["lat"] = m["key"].map(lambda k: CENTROIDS.get(k, (None, None))[0])
    m["lon"] = m["key"].map(lambda k: CENTROIDS.get(k, (None, None))[1])
    m["ci_width"] = m["ci_high"] - m["ci_low"]
    m["rank_high_to_low"] = m["weighted_pct"].rank(ascending=False, method="min").astype(int)
    return m


def national(metric: str, default=None):
    """Value from national_summary.csv, or `default` if unavailable."""
    df = read_csv_safe("national_summary.csv")
    if df is None:
        return default
    row = df.loc[df["metric"] == metric, "value"]
    return float(row.iloc[0]) if len(row) else default


def validate() -> pd.DataFrame:
    """Data-quality report shown on the home page. Each row: check, status (OK/WARN/FAIL), detail."""
    out = []
    add = lambda c, s, d: out.append({"check": c, "status": s, "detail": d})
    for f, cols in REQUIRED_FILES.items():
        df = read_csv_safe(f)
        if df is None:
            add(f"Required file: {f}", "FAIL", "missing in data/ - see data/README.md")
            continue
        miss = [c for c in cols if c not in df.columns]
        add(f"Columns in {f}", "FAIL" if miss else "OK", f"missing: {miss}" if miss else f"{len(df)} rows")
    for f, desc in OPTIONAL_FILES.items():
        add(f"Optional file: {f}", "OK" if have(f) else "WARN", desc if have(f) else f"not found - {desc}")
    m = load_master()
    if m.empty:
        return pd.DataFrame(out)
    add("47 counties in KDHS summary", "OK" if m["key"].nunique() == 47 else "FAIL", f"{m['key'].nunique()} unique counties")
    add("Duplicate county records", "OK" if not m["key"].duplicated().any() else "FAIL", f"{int(m['key'].duplicated().sum())} duplicates")
    nm = m["edu_female_secondary_plus_pct"].isna().sum()
    add("KDHS-census county name match", "OK" if nm == 0 else "FAIL", f"{nm} counties without census match")
    nc = m["cluster"].isna().sum()
    add("Cluster assignment complete", "OK" if nc == 0 else "FAIL", f"{nc} counties without cluster")
    pct_cols = ["weighted_pct", "ci_low", "ci_high", "unweighted_pct"] + [c for c in m.columns if c.endswith("_pct") and c in m]
    bad = int(((m[pct_cols] < 0) | (m[pct_cols] > 100)).sum().sum())
    add("Percentages within 0-100", "OK" if bad == 0 else "FAIL", f"{bad} out-of-range values")
    add("Missing county values", "OK" if m.isna().sum().sum() == 0 else "WARN", f"{int(m.isna().sum().sum())} missing cells (lat/lon or optional fields)")
    add("Centroids for fallback map", "OK" if m["lat"].notna().all() else "WARN", f"{int(m['lat'].isna().sum())} counties without centroid")
    lown = int(m["low_n"].astype(str).str.lower().eq("true").sum())
    add("Counties flagged low sample size", "WARN" if lown else "OK", f"{lown} counties (interpret with caution)")
    return pd.DataFrame(out)
