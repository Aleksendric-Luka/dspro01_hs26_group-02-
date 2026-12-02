"""Matplotlib helpers for the modelling notebooks (same colours as the dashboard)."""

import matplotlib.pyplot as plt
import pandas as pd

from src import config

_DASH = {"solid": "-", "dash": "--", "dot": ":", "dashdot": "-."}


def label(name: str) -> str:
    """Display name of a series."""
    return "Actual residual load" if name == "actual" else config.MODEL_LABELS.get(name, name)


def draw(ax, x, y, name: str, **kwargs):
    """Draw one series in its fixed colour and line style."""
    style = config.SERIES_STYLE[name]
    options = {"color": style["color"], "linestyle": _DASH[style["dash"]],
               "linewidth": style["width"], "label": label(name)} | kwargs
    return ax.plot(x, y, **options)


def by_hour(data: pd.DataFrame, names: list[str], statistic: str = "mae") -> pd.DataFrame:
    """Mean absolute error (``mae``) or mean error (``bias``) per local hour."""
    error = data[names].sub(data["actual"], axis=0)
    if statistic == "mae":
        error = error.abs()
    return error.groupby(data["timestamp"].dt.hour).mean()


def error_by_hour(data: pd.DataFrame, names: list[str], title: str):
    """Two panels: MAE and bias per hour of the day."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharex=True)
    for ax, statistic, ylabel in zip(axes, ["mae", "bias"],
                                     ["Mean absolute error (MW)", "Mean error: forecast − actual (MW)"]):
        table = by_hour(data, names, statistic)
        for name in names:
            draw(ax, table.index, table[name], name, marker="o", markersize=3)
        ax.set(xlabel="Hour of day (local time)", ylabel=ylabel, xticks=range(0, 24, 3))
    axes[1].axhline(0, color=config.COLORS["actual"], linewidth=0.8)
    axes[0].set_title("Error size", loc="left")
    axes[1].set_title("Bias (> 0: forecast too high)", loc="left")
    axes[0].legend(frameon=False, fontsize=9)
    fig.suptitle(title, x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    return fig


def period(data: pd.DataFrame, names: list[str], start: str, end: str, title: str):
    """Actual residual load and forecasts over a short period (e.g. one week)."""
    window = data.loc[data["timestamp"].between(pd.Timestamp(start, tz=config.ZONE),
                                                pd.Timestamp(end, tz=config.ZONE))]
    fig, ax = plt.subplots(figsize=(12, 4.4))
    for name in ["actual", *names]:
        draw(ax, window["timestamp"], window[name], name)
    ax.set(ylabel="Residual load (MW)", title=title)
    ax.legend(frameon=False, fontsize=9, ncol=2, loc="lower left")
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig


def mean_day(data: pd.DataFrame, names: list[str], title: str):
    """Average daily profile: the shape of the duck in actual data and forecasts."""
    profile = data.groupby(data["timestamp"].dt.hour)[["actual", *names]].mean()
    fig, ax = plt.subplots(figsize=(10, 4.4))
    for name in ["actual", *names]:
        draw(ax, profile.index, profile[name], name)
    ax.set(xlabel="Hour of day (local time)", ylabel="Mean residual load (MW)",
           xticks=range(0, 24, 3), title=title)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    return fig
