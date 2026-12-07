"""Derived quantities: cluster naming, PCA, cluster-number selection, correlations."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from utils.config import INDICATORS


def name_clusters(master: pd.DataFrame, profiles: pd.DataFrame) -> dict:
    """Give each cluster a descriptive name derived from its ACTUAL characteristics.
    Rules (applied to the data, so labels change if the clusters change):
      1. lowest mean skilled-birth rate        -> 'Underserved counties'
      2. highest standardised clean-fuel level -> 'Urban high-access counties'
      3. of the rest, higher skilled-birth rate -> 'Higher-access counties'
      4. the remaining one                      -> 'Moderate-access counties'
    """
    sba = master.groupby("cluster")["weighted_pct"].mean()
    ids = list(sba.index)
    names = {}
    under = sba.idxmin(); names[under] = "Underserved counties"
    rest = [c for c in ids if c != under]
    prof = profiles.set_index("cluster")
    urban = prof.loc[rest, "fuel_clean_pct"].idxmax() if "fuel_clean_pct" in prof else sba[rest].idxmax()
    names[urban] = "Urban high-access counties"
    rest = [c for c in rest if c != urban]
    if rest:
        hi = sba[rest].idxmax(); names[hi] = "Higher-access counties"
        for c in rest:
            if c != hi:
                names[c] = "Moderate-access counties"
    return {int(k): v for k, v in names.items()}


def cluster_features(master: pd.DataFrame) -> list:
    """Features used by the notebook: census indicators + county skilled-birth rate (population/household counts dropped)."""
    return [c for c in INDICATORS if c in master.columns] + ["weighted_pct"]


def standardised_matrix(master: pd.DataFrame) -> np.ndarray:
    X = SimpleImputer(strategy="median").fit_transform(master[cluster_features(master)])
    return StandardScaler().fit_transform(X)


def pca_projection(master: pd.DataFrame):
    pca = PCA(n_components=2)
    pcs = pca.fit_transform(standardised_matrix(master))
    return pcs, pca.explained_variance_ratio_


def cluster_selection(master: pd.DataFrame, ks=range(2, 9)) -> pd.DataFrame:
    """Elbow and silhouette scores (K-means, n_init=20, random_state=42, as in the notebook)."""
    X = standardised_matrix(master)
    rows = []
    for k in ks:
        km = KMeans(n_clusters=k, n_init=20, random_state=42).fit(X)
        rows.append({"k": k, "inertia": km.inertia_, "silhouette": silhouette_score(X, km.labels_)})
    return pd.DataFrame(rows)


def spearman_table(master: pd.DataFrame, target="weighted_pct") -> pd.DataFrame:
    """Spearman rho and p-value of each census indicator vs county skilled-birth rate (n = 47 counties)."""
    from scipy.stats import spearmanr
    rows = []
    for c, label in INDICATORS.items():
        sub = master[[c, target]].dropna()
        rho, p = spearmanr(sub[c], sub[target])
        rows.append({"indicator": c, "label": label, "spearman_rho": rho, "p_value": p, "n_counties": len(sub)})
    return pd.DataFrame(rows).sort_values("spearman_rho", ascending=False)
