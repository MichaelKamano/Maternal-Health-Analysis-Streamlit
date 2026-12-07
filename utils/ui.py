"""Streamlit presentation helpers: theme, KPI cards, version-safe wrappers, downloads."""
import streamlit as st
from utils.config import NAVY, TEAL, LIGHT, BORDER, SLATE

CSS = f"""
<style>
html, body, [class*="css"] {{ font-family: 'Inter', 'Segoe UI', Helvetica, Arial, sans-serif; }}
.block-container {{ padding-top: 1.4rem; max-width: 1400px; }}
[data-testid="stSidebar"] {{ background: {NAVY}; }}
[data-testid="stSidebar"] * {{ color: #E8EEF5; }}
[data-testid="stSidebar"] [data-baseweb="select"] * {{ color: {NAVY}; }}
[data-testid="stSidebar"] input {{ color: {NAVY}; }}
h1, h2, h3 {{ color: {NAVY}; letter-spacing: -0.01em; }}
.page-hero {{ background: linear-gradient(120deg, {NAVY} 0%, #14476B 60%, {TEAL} 130%); color: white;
  padding: 1.3rem 1.6rem; border-radius: 12px; margin-bottom: 1.1rem; }}
.page-hero h1 {{ color: white; margin: 0; font-size: 1.7rem; }}
.page-hero p {{ margin: .25rem 0 0; color: #D6E4EF; font-size: .95rem; }}
.kpi {{ background: white; border: 1px solid {BORDER}; border-left: 4px solid {TEAL}; border-radius: 10px;
  padding: .8rem 1rem; box-shadow: 0 1px 3px rgba(11,37,69,.06); height: 100%; }}
.kpi .label {{ font-size: .75rem; text-transform: uppercase; letter-spacing: .06em; color: {SLATE}; }}
.kpi .value {{ font-size: 1.75rem; font-weight: 700; color: {NAVY}; line-height: 1.2; }}
.kpi .sub {{ font-size: .78rem; color: {SLATE}; }}
.kpi.warn {{ border-left-color: #E8A33D; }}
.note {{ background: {LIGHT}; border: 1px solid {BORDER}; border-radius: 10px; padding: .75rem 1rem; font-size: .9rem; color: #2B3A4A; margin: .4rem 0 .8rem; }}
.note.caution {{ border-left: 4px solid #E8A33D; }}
.note.info {{ border-left: 4px solid {TEAL}; }}
.chip {{ display:inline-block; padding:.1rem .55rem; border-radius:999px; font-size:.75rem; font-weight:600; color:white; }}
</style>
"""


def setup(title: str, subtitle: str, icon: str = "🩺"):
    """Call first on every page: page config, theme and hero banner."""
    try:
        st.set_page_config(page_title=f"{title} | Kenya MCH Inequalities", page_icon=icon, layout="wide")
    except Exception:
        pass  # set_page_config may only be called once per run
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="page-hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)
    with st.sidebar:
        st.markdown("### Kenya MCH Inequalities")
        st.caption("KDHS 2022 × Census 2019 · aggregated results only")


def kpi(col, label, value, sub="", warn=False):
    col.markdown(f'<div class="kpi {"warn" if warn else ""}"><div class="label">{label}</div>'
                 f'<div class="value">{value}</div><div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def note(text, kind="info"):
    st.markdown(f'<div class="note {kind}">{text}</div>', unsafe_allow_html=True)


def unavailable(what: str, how: str):
    """Informative placeholder when an artifact is missing (never fabricate values)."""
    note(f"<b>{what} is not available.</b> {how}", "caution")


def show(fig, key=None):
    """Plotly chart that works on old and new Streamlit versions."""
    cfg = {"displaylogo": False, "toImageButtonOptions": {"format": "png", "scale": 2}}
    try:
        st.plotly_chart(fig, width="stretch", config=cfg, key=key)
    except TypeError:
        st.plotly_chart(fig, use_container_width=True, config=cfg, key=key)


def table(df, **kw):
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kw)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True, **kw)


def image(path, caption=None):
    if not path.exists():
        unavailable(f"Figure {path.name}", "Re-run scripts/extract_from_notebook.py to regenerate it.")
        return
    try:
        st.image(str(path), caption=caption, width="stretch")
    except TypeError:
        st.image(str(path), caption=caption, use_container_width=True)


def download_df(df, filename, label="Download CSV"):
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=filename, mime="text/csv")


def download_fig(fig, filename, label="Download chart (interactive HTML)"):
    st.download_button(label, fig.to_html(include_plotlyjs="cdn").encode("utf-8"), file_name=filename, mime="text/html")


def pct(x, d=1):
    return "n/a" if x is None else f"{x:.{d}f}%"


def section(title, sub=""):
    st.markdown(f"### {title}")
    if sub:
        st.caption(sub)


def map_chart(fig, key, on_pick=None):
    """Plotly map; clicking a county calls on_pick() before the rerun (needs Streamlit >= 1.35). Falls back to a plain chart."""
    cfg = {"displaylogo": False, "scrollZoom": True}
    try:
        return st.plotly_chart(fig, on_select=on_pick or "rerun", selection_mode="points", key=key, config=cfg, width="stretch")
    except TypeError:
        try:
            return st.plotly_chart(fig, on_select=on_pick or "rerun", selection_mode="points", key=key, config=cfg, use_container_width=True)
        except TypeError:
            st.plotly_chart(fig, key=key, config=cfg, use_container_width=True)
            return None
