"""Shared page-level helpers."""
import pandas as pd
from utils.data_loader import load_master, read_csv_safe, national
from utils.data_processing import name_clusters


def get_data():
    """Returns (master with cluster names, cluster-name dict, cluster profiles). Stops the page if core data is missing."""
    import streamlit as st
    m = load_master()
    prof = read_csv_safe("cluster_profiles.csv")
    if m.empty or prof is None:
        st.error("Core data files are missing - see the Data status table on the Home page and data/README.md.")
        st.stop()
    names = name_clusters(m, prof)
    m = m.copy()
    m["cluster"] = m["cluster"].astype(int)
    m["cluster_name"] = m["cluster"].map(names)
    return m, names, prof


def national_sba():
    """National survey-weighted SBA (%). Falls back to the birth-weighted mean of county rates only if the summary file is absent."""
    v = national("weighted_sba_pct")
    return v, True


def interval_overlap_note(row, national_value):
    """Plain-language statement on whether a county CI includes the national value."""
    if row["ci_high"] < national_value:
        return "significantly below the national estimate (CI entirely below)"
    if row["ci_low"] > national_value:
        return "significantly above the national estimate (CI entirely above)"
    return "not clearly different from the national estimate (CI overlaps it)"
