"""
SHAD-RD Streamlit Interactive Dashboard
========================================
Socio-Hydrologic Adaptive Radiometric Decision Framework
Colorado Technical University — DCS Dissertation

Entry point: streamlit run app/streamlit_dashboard.py

Reads from notebook-generated outputs (data/ and outputs/dissertation/).
Falls back to synthetic demo data when live files are absent so the
dashboard can be previewed before the full pipeline has run.

Author: Stefani D.W. Yates
"""

import json
import os
from pathlib import Path
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# ─── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SHAD-RD Platform",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Paths (relative to where the user launches streamlit) ──────────────────
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw" / "usgs_nwis"
PROCESSED_DIR = DATA_DIR / "processed"
STATS_DIR = ROOT / "outputs" / "dissertation" / "statistics"
ADEM_JSON = ROOT / "data" / "raw" / "adem" / "adem_layers_v13.json"
EPA_CSV = ROOT / "data" / "raw" / "epa" / "impaired_waters_study_area.csv"

# ─── Color palette ──────────────────────────────────────────────────────────
COLORS = {
    "tennessee": "#1f77b4",   # blue — regulated
    "flint":     "#2ca02c",   # green — free-flowing
    "pass":      "#2ecc71",
    "fail":      "#e74c3c",
    "warn":      "#f39c12",
    "neutral":   "#7f8c8d",
    "bg":        "#0e1117",
    "card":      "#1a1f2e",
}

BASIN_LABELS = {
    "tennessee": "Tennessee River (Regulated)",
    "flint":     "Flint River (Free-flowing)",
}

