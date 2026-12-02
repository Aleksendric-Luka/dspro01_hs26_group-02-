"""Cached data access and chart helpers for the dashboard.

The dashboard only reads files exported by the notebooks; it never trains a model.
Run order: 01 → 02 energy → 02 weather → 02 merge → 03 A → 03 B.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from src import config, data_io, features  # noqa: E402

PRED = config.PREDICTIONS_DIR
REQUIRED = [
    config.MERGED_CSV, config.LOAD_TIMING_CHECK_CSV,
    PRED / "predictions_A_2025.csv", PRED / "predictions_B_2025.csv",
    PRED / "metrics_all.csv", PRED / "coefficients_A.csv", PRED / "coefficients_B.csv",
    PRED / "capacity_by_year.csv", PRED / "pv_factor_daily.csv", PRED / "proxy_solar_check.csv",
    PRED / "load_by_window.csv", PRED / "load_reaction_by_block.csv",
]
COLORS = config.COLORS
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MAIN_MODELS = ["baseline", "A_no_proxy", "A", "A_sites", "B_no_proxy", "B"]


def missing_files() -> list[str]:
    return [data_io.relative(path) for path in REQUIRED if not path.exists()]


def label(name: str) -> str:
    return "Actual residual load" if name == "actual" else config.MODEL_LABELS.get(name, name)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def merged() -> pd.DataFrame:
    """All hours 2021–2025 with calendar columns."""
    frame = features.add_calendar(data_io.read_timestamped_csv(config.MERGED_CSV))
    frame["year"] = frame["timestamp"].dt.year
    return frame


@st.cache_data(show_spinner=False)
def predictions() -> pd.DataFrame:
    """Test year 2025: actual values, inputs and the forecasts of all models."""
    a = data_io.read_timestamped_csv(PRED / "predictions_A_2025.csv")
    b = data_io.read_timestamped_csv(PRED / "predictions_B_2025.csv")
    out = features.add_calendar(a.merge(b, on="timestamp", validate="one_to_one"))
    out["actual"] = out[config.TARGET]
    out["date"] = out["timestamp"].dt.tz_localize(None).dt.normalize()
    return out


@st.cache_data(show_spinner=False)
def table(name: str) -> pd.DataFrame:
    return pd.read_csv(PRED / name)


@st.cache_data(show_spinner=False)
def timing_check() -> pd.DataFrame:
    return pd.read_csv(config.LOAD_TIMING_CHECK_CSV)


@st.cache_data(show_spinner=False)
def proxy_coefficient() -> float:
    coefficients = table("coefficients_B.csv")
    row = coefficients[(coefficients["model"] == "B") & (coefficients["feature"] == "solar_proxy")]
    return float(row["coefficient"].iloc[0])


@st.cache_data(show_spinner=False)
def yearly_duck(months: tuple[int, int] | None = config.DUCK_MONTHS, daytype: str = "all") -> pd.DataFrame:
    """Mean residual load per year and hour, plus trough and ramp of each mean day."""
    frame = merged()
    mask = pd.Series(True, index=frame.index)
    if months is not None:
        in_season = frame["month"].between(*months)
        mask &= in_season if months[0] <= months[1] else ~frame["month"].between(months[1] + 1, months[0] - 1)
    if daytype == "work":
        mask &= frame["is_offday"].eq(0)
    elif daytype == "off":
        mask &= frame["is_offday"].eq(1)
    return frame[mask].groupby(["hour", "year"])[config.TARGET].mean().unstack("year")


def duck_shape(profile: pd.Series) -> dict:
    """Trough (10–16 h), evening peak (17–22 h) and ramp of a mean daily profile."""
    trough = profile.loc[config.TROUGH_HOURS[0]:config.TROUGH_HOURS[1]]
    evening = profile.loc[config.EVENING_HOURS[0]:config.EVENING_HOURS[1]]
    return {"trough": trough.min(), "trough_hour": int(trough.idxmin()),
            "peak": evening.max(), "peak_hour": int(evening.idxmax()),
            "ramp": evening.max() - trough.min()}


@st.cache_data(show_spinner=False)
def daily_summary() -> pd.DataFrame:
    """Per day of 2025: radiation, B1 error and baseline error."""
    data = predictions()
    grouped = data.groupby("date")
    summary = pd.DataFrame({
        "radiation": grouped["shortwave_radiation"].sum() / 1000,  # kWh/m²
        "mae_B": grouped.apply(lambda d: (d["B"] - d["actual"]).abs().mean()),
        "mae_baseline": grouped.apply(lambda d: (d["baseline"] - d["actual"]).abs().mean()),
        "month": grouped["month"].first(),
        "is_offday": grouped["is_offday"].first(),
        "hours": grouped.size(),
    })
    return summary


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def add_line(fig: go.Figure, x, y, name: str, row=None, col=None, show_legend: bool = True,
             display_name: str | None = None, **line) -> None:
    style = config.SERIES_STYLE[name]
    text = display_name or label(name)
    fig.add_trace(go.Scatter(
        x=x, y=y, name=text, mode="lines", showlegend=show_legend,
        line={"color": style["color"], "dash": style["dash"], "width": style["width"]} | line,
        hovertemplate=f"{text}: %{{y:,.0f}} MW<extra></extra>",
    ), row=row, col=col)


def style_figure(fig: go.Figure, height: int = 420, title: str | None = None) -> go.Figure:
    fig.update_layout(
        template="plotly_white", height=height,
        title={"text": title, "x": 0, "xanchor": "left", "font": {"size": 15}} if title else None,
        margin={"l": 10, "r": 10, "t": 60 if title else 30, "b": 10},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0, "font": {"size": 12}},
        hoverlabel={"bgcolor": "white"},
        font={"color": COLORS["actual"]},
    )
    fig.update_xaxes(gridcolor=COLORS["grid"], zeroline=False)
    fig.update_yaxes(gridcolor=COLORS["grid"], zeroline=False, separatethousands=True)
    return fig


def hour_axis(fig: go.Figure, **kwargs) -> None:
    fig.update_xaxes(tickmode="array", tickvals=list(range(0, 24, 3)),
                     ticktext=[f"{h:02d}:00" for h in range(0, 24, 3)], **kwargs)


def fmt(value: float, unit: str = "MW") -> str:
    return f"{value:,.0f} {unit}".replace(",", "'")
