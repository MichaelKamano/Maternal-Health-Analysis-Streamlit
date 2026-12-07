"""Plotly figure builders (all charts share one navy/teal visual language)."""
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils.config import NAVY, TEAL, SLATE, BORDER, AMBER, RED, CLUSTER_COLOURS, SBA_SCALE, DATA_DIR
from utils.data_loader import county_key

LAYOUT = dict(template="plotly_white", font=dict(family="Inter, Segoe UI, Arial", size=13, color="#22313F"),
              margin=dict(l=10, r=10, t=50, b=10), title_font=dict(size=16, color=NAVY),
              legend=dict(orientation="h", y=-0.2))


def style(fig, title=None, height=420):
    fig.update_layout(**LAYOUT, height=height)
    if title:
        fig.update_layout(title=title)
    return fig


def cluster_colour_map(names: dict) -> dict:
    return {names[c]: CLUSTER_COLOURS[i % len(CLUSTER_COLOURS)] for i, c in enumerate(sorted(names))}


def county_bar(df, title, national=None, highlight=None, n=None, ascending=False, height=None):
    """Horizontal bars of weighted SBA with 95% CI error bars."""
    d = df.sort_values("weighted_pct", ascending=ascending)
    if n:
        d = d.head(n)
    d = d.iloc[::-1]
    colours = [AMBER if c == highlight else TEAL for c in d["county"]]
    fig = go.Figure(go.Bar(
        x=d["weighted_pct"], y=d["county"], orientation="h", marker_color=colours,
        error_x=dict(type="data", symmetric=False, array=d["ci_high"] - d["weighted_pct"], arrayminus=d["weighted_pct"] - d["ci_low"],
                     color=SLATE, thickness=1),
        hovertemplate="<b>%{y}</b><br>Weighted SBA: %{x:.1f}%<extra></extra>"))
    if national is not None:
        fig.add_vline(x=national, line_dash="dash", line_color=NAVY, annotation_text=f"National {national:.1f}%", annotation_position="top")
    fig.update_xaxes(title="Weighted skilled birth attendance (%) with 95% CI", range=[0, 102])
    return style(fig, title, height or max(380, 22 * len(d) + 120))


def county_map(m, selected=None, geojson_path=None, value="weighted_pct", label="Skilled birth attendance (%)",
               categorical=None, cmap=None, rng=(50, 100), height=560, scale=None):
    """Interactive county map. Filled choropleth if a boundary file exists, otherwise bubbles at approximate
    county centroids. `categorical` = column to colour by category (e.g. cluster name). Returns (figure, mode)."""
    m = m.assign(_size=1)
    hover = {c: True for c in ["weighted_pct", "cluster_name"] if c in m.columns}
    hover.update({"weighted_pct": ":.1f", "key": False, "_size": False, "lat": False, "lon": False})
    if value in m.columns and value not in hover:
        hover[value] = ":.1f"
    gj = None
    if geojson_path and geojson_path.exists():
        try:
            gj = json.load(open(geojson_path, encoding="utf-8"))
        except Exception:
            gj = None
    centre = dict(style="white-bg", zoom=4.8, center={"lat": 0.3, "lon": 37.9})
    if gj:
        props = list(gj["features"][0]["properties"].keys())
        name_prop = next((p for p in ["adm1_name", "shapeName", "COUNTY", "County", "county", "NAME_1", "ADM1_EN", "name", "NAME"] if p in props), props[0])
        for f in gj["features"]:
            f["properties"]["_key"] = county_key(f["properties"][name_prop])
        kw = dict(geojson=gj, locations="key", featureidkey="properties._key", hover_name="county", hover_data=hover,
                  custom_data=["county"], mapbox_style=centre["style"], zoom=centre["zoom"], center=centre["center"], opacity=0.88)
        if categorical:
            fig = px.choropleth_mapbox(m, color=categorical, color_discrete_map=cmap, **kw)
        else:
            fig = px.choropleth_mapbox(m, color=value, color_continuous_scale=scale or SBA_SCALE, range_color=rng, labels={value: label}, **kw)
        if selected is not None:
            sel = m[m["county"] == selected]
            fig.add_trace(go.Choroplethmapbox(geojson=gj, locations=sel["key"], featureidkey="properties._key", z=[1] * len(sel),
                                              colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False,
                                              marker=dict(line=dict(width=3.5, color=AMBER)), hoverinfo="skip"))
        mode = "choropleth"
    else:
        kw = dict(lat="lat", lon="lon", size="_size", size_max=17, hover_name="county", hover_data=hover, custom_data=["county"],
                  mapbox_style=centre["style"], zoom=centre["zoom"], center=centre["center"])
        if categorical:
            fig = px.scatter_mapbox(m, color=categorical, color_discrete_map=cmap, **kw)
        else:
            fig = px.scatter_mapbox(m, color=value, color_continuous_scale=scale or SBA_SCALE, range_color=rng, labels={value: label}, **kw)
        if selected is not None:
            sel = m[m["county"] == selected]
            fig.add_trace(go.Scattermapbox(lat=sel["lat"], lon=sel["lon"], mode="markers", marker=dict(size=34, color=AMBER, opacity=0.5),
                                           hoverinfo="skip", showlegend=False))
        mode = "bubble"
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=height, clickmode="event+select",
                      coloraxis_colorbar=dict(title=label, thickness=12, len=0.7), legend=dict(orientation="h", y=0.02, bgcolor="rgba(255,255,255,.8)"))
    return fig, mode


def boundary_status(path):
    """None if the boundary file loads, otherwise a plain-language reason it is not being used."""
    if not path.exists():
        return f"The app cannot find 'kenya_counties.geojson' in its data folder (looked in: {path})."
    try:
        gj = json.load(open(path, encoding="utf-8"))
        n = len(gj["features"])
        return None if n >= 40 else f"The boundary file has only {n} shapes (expected 47)."
    except Exception as e:
        return f"The boundary file exists but could not be read ({type(e).__name__}: {e})."


def clicked_county(event):
    """Extract the county name from a Streamlit plotly selection event (None if nothing selected)."""
    try:
        pts = event["selection"]["points"] if isinstance(event, dict) else event.selection.points
        if pts:
            cd = pts[0].get("customdata")
            if cd:
                return cd[0] if isinstance(cd, (list, tuple)) else cd
            return pts[0].get("hovertext") or pts[0].get("text")
    except Exception:
        pass
    return None


def heatmap(z, x, y, title, zmid=None, colorscale="RdBu_r", fmt=".2f", height=520, zmin=None, zmax=None):
    fig = go.Figure(go.Heatmap(z=z, x=x, y=y, colorscale=colorscale, zmid=zmid, zmin=zmin, zmax=zmax,
                               text=np.round(z, 2), texttemplate="%{text}", textfont=dict(size=10),
                               hovertemplate="%{y}<br>%{x}<br>%{z:.2f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    return style(fig, title, height)


def forest(df, label_col, est, lo, hi, title, ref=1.0):
    d = df.iloc[::-1]
    fig = go.Figure(go.Scatter(x=d[est], y=d[label_col], mode="markers",
                               marker=dict(color=[TEAL if (l > ref or h < ref) else "#9AA7B4" for l, h in zip(d[lo], d[hi])], size=9),
                               error_x=dict(type="data", symmetric=False, array=d[hi] - d[est], arrayminus=d[est] - d[lo], color=SLATE, thickness=1.2)))
    fig.add_vline(x=ref, line_dash="dash", line_color=NAVY)
    fig.update_xaxes(type="log", title="Adjusted odds ratio (log scale)")
    return style(fig, title, max(380, 24 * len(d) + 110))