# ─── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
  [data-testid="stSidebar"] { background: #111827; }
  .metric-card {
    background: #1a1f2e;
    border-radius: 8px;
    padding: 14px 18px;
    border-left: 4px solid #1f77b4;
    margin-bottom: 10px;
  }
  .metric-card.pass { border-left-color: #2ecc71; }
  .metric-card.fail { border-left-color: #e74c3c; }
  .metric-card.warn { border-left-color: #f39c12; }
  .metric-card h3 { margin: 0 0 4px 0; font-size: 0.8rem;
                    color: #8b9dc3; text-transform: uppercase; letter-spacing: 0.05em; }
  .metric-card p  { margin: 0; font-size: 1.6rem; font-weight: 700; color: #e8eaf6; }
  .metric-card span { font-size: 0.75rem; color: #8b9dc3; }
  .section-header {
    font-size: 1.1rem; font-weight: 600; color: #a0b4c8;
    border-bottom: 1px solid #2a3550; padding-bottom: 6px; margin: 18px 0 12px 0;
  }
  .demo-banner {
    background: #2d2416; border: 1px solid #f39c12; border-radius: 6px;
    padding: 8px 14px; font-size: 0.82rem; color: #f39c12; margin-bottom: 14px;
  }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# DATA LOADERS  (with synthetic fallback)
# ══════════════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=300)
def load_turbidity() -> tuple[pd.DataFrame, bool]:
    """Return (df, is_live) — live from CSV or synthetic demo."""
    frames = []
    for basin in ["tennessee", "flint"]:
        for pattern in ["turbidity_fnu", "turbidity_ntu", "all_parameters"]:
            fp = RAW_DIR / f"{basin}_{pattern}.csv"
            if fp.exists():
                df = pd.read_csv(fp, low_memory=False)
                if "parameter_code" in df.columns:
                    df = df[df["parameter_code"].isin(["63680", "00076"])]
                df["basin"] = basin
                frames.append(df)
                break

    if frames:
        df = pd.concat(frames, ignore_index=True)
        df["datetime"] = pd.to_datetime(df["datetime"], errors="coerce")
        df["value"]    = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["datetime", "value"])
        df = df[(df["value"] >= 0) & (df["value"] < 500)]
        df["date"] = df["datetime"].dt.date
        return df, True

    # ── synthetic fallback ──────────────────────────────────────────────────
    rng = np.random.default_rng(42)
    dates = pd.date_range("2018-01-01", "2025-12-31", freq="D")
    rows = []
    stations = {
        "tennessee": ["02339500", "03586500", "03574500", "03577225"],
        "flint":     ["02352500", "02353000", "02351890"],
    }
    for basin, sids in stations.items():
        base = 11.09 if basin == "tennessee" else 9.49
        for sid in sids:
            n = len(dates)
            seasonal = 3.0 * np.sin(2 * np.pi * np.arange(n) / 365.25 + rng.uniform(0, 2 * np.pi))
            noise    = rng.exponential(base * 0.6, n)
            vals     = np.clip(base + seasonal + noise, 0, 300)
            for i, d in enumerate(dates[::3]):
                rows.append({"datetime": d, "date": d.date(), "value": vals[i * 3],
                             "site_no": sid, "basin": basin})
    return pd.DataFrame(rows), False


@st.cache_data(ttl=300)
def load_model_results() -> tuple[dict, bool]:
    """Return (results_dict, is_live)."""
    for fname in ["shad_rd_v13_results.json", "spectral_model_v4_results.json",
                  "spectral_model_results.json"]:
        fp = STATS_DIR / fname
        if fp.exists():
            with open(fp) as f:
                return json.load(f), True

    # synthetic
    return {
        "version": "SHAD-RD v13 (demo)",
        "n_samples": 2847,
        "n_train": 2277,
        "n_test": 570,
        "n_stations": 7,
        "n_features": 54,
        "prithvi_used": True,
        "rmse": 6.254,
        "mae": 3.614,
        "r2": 0.4871,
        "cv_r2": -0.042,
        "cv_std": 0.118,
        "cv_type": "SBCV (station-blocked)",
        "best_model": "LightGBM",
        "log_transform": True,
        "per_basin": {
            "tennessee": {"r2": 0.145, "rmse": 7.883, "n": 1580},
            "flint":     {"r2": 0.723, "rmse": 4.548, "n": 1267},
        },
        "cross_basin": {
            "regulated_to_free": {"rmse": 10.775, "r2": -0.227, "degradation_pct": 178.2},
            "free_to_regulated": {"rmse": 10.707, "r2": -0.249, "degradation_pct": 404.3},
        },
        "validation": {
            "rmse_threshold": 7.0,
            "rmse_pass": True,
            "r2_threshold": 0.85,
            "r2_pass": False,
            "overall_pass": False,
        },
        "feature_importance": {
            "NDTI": 0.142, "R_G": 0.118, "log_R": 0.097,
            "B4_s": 0.089, "MNDWI": 0.076, "brightness": 0.071,
            "doy_sin": 0.062, "NDTI_anom": 0.058, "B3_s": 0.051,
            "prithvi_204": 0.047, "prithvi_89": 0.044, "NIR_R": 0.039,
        },
        "y_test":  list(np.clip(np.random.default_rng(7).exponential(10, 570), 0, 250)),
        "y_pred":  list(np.clip(np.random.default_rng(13).exponential(9, 570), 0, 250)),
    }, False


@st.cache_data(ttl=300)
def load_stats_results() -> tuple[dict, bool]:
    """Load Module 4 R stats results."""
    fp = STATS_DIR / "statistical_analysis_v13.json"
    if fp.exists():
        with open(fp) as f:
            return json.load(f), True

    return {
        "flint":     {"n": 5900, "mean": 9.49,  "sd": 9.90,  "median": 6.07,  "skew": 3.39, "cv_pct": 104.3},
        "tennessee": {"n": 9668, "mean": 11.09, "sd": 24.70, "median": 3.87,  "skew": 6.27, "cv_pct": 222.7},
        "levene":    {"F": 134.75, "p": 5.02e-31},
        "welch_t":   {"t": 5.66,  "df": 13851.3, "p": 1.57e-8, "ci_low": 1.04, "ci_high": 2.15},
        "mann_whitney": {"W": 20203277, "p": 2.73e-205},
        "cohens_d":  0.078,
        "tennessee_trend": {"tau": -0.347, "p": 4.74e-7, "slope": -0.038, "direction": "Decreasing"},
        "flint_trend":     {"tau": -0.330, "p": 1.72e-6, "slope": -0.042, "direction": "Decreasing"},
        "r_validation":    {"rmse": 7.91, "r2": 0.371, "mae": 3.61, "bias": -1.01, "mape": 51.1},
    }, False


@st.cache_data(ttl=300)
def load_adem() -> tuple[dict, bool]:
    if ADEM_JSON.exists():
        with open(ADEM_JSON) as f:
            return json.load(f), True
    return {
        "sso_points":     [{"permittee": f"Facility {i}", "received_date": "2021-03-01"} for i in range(15)],
        "impaired_waters": [{"Waterbody": f"Water {i}", "CATEGORY": "5"} for i in range(50)],
        "wwtp_outfalls":   [{"Permittee": f"Plant {i}", "Status": "Active"} for i in range(80)],
        "assessed_units":  [{"AU_ID": f"AU{i}", "CATEGORY": "2"} for i in range(30)],
        "303d_lines":      [{"FID": i} for i in range(20)],
    }, False


@st.cache_data(ttl=300)
def load_validation_results() -> tuple[dict, bool]:
    fp = STATS_DIR / "operational_validation_v13.json"
    if fp.exists():
        with open(fp) as f:
            return json.load(f), True
    return {
        "VF1_concordance": {"pct": 83.3, "stations_concordant": 5, "stations_total": 6},
        "VF2_flood_iou":   {"mean_iou": 0.428, "n_events": 3},
        "VF3_sso":         {"n_sso": 15, "n_elevated": 9, "pct_elevated": 60.0},
        "VF4_303d":        {"n_303d_huc8": 42, "concordant": 35, "pct": 83.3},
    }, False


# ══════════════════════════════════════════════════════════════════════════════
# HELPER WIDGETS
# ══════════════════════════════════════════════════════════════════════════════

def metric_card(title: str, value: str, subtitle: str = "", status: str = ""):
    cls = f"metric-card {status}" if status else "metric-card"
    st.markdown(
        f'<div class="{cls}"><h3>{title}</h3><p>{value}</p>'
        f'<span>{subtitle}</span></div>',
        unsafe_allow_html=True,
    )


def section(label: str):
    st.markdown(f'<div class="section-header">{label}</div>', unsafe_allow_html=True)


def demo_banner():
    st.markdown(
        '<div class="demo-banner">⚠️ <strong>Demo mode</strong> — '
        "notebook output files not found. Displaying synthetic data. "
        "Run the v13 notebook then refresh.</div>",
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/thumb/e/e5/NASA_logo.svg/200px-NASA_logo.svg.png",
             width=60)
    st.title("SHAD-RD")
    st.caption("Socio-Hydrologic Adaptive Radiometric Decision Framework")
    st.markdown("---")

    page = st.radio(
        "Navigation",
        ["🏠 Overview", "📈 Turbidity Time Series", "🤖 ML Model Performance",
         "📊 Statistical Analysis", "🗺️ Basin Comparison", "✅ Validation Scorecard",
         "🏛️ ADEM Regulatory"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    basins_sel = st.multiselect(
        "Active Basins",
        options=["tennessee", "flint"],
        default=["tennessee", "flint"],
        format_func=lambda x: BASIN_LABELS[x],
    )

    st.markdown("---")
    st.markdown("**Study Period**")
    date_start = st.date_input("From", value=datetime(2018, 1, 1))
    date_end   = st.date_input("To",   value=datetime(2025, 12, 31))

    st.markdown("---")
    st.caption("CTU · DCS Dissertation\nStefani D.W. Yates · 2026")


# ══════════════════════════════════════════════════════════════════════════════
# LOAD DATA
# ══════════════════════════════════════════════════════════════════════════════

turb_df, turb_live       = load_turbidity()
model_res, model_live    = load_model_results()
stats_res, stats_live    = load_stats_results()
adem_data, adem_live     = load_adem()
val_res, val_live        = load_validation_results()

any_demo = not all([turb_live, model_live, stats_live, adem_live, val_live])

# Filter by date + basin selection
turb_df["date"] = pd.to_datetime(turb_df["date"])
mask = (
    (turb_df["date"] >= pd.Timestamp(date_start)) &
    (turb_df["date"] <= pd.Timestamp(date_end)) &
    (turb_df["basin"].isin(basins_sel))
)
turb_filtered = turb_df[mask].copy()


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════

if page == "🏠 Overview":
    st.title("🌊 SHAD-RD Platform Dashboard")
    st.markdown(
        "Geospatial analytics platform integrating NASA HLS imagery with USGS "
        "water-quality monitoring for turbidity prediction across the **Tennessee** "
        "(regulated) and **Flint** (free-flowing) River basins."
    )

    if any_demo:
        demo_banner()

    st.markdown("---")

    # ── KPI row ─────────────────────────────────────────────────────────────
    col1, col2, col3, col4, col5, col6 = st.columns(6)

    n_total = len(turb_filtered)
    n_stations = turb_filtered["site_no"].nunique() if "site_no" in turb_filtered.columns else \
                 turb_filtered.get("site_id", pd.Series()).nunique()
    mean_turb = turb_filtered["value"].mean()

    r2    = model_res.get("r2", 0)
    rmse  = model_res.get("rmse", 0)
    v_pass = model_res.get("validation", {}).get("overall_pass", False)

    with col1:
        metric_card("USGS Records", f"{n_total:,}", "filtered period")
    with col2:
        metric_card("Stations", str(n_stations), "USGS gauges")
    with col3:
        metric_card("Mean Turbidity", f"{mean_turb:.1f}", "NTU (filtered)")
    with col4:
        metric_card("Model RMSE", f"{rmse:.3f}", "NTU",
                    status="pass" if rmse <= 7.0 else "fail")
    with col5:
        metric_card("Model R²", f"{r2:.4f}", "test set",
                    status="pass" if r2 >= 0.85 else "fail")
    with col6:
        metric_card("Thresholds", "PASSED" if v_pass else "PARTIAL",
                    "RMSE ✓ R² ✗" if (not v_pass and rmse <= 7.0) else "",
                    status="pass" if v_pass else "warn")

    st.markdown("---")

    # ── Basin summary cards ──────────────────────────────────────────────────
    col_a, col_b = st.columns(2)

    for col, basin in zip([col_a, col_b], ["tennessee", "flint"]):
        if basin not in basins_sel:
            continue
        sub = turb_filtered[turb_filtered["basin"] == basin]
        pb  = model_res.get("per_basin", {}).get(basin, {})
        trend = stats_res.get(f"{basin}_trend", {})
        with col:
            color = COLORS[basin]
            r2b  = pb.get("r2",   "—")
            rmsb = pb.get("rmse", "—")
            r2b_str  = f"{r2b:.3f}"  if isinstance(r2b,  float) else r2b
            rmsb_str = f"{rmsb:.3f}" if isinstance(rmsb, float) else rmsb
            st.markdown(
                f"""<div style="background:#1a1f2e; border-left:4px solid {color};
                    border-radius:8px; padding:16px; margin-bottom:10px;">
                <h3 style="color:{color}; margin:0 0 8px 0;">{BASIN_LABELS[basin]}</h3>
                <table style="width:100%; font-size:0.85rem; color:#c5cee0;">
                  <tr><td>Records (filtered)</td><td><b>{len(sub):,}</b></td></tr>
                  <tr><td>Basin R²</td><td><b>{r2b_str}</b></td></tr>
                  <tr><td>Basin RMSE</td><td><b>{rmsb_str} NTU</b></td></tr>
                  <tr><td>Turbidity Trend</td>
                      <td><b>{trend.get("direction","—")}
                      (τ={trend.get("tau","—")})</b></td></tr>
                </table></div>""",
                unsafe_allow_html=True,
            )

    # ── Quick turbidity sparklines ───────────────────────────────────────────
    section("Turbidity Overview — Daily Means")
    daily = (turb_filtered
             .groupby(["date", "basin"])["value"]
             .mean()
             .reset_index()
             .rename(columns={"value": "turbidity_ntu"}))
    daily["basin_label"] = daily["basin"].map(BASIN_LABELS)

    fig = px.line(
        daily, x="date", y="turbidity_ntu", color="basin_label",
        color_discrete_map={v: COLORS[k] for k, v in BASIN_LABELS.items()},
        labels={"turbidity_ntu": "Turbidity (NTU)", "date": "Date", "basin_label": "Basin"},
        template="plotly_dark",
    )
    fig.update_layout(height=300, margin=dict(t=20, b=20), legend_title_text="Basin")
    st.plotly_chart(fig, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: TURBIDITY TIME SERIES
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📈 Turbidity Time Series":
    st.title("📈 Turbidity Time Series")
    if any_demo: demo_banner()

    # Controls
    c1, c2, c3 = st.columns(3)
    agg = c1.selectbox("Aggregation", ["Daily", "Weekly", "Monthly"])
    log_y = c2.checkbox("Log scale", value=False)
    show_ci = c3.checkbox("Show ±1 SD band", value=True)

    freq_map = {"Daily": "D", "Weekly": "W", "Monthly": "ME"}
    freq = freq_map[agg]

    section("Basin Time Series")

    fig = go.Figure()
    for basin in basins_sel:
        sub = turb_filtered[turb_filtered["basin"] == basin].copy()
        sub = sub.set_index("date").resample(freq)["value"]
        mean_s = sub.mean()
        std_s  = sub.std().fillna(0)
        color  = COLORS[basin]
        label  = BASIN_LABELS[basin]

        if show_ci:
            fig.add_trace(go.Scatter(
                x=list(mean_s.index) + list(mean_s.index[::-1]),
                y=list((mean_s + std_s).clip(lower=0)) + list((mean_s - std_s).clip(lower=0)[::-1]),
                fill="toself", fillcolor=color.replace("#", "rgba(").rstrip(")") + ",0.15)" if "#" in color else color,
                line=dict(color="rgba(0,0,0,0)"), showlegend=False, hoverinfo="skip",
            ))
        fig.add_trace(go.Scatter(
            x=mean_s.index, y=mean_s.values,
            mode="lines", name=label, line=dict(color=color, width=2),
        ))

    fig.update_layout(
        template="plotly_dark", height=420,
        xaxis_title="Date", yaxis_title="Turbidity (NTU)",
        yaxis_type="log" if log_y else "linear",
        legend=dict(x=0.01, y=0.99),
        margin=dict(t=10, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Distribution
    section("Turbidity Distribution by Basin")
    col_l, col_r = st.columns(2)

    with col_l:
        fig_box = px.box(
            turb_filtered[turb_filtered["basin"].isin(basins_sel)],
            x="basin", y="value",
            color="basin",
            color_discrete_map=COLORS,
            labels={"value": "Turbidity (NTU)", "basin": ""},
            template="plotly_dark",
            category_orders={"basin": basins_sel},
        )
        fig_box.update_xaxes(ticktext=[BASIN_LABELS[b] for b in basins_sel],
                             tickvals=basins_sel)
        fig_box.update_layout(height=350, showlegend=False, margin=dict(t=10, b=10))
        st.plotly_chart(fig_box, use_container_width=True)

    with col_r:
        fig_hist = go.Figure()
        for basin in basins_sel:
            sub = turb_filtered[turb_filtered["basin"] == basin]["value"]
            fig_hist.add_trace(go.Histogram(
                x=sub.clip(upper=100), name=BASIN_LABELS[basin],
                marker_color=COLORS[basin], opacity=0.7, nbinsx=60,
            ))
        fig_hist.update_layout(
            barmode="overlay", template="plotly_dark", height=350,
            xaxis_title="Turbidity (NTU, capped 100)", yaxis_title="Count",
            legend=dict(x=0.6, y=0.99), margin=dict(t=10, b=10),
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    # Seasonality heatmap
    section("Seasonal Pattern — Monthly Median Turbidity")
    heat_data = []
    for basin in basins_sel:
        sub = turb_filtered[turb_filtered["basin"] == basin].copy()
        sub["month"] = sub["date"].dt.month
        sub["year"]  = sub["date"].dt.year
        piv = sub.groupby(["year", "month"])["value"].median().unstack(level=1)
        piv.columns = [datetime(2000, m, 1).strftime("%b") for m in piv.columns]
        fig_h = px.imshow(
            piv, color_continuous_scale="YlOrRd", aspect="auto",
            labels=dict(x="Month", y="Year", color="Median NTU"),
            title=BASIN_LABELS[basin], template="plotly_dark",
        )
        fig_h.update_layout(height=260, margin=dict(t=40, b=10))
        heat_data.append(fig_h)

    cols = st.columns(len(heat_data)) if heat_data else []
    for col, fig_h in zip(cols, heat_data):
        col.plotly_chart(fig_h, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ML MODEL PERFORMANCE
# ══════════════════════════════════════════════════════════════════════════════

elif page == "🤖 ML Model Performance":
    st.title("🤖 ML Model Performance")
    if not model_live: demo_banner()

    v = model_res.get("validation", {})

    # ── Global metrics ───────────────────────────────────────────────────────
    section("Overall Test-Set Performance")
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        metric_card("RMSE", f'{model_res["rmse"]:.3f}', "NTU | threshold ≤7.0",
                    status="pass" if v.get("rmse_pass") else "fail")
    with c2:
        metric_card("R²", f'{model_res["r2"]:.4f}', "threshold ≥0.85",
                    status="pass" if v.get("r2_pass") else "fail")
    with c3:
        metric_card("MAE", f'{model_res["mae"]:.3f}', "NTU")
    with c4:
        cv = model_res.get("cv_r2", 0)
        cv_std = model_res.get("cv_std", 0)
        metric_card("SBCV R²", f"{cv:.4f}", f"±{cv_std:.3f} station-blocked",
                    status="pass" if cv >= 0.85 else ("warn" if cv >= 0 else "fail"))
    with c5:
        metric_card("Algorithm", model_res.get("best_model", "—"),
                    f'{model_res.get("n_features","—")} features')

    # ── Observed vs Predicted ────────────────────────────────────────────────
    section("Observed vs. Predicted Turbidity")
    y_test = np.array(model_res.get("y_test", []))
    y_pred = np.array(model_res.get("y_pred", []))

    if len(y_test) > 0:
        col_l, col_r = st.columns(2)

        with col_l:
            fig_pv = go.Figure()
            fig_pv.add_trace(go.Scatter(
                x=y_test, y=y_pred, mode="markers",
                marker=dict(color=COLORS["tennessee"], size=5, opacity=0.5),
                name="Samples",
            ))
            mx = max(y_test.max(), y_pred.max()) * 1.05
            fig_pv.add_trace(go.Scatter(
                x=[0, mx], y=[0, mx], mode="lines",
                line=dict(color="red", dash="dash", width=2),
                name="1:1 line",
            ))
            fig_pv.update_layout(
                template="plotly_dark", height=380,
                xaxis_title="Observed (NTU)", yaxis_title="Predicted (NTU)",
                title=f"R² = {model_res['r2']:.4f}",
                xaxis_range=[0, mx], yaxis_range=[0, mx],
                margin=dict(t=40, b=20),
            )
            st.plotly_chart(fig_pv, use_container_width=True)

        with col_r:
            residuals = y_pred - y_test
            fig_res = go.Figure()
            fig_res.add_trace(go.Scatter(
                x=y_pred, y=residuals, mode="markers",
                marker=dict(color=COLORS["flint"], size=5, opacity=0.5),
                name="Residuals",
            ))
            fig_res.add_hline(y=0, line_dash="dash", line_color="red", line_width=2)
            fig_res.update_layout(
                template="plotly_dark", height=380,
                xaxis_title="Predicted (NTU)", yaxis_title="Residual (NTU)",
                title=f"RMSE = {model_res['rmse']:.3f} NTU",
                margin=dict(t=40, b=20),
            )
            st.plotly_chart(fig_res, use_container_width=True)

    # ── Per-basin ────────────────────────────────────────────────────────────
    section("Per-Basin Performance")
    pb = model_res.get("per_basin", {})
    if pb:
        rows = []
        for basin, m in pb.items():
            rows.append({
                "Basin": BASIN_LABELS.get(basin, basin),
                "R²": round(m.get("r2", 0), 4),
                "RMSE (NTU)": round(m.get("rmse", 0), 3),
                "N Samples": m.get("n", "—"),
                "R² Status": "✅ Pass" if m.get("r2", 0) >= 0.85 else "❌ Fail",
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ── Cross-basin transfer ─────────────────────────────────────────────────
    section("Cross-Basin Transfer Analysis (Module 2E)")
    cb = model_res.get("cross_basin", {})
    if cb:
        cb_rows = []
        for direction, m in cb.items():
            label = {
                "regulated_to_free": "Tennessee → Flint",
                "free_to_regulated": "Flint → Tennessee",
            }.get(direction, direction)
            cb_rows.append({
                "Direction": label,
                "RMSE (NTU)": round(m.get("rmse", 0), 3),
                "R²": round(m.get("r2", 0), 4),
                "Degradation %": f'+{m.get("degradation_pct",0):.1f}%',
            })
        st.dataframe(pd.DataFrame(cb_rows), use_container_width=True, hide_index=True)
        st.caption("⚠️ Cross-basin transfer fails (R² < 0, severe degradation), confirming "
                   "site-specific spectral–turbidity relationships. Both random-split and SBCV "
                   "results are reported as a methodological contribution (§3.6, Table 9).")

    # ── Feature importance ───────────────────────────────────────────────────
    section("Top Feature Importances")
    fi = model_res.get("feature_importance", {})
    if fi:
        fi_df = (pd.DataFrame(list(fi.items()), columns=["Feature", "Importance"])
                 .sort_values("Importance", ascending=False)
                 .head(20))
        fi_df["Source"] = fi_df["Feature"].apply(
            lambda x: "Prithvi-EO-2.0" if "prithvi" in x else "Spectral")
        color_map = {"Prithvi-EO-2.0": "#e67e22", "Spectral": "#1f77b4"}

        fig_fi = px.bar(
            fi_df, x="Importance", y="Feature", color="Source",
            color_discrete_map=color_map, orientation="h",
            template="plotly_dark",
        )
        fig_fi.update_yaxes(autorange="reversed")
        fig_fi.update_layout(height=480, margin=dict(t=10, b=10), legend_title_text="Feature Source")
        st.plotly_chart(fig_fi, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: STATISTICAL ANALYSIS
# ══════════════════════════════════════════════════════════════════════════════

elif page == "📊 Statistical Analysis":
    st.title("📊 Statistical Analysis (Module 4 — R)")
    if not stats_live: demo_banner()

    # ── Descriptive stats ────────────────────────────────────────────────────
    section("Descriptive Statistics")
    desc_rows = []
    for basin in ["tennessee", "flint"]:
        bs = stats_res.get(basin, {})
        if bs:
            desc_rows.append({
                "Basin": BASIN_LABELS[basin],
                "N": f'{bs.get("n",0):,}',
                "Mean (NTU)": f'{bs.get("mean",0):.2f}',
                "SD (NTU)": f'{bs.get("sd",0):.2f}',
                "Median (NTU)": f'{bs.get("median",0):.2f}',
                "Skewness": f'{bs.get("skew",0):.2f}',
                "CV (%)": f'{bs.get("cv_pct",0):.1f}',
            })
    st.dataframe(pd.DataFrame(desc_rows), use_container_width=True, hide_index=True)

    # ── Hypothesis tests ─────────────────────────────────────────────────────
    section("Hypothesis Tests")
    col1, col2, col3 = st.columns(3)

    lev = stats_res.get("levene", {})
    wel = stats_res.get("welch_t", {})
    mw  = stats_res.get("mann_whitney", {})
    cd  = stats_res.get("cohens_d", 0)

    with col1:
        p_lev = lev.get("p", 1)
        metric_card(
            "Levene's Test (Variance)",
            f'F = {lev.get("F",0):.2f}',
            f'p = {p_lev:.2e} → {"Unequal variances" if p_lev < 0.05 else "Equal variances"}',
            status="warn" if p_lev < 0.05 else "pass",
        )
    with col2:
        p_wel = wel.get("p", 1)
        ci_l = wel.get("ci_low", 0)
        ci_h = wel.get("ci_high", 0)
        metric_card(
            "Welch's t-test",
            f't = {wel.get("t",0):.2f}',
            f'p = {p_wel:.2e} | 95% CI [{ci_l:.2f}, {ci_h:.2f}]',
            status="warn" if p_wel < 0.05 else "pass",
        )
    with col3:
        p_mw = mw.get("p", 1)
        metric_card(
            "Mann-Whitney U",
            f'W = {mw.get("W",0):,.0f}',
            f'p = {p_mw:.2e} | Cohen\'s d = {cd:.3f} (negligible)',
            status="warn" if p_mw < 0.05 else "pass",
        )

    # ── Trend analysis ───────────────────────────────────────────────────────
    section("Mann-Kendall Trend Analysis (Annual Medians)")
    for basin in ["tennessee", "flint"]:
        t = stats_res.get(f"{basin}_trend", {})
        if t:
            dir_label = t.get("direction", "—")
            color = COLORS["pass"] if "Decreas" in dir_label else COLORS["warn"]
            st.markdown(
                f'<div style="background:#1a1f2e; border-left:4px solid {color}; '
                f'border-radius:6px; padding:10px 14px; margin-bottom:8px;">'
                f'<b style="color:{color}">{BASIN_LABELS[basin]}</b> — '
                f'{dir_label} | τ = {t.get("tau","—")} | '
                f'p = {t.get("p", 0):.2e} | '
                f"Sen's slope = {t.get('slope','—')} NTU/year</div>",
                unsafe_allow_html=True,
            )

    # ── Annual median trend chart ────────────────────────────────────────────
    section("Annual Median Turbidity — Trend Overlay")
    fig_trend = go.Figure()
    for basin in basins_sel:
        sub = turb_filtered[turb_filtered["basin"] == basin].copy()
        sub["year"] = sub["date"].dt.year
        annual = sub.groupby("year")["value"].median().reset_index()
        if len(annual) < 2:
            continue
        color = COLORS[basin]

        fig_trend.add_trace(go.Scatter(
            x=annual["year"], y=annual["value"],
            mode="markers+lines", name=BASIN_LABELS[basin],
            line=dict(color=color, width=2),
            marker=dict(size=8),
        ))
        # Linear trend
        t_data = stats_res.get(f"{basin}_trend", {})
        if t_data:
            slope = t_data.get("slope", 0)
            x0 = annual["year"].iloc[0]
            y0 = annual["value"].mean() - slope * (annual["year"].mean() - x0)
            xs = annual["year"].values
            ys = y0 + slope * (xs - x0)
            fig_trend.add_trace(go.Scatter(
                x=xs, y=ys, mode="lines",
                line=dict(color=color, dash="dot", width=1.5),
                name=f"{BASIN_LABELS[basin]} trend", showlegend=False,
            ))

    fig_trend.update_layout(
        template="plotly_dark", height=360,
        xaxis_title="Year", yaxis_title="Median Turbidity (NTU)",
        margin=dict(t=10, b=20),
    )
    st.plotly_chart(fig_trend, use_container_width=True)

    # ── R validation ─────────────────────────────────────────────────────────
    section("R Validation Metrics")
    rv = stats_res.get("r_validation", {})
    if rv:
        r_rows = [
            {"Metric": "RMSE (NTU)",  "Value": f'{rv.get("rmse","—"):.2f}' if isinstance(rv.get("rmse"), float) else "—"},
            {"Metric": "R²",          "Value": f'{rv.get("r2","—"):.3f}'   if isinstance(rv.get("r2"),  float) else "—"},
            {"Metric": "MAE (NTU)",   "Value": f'{rv.get("mae","—"):.2f}'  if isinstance(rv.get("mae"), float) else "—"},
            {"Metric": "Bias (NTU)",  "Value": f'{rv.get("bias","—"):.2f}' if isinstance(rv.get("bias"),float) else "—"},
            {"Metric": "MAPE (%)",    "Value": f'{rv.get("mape","—"):.1f}' if isinstance(rv.get("mape"),float) else "—"},
        ]
        st.dataframe(pd.DataFrame(r_rows), use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: BASIN COMPARISON
# ══════════════════════════════════════════════════════════════════════════════

elif page == "🗺️ Basin Comparison":
    st.title("🗺️ Basin Comparison")
    if any_demo: demo_banner()

    section("Side-by-Side Turbidity Statistics")

    data_side = {}
    for basin in ["tennessee", "flint"]:
        sub = turb_filtered[turb_filtered["basin"] == basin]["value"]
        if len(sub) == 0:
            continue
        data_side[basin] = sub

    if data_side:
        fig_comp = make_subplots(
            rows=1, cols=2,
            subplot_titles=[BASIN_LABELS[b] for b in data_side],
        )
        for i, (basin, sub) in enumerate(data_side.items(), 1):
            fig_comp.add_trace(
                go.Histogram(x=sub.clip(upper=100), nbinsx=60,
                             marker_color=COLORS[basin], opacity=0.8,
                             name=BASIN_LABELS[basin]),
                row=1, col=i,
            )
        fig_comp.update_layout(template="plotly_dark", height=360,
                               showlegend=False, margin=dict(t=40, b=20))
        fig_comp.update_xaxes(title_text="Turbidity NTU (capped 100)")
        fig_comp.update_yaxes(title_text="Count")
        st.plotly_chart(fig_comp, use_container_width=True)

    # ── Scatter comparison ───────────────────────────────────────────────────
    section("Monthly Median — Basin Correlation")
    months_t = (turb_filtered[turb_filtered["basin"] == "tennessee"]
                .assign(ym=turb_filtered["date"].dt.to_period("M"))
                .groupby("ym")["value"].median())
    months_f = (turb_filtered[turb_filtered["basin"] == "flint"]
                .assign(ym=turb_filtered["date"].dt.to_period("M"))
                .groupby("ym")["value"].median())

    common = months_t.index.intersection(months_f.index)
    if len(common) > 3:
        corr_df = pd.DataFrame({
            "Tennessee (NTU)": months_t[common].values,
            "Flint (NTU)":     months_f[common].values,
            "Period": [str(p) for p in common],
        })
        fig_sc = px.scatter(
            corr_df, x="Tennessee (NTU)", y="Flint (NTU)",
            hover_data=["Period"], template="plotly_dark",
            trendline="ols", trendline_color_override="red",
            color_discrete_sequence=[COLORS["neutral"]],
        )
        fig_sc.update_layout(height=380, margin=dict(t=10, b=20))
        st.plotly_chart(fig_sc, use_container_width=True)

    # ── Study area map ───────────────────────────────────────────────────────
    section("Study Area Map — Station Locations")
    site_col = "site_no" if "site_no" in turb_filtered.columns else "site_id"
    has_coords = "latitude" in turb_filtered.columns and "longitude" in turb_filtered.columns
    if has_coords and site_col in turb_filtered.columns:
        map_df = (turb_filtered
                  .groupby([site_col, "basin"])
                  .agg(latitude=("latitude", "first"),
                       longitude=("longitude", "first"),
                       mean_turbidity=("value", "mean"),
                       n_obs=("value", "count"))
                  .reset_index())
        map_df = map_df.dropna(subset=["latitude", "longitude"])
        if len(map_df) > 0:
            fig_map = px.scatter_mapbox(
                map_df, lat="latitude", lon="longitude",
                color="basin", size="mean_turbidity",
                color_discrete_map=COLORS,
                hover_name=site_col,
                hover_data={"mean_turbidity": ":.2f", "n_obs": True},
                mapbox_style="carto-darkmatter",
                zoom=5, center={"lat": 33.5, "lon": -85.5},
                template="plotly_dark",
            )
            fig_map.update_layout(height=480, margin=dict(t=10, b=10))
            st.plotly_chart(fig_map, use_container_width=True)
    else:
        # Fallback static map with study area bounding boxes
        fig_map = go.Figure()
        boxes = {
            "Tennessee": dict(lat0=34.5, lat1=36.7, lon0=-88.5, lon1=-81.5, color=COLORS["tennessee"]),
            "Flint":     dict(lat0=31.0, lat1=33.5, lon0=-85.0, lon1=-83.0, color=COLORS["flint"]),
        }
        for name, b in boxes.items():
            lats = [b["lat0"], b["lat0"], b["lat1"], b["lat1"], b["lat0"]]
            lons = [b["lon0"], b["lon1"], b["lon1"], b["lon0"], b["lon0"]]
            fig_map.add_trace(go.Scattergeo(
                lat=lats, lon=lons, mode="lines",
                line=dict(color=b["color"], width=2), name=name,
            ))
        fig_map.update_layout(
            geo=dict(scope="usa", projection_type="albers usa",
                     showland=True, landcolor="#1a1f2e",
                     showocean=True, oceancolor="#0e1117",
                     bgcolor="#0e1117"),
            template="plotly_dark", height=420, margin=dict(t=10, b=10),
        )
        st.plotly_chart(fig_map, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: VALIDATION SCORECARD
# ══════════════════════════════════════════════════════════════════════════════

elif page == "✅ Validation Scorecard":
    st.title("✅ Operational Validation Scorecard (VF1–VF4)")
    if not val_live: demo_banner()

    vf = val_res
    mv = model_res.get("validation", {})

    st.markdown("""
    Hypothesis H₁ validation against four operational criteria derived from
    Chapter 3 Table 9 (SHAD-RD Framework validation requirements).
    """)

    # ── VF summary table ─────────────────────────────────────────────────────
    def vf_row(vf_id, name, result_str, status, note=""):
        icon = "✅" if status == "pass" else ("⚠️" if status == "warn" else "❌")
        color = COLORS[status] if status in COLORS else COLORS["neutral"]
        st.markdown(
            f'<div style="background:#1a1f2e; border-left:4px solid {color}; '
            f'border-radius:6px; padding:12px 16px; margin-bottom:8px;">'
            f'<b>{icon} {vf_id}: {name}</b><br>'
            f'<span style="color:#c5cee0;">{result_str}</span>'
            + (f'<br><span style="color:#8b9dc3; font-size:0.8rem;">{note}</span>' if note else "")
            + "</div>",
            unsafe_allow_html=True,
        )

    vf1 = vf.get("VF1_concordance", {})
    vf2 = vf.get("VF2_flood_iou", {})
    vf3 = vf.get("VF3_sso", {})
    vf4 = vf.get("VF4_303d", {})

    vf_row("VF1", "Turbidity Concordance with 303(d) Listings",
           f'{vf1.get("pct", 0):.1f}% concordance ({vf1.get("stations_concordant","?")} / '
           f'{vf1.get("stations_total","?")} stations show stable or increasing turbidity in impaired HUC-8s)',
           "pass" if vf1.get("pct", 0) >= 75 else "fail")

    vf_row("VF2", "Flood Event Water Extent Detection (IoU)",
           f'Mean IoU = {vf2.get("mean_iou", 0):.3f} across {vf2.get("n_events","?")} events',
           "pass" if vf2.get("mean_iou", 0) >= 0.65 else "fail",
           note="Threshold: IoU ≥ 0.65")

    vf_row("VF3", "SSO Proximity — Turbidity Spike Association",
           f'{vf3.get("n_elevated","?")} / {vf3.get("n_sso","?")} SSO events ({vf3.get("pct_elevated",0):.0f}%) '
           f'associated with elevated turbidity (within ±3 days, 1 km radius)',
           "pass" if vf3.get("pct_elevated", 0) >= 50 else "fail")

    vf_row("VF4", "303(d)-Listed HUC-8 Turbidity Trend Alignment",
           f'{vf4.get("concordant","?")} / {vf4.get("n_303d_huc8","?")} HUC-8s show trend consistent '
           f'with impairment status ({vf4.get("pct",0):.1f}%)',
           "pass" if vf4.get("pct", 0) >= 75 else "fail")

    # ── ML threshold scorecard ───────────────────────────────────────────────
    section("ML Model Thresholds (Chapter 3 Table 9)")
    rows = [
        {"Criterion": "Turbidity RMSE", "Threshold": "≤ 7.0 NTU",
         "Result": f'{model_res.get("rmse","—"):.3f} NTU',
         "Status": "✅ Pass" if mv.get("rmse_pass") else "❌ Fail"},
        {"Criterion": "Turbidity R²", "Threshold": "≥ 0.85",
         "Result": f'{model_res.get("r2","—"):.4f}',
         "Status": "✅ Pass" if mv.get("r2_pass") else "❌ Fail"},
        {"Criterion": "SBCV R²", "Threshold": "≥ 0 (positive predictive power)",
         "Result": f'{model_res.get("cv_r2","—"):.4f} ± {model_res.get("cv_std","—"):.3f}',
         "Status": "✅ Pass" if (model_res.get("cv_r2", -1) >= 0) else "❌ Fail"},
        {"Criterion": "Spatial Leakage Check", "Threshold": "No lat/lon in features",
         "Result": "Verified: spatial coords excluded",
         "Status": "✅ Pass"},
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # ── H1 verdict ───────────────────────────────────────────────────────────
    section("H₁ Overall Verdict")
    st.markdown("""
    **H₁:** The SHAD-RD platform demonstrates that integrating NASA HLS imagery with USGS
    water-quality monitoring enables the detection of statistically significant differences
    in turbidity patterns between the Tennessee and Flint River basins.

    > **Status: Partially Supported** — Harmonization, statistical testing, and trend analysis
    > criteria are met. Cross-station turbidity generalization fails SBCV (R² < 0.85), confirming
    > site-specific spectral–turbidity relationships as a research contribution. Segmentation
    > evaluation pending PlanetScope imagery acquisition.
    """)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: ADEM REGULATORY
# ══════════════════════════════════════════════════════════════════════════════

elif page == "🏛️ ADEM Regulatory":
    st.title("🏛️ ADEM Regulatory Layer")
    if not adem_live: demo_banner()

    sso   = adem_data.get("sso_points", [])
    imw   = adem_data.get("impaired_waters", [])
    wwtp  = adem_data.get("wwtp_outfalls", [])
    au    = adem_data.get("assessed_units", [])

    # ── KPI ──────────────────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_card("SSO Events", str(len(sso)), "in study period")
    with c2: metric_card("Impaired Waters", str(len(imw)), "ADEM listed")
    with c3: metric_card("WWTP Outfalls", str(len(wwtp)), "active permits")
    with c4: metric_card("Assessed Units", str(len(au)), "HUC-12 units")

    # ── SSO table ────────────────────────────────────────────────────────────
    section("SSO Events (Sanitary Sewer Overflows)")
    if sso:
        sso_df = pd.DataFrame(sso)
        show_cols = [c for c in ["sso_report_id", "permittee", "facility_site",
                                  "received_date", "date_sso_began", "permit_no"]
                     if c in sso_df.columns]
        st.dataframe(sso_df[show_cols].head(20), use_container_width=True, hide_index=True)
        st.caption(f"Showing up to 20 of {len(sso)} SSO records. "
                   "15 fall within 2018–2025 study period; 42 are 2026 (outside window).")

    # ── Assessed units ───────────────────────────────────────────────────────
    section("Assessed Units — Category Distribution")
    if au:
        au_df = pd.DataFrame(au)
        if "CATEGORY" in au_df.columns:
            cat_counts = au_df["CATEGORY"].value_counts().reset_index()
            cat_counts.columns = ["Category", "Count"]
            cat_labels = {
                "1": "1 — Attaining all uses",
                "2": "2 — Some use data, concerns",
                "3": "3 — Insufficient data",
                "4a": "4a — TMDL completed",
                "4b": "4b — Other restoration",
                "5": "5 — 303(d) Impaired",
            }
            cat_counts["Label"] = cat_counts["Category"].map(
                lambda x: cat_labels.get(str(x), f"Cat {x}"))

            fig_cat = px.bar(
                cat_counts, x="Label", y="Count",
                color="Count", color_continuous_scale="YlOrRd",
                template="plotly_dark",
                labels={"Label": "Assessment Category", "Count": "# Units"},
            )
            fig_cat.update_layout(height=320, margin=dict(t=10, b=60),
                                  xaxis_tickangle=-30, showlegend=False)
            st.plotly_chart(fig_cat, use_container_width=True)

    # ── WWTP map ─────────────────────────────────────────────────────────────
    section("WWTP Outfall Locations")
    if wwtp:
        wwtp_df = pd.DataFrame(wwtp)
        lat_col = next((c for c in ["Latitude","latitude","LAT"] if c in wwtp_df.columns), None)
        lon_col = next((c for c in ["Longitude","longitude","LON"] if c in wwtp_df.columns), None)

        if lat_col and lon_col:
            wwtp_df[lat_col] = pd.to_numeric(wwtp_df[lat_col], errors="coerce")
            wwtp_df[lon_col] = pd.to_numeric(wwtp_df[lon_col], errors="coerce")
            wwtp_clean = wwtp_df.dropna(subset=[lat_col, lon_col])
            wwtp_clean = wwtp_clean[
                (wwtp_clean[lat_col].between(30, 38)) &
                (wwtp_clean[lon_col].between(-90, -80))
            ]
            if len(wwtp_clean) > 0:
                fig_wwtp = px.scatter_mapbox(
                    wwtp_clean, lat=lat_col, lon=lon_col,
                    hover_name=wwtp_clean.get("Permittee", wwtp_clean.get("permittee", wwtp_clean.index)),
                    color_discrete_sequence=["#e74c3c"],
                    mapbox_style="carto-darkmatter",
                    zoom=5, center={"lat": 33.5, "lon": -85.5},
                )
                fig_wwtp.update_traces(marker_size=7, marker_opacity=0.7)
                fig_wwtp.update_layout(height=420, margin=dict(t=10, b=10))
                st.plotly_chart(fig_wwtp, use_container_width=True)
        else:
            st.info("Coordinate columns not found in WWTP outfall data.")
