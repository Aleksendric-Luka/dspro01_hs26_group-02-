"""Evaluation metrics: standard regression errors plus duck-curve metrics.

Sign convention: error = prediction − actual. A positive bias means the model
over-estimates the residual load (i.e. under-estimates solar).
"""

import numpy as np
import pandas as pd

from src import config


def _in_months(frame: pd.DataFrame) -> pd.Series:
    first, last = config.DUCK_MONTHS
    return frame["timestamp"].dt.month.between(first, last)


def regression_metrics(actual: pd.Series, predicted: pd.Series, frame: pd.DataFrame) -> dict:
    """MAE, RMSE, R², bias and two error measures for the hours that matter most.

    * summer midday: April–September, 11:00–15:59 (depth of the duck's belly)
    * evening: all months, 17:00–21:59 (the evening ramp and peak)
    """
    error = predicted - actual
    hour = frame["timestamp"].dt.hour
    summer_midday = _in_months(frame) & hour.between(11, 15)
    evening = hour.between(17, 21)
    return {
        "n_test_hours": int(len(actual)),
        "MAE": float(error.abs().mean()),
        "RMSE": float(np.sqrt((error ** 2).mean())),
        "R2": float(1 - (error ** 2).sum() / ((actual - actual.mean()) ** 2).sum()),
        "bias": float(error.mean()),
        "MAE_summer_midday": float(error[summer_midday].abs().mean()),
        "bias_summer_midday": float(error[summer_midday].mean()),
        "MAE_evening": float(error[evening].abs().mean()),
    }


def daily_duck(frame: pd.DataFrame, column: str) -> pd.DataFrame:
    """Per day (April–September): midday trough, its hour, evening peak and ramp.

    Trough = minimum between 10:00 and 16:59, peak = maximum between 17:00 and
    22:59, ramp = peak − trough. Only days with both windows complete are kept.
    """
    data = frame.loc[_in_months(frame), ["timestamp", column]].copy()
    data["date"] = data["timestamp"].dt.date
    data["hour"] = data["timestamp"].dt.hour
    t0, t1 = config.TROUGH_HOURS
    e0, e1 = config.EVENING_HOURS

    trough = data[data["hour"].between(t0, t1)]
    evening = data[data["hour"].between(e0, e1)]
    complete = (trough.groupby("date").size().eq(t1 - t0 + 1)
                & evening.groupby("date").size().eq(e1 - e0 + 1))
    days = complete[complete].index

    lowest = trough.loc[trough.groupby("date")[column].idxmin()].set_index("date")
    peak = evening.groupby("date")[column].max()
    result = pd.DataFrame({
        "trough": lowest[column],
        "trough_hour": lowest["hour"],
        "peak": peak,
    }).loc[days]
    result["ramp"] = result["peak"] - result["trough"]
    return result


def duck_metrics(frame: pd.DataFrame, actual: str, predicted: str) -> dict:
    """How well a model sees the midday trough and the evening ramp, day by day."""
    observed = daily_duck(frame, actual)
    forecast = daily_duck(frame, predicted).loc[observed.index]
    return {
        "duck_days": int(len(observed)),
        "trough_MAE": float((forecast["trough"] - observed["trough"]).abs().mean()),
        "ramp_MAE": float((forecast["ramp"] - observed["ramp"]).abs().mean()),
        "trough_hour_within_1h": float(((forecast["trough_hour"] - observed["trough_hour"]).abs() <= 1).mean()),
    }


def pretty_table(table: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Readable metrics table: model labels as index, labelled and rounded columns."""
    out = table.copy()
    out["model"] = out["model"].map(config.MODEL_LABELS).fillna(out["model"])
    out = out.set_index("model")[columns]
    for column in columns:
        if column == "R2":
            out[column] = out[column].round(2)
        elif column == "trough_hour_within_1h":
            out[column] = (100 * out[column]).round(0).astype("Int64").astype(str) + " %"
        else:
            out[column] = out[column].round(0).astype("Int64")
    return out.rename(columns=METRIC_LABELS).rename_axis(None)


METRIC_LABELS = {
    "MAE": "MAE (MW)",
    "RMSE": "RMSE (MW)",
    "R2": "R²",
    "bias": "Bias (MW)",
    "MAE_summer_midday": "MAE summer midday (MW)",
    "bias_summer_midday": "Bias summer midday (MW)",
    "MAE_evening": "MAE evening 17–22 h (MW)",
    "trough_MAE": "Trough error (MW)",
    "ramp_MAE": "Ramp error (MW)",
    "trough_hour_within_1h": "Trough hour ±1 h",
}
