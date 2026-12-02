"""Feature engineering for the day-ahead residual-load models.

Day-ahead framing: a forecast for day D is issued around noon on day D-1.
Every feature must therefore be known at that moment:

* calendar information of the target hour (always known),
* weather of the target hour (here: historical weather, i.e. a perfect forecast),
* observations that are at least ``FORECAST_DELAY_HOURS`` (48 h) old.
"""

from collections import Counter
from functools import lru_cache

import holidays
import numpy as np
import pandas as pd

from src import config

# ---------------------------------------------------------------------------
# Feature groups (documented here so notebooks and report use the same names)
# ---------------------------------------------------------------------------
FEATURE_DESCRIPTIONS = {
    "temperature_2m": "Mean air temperature of the seven sites (°C)",
    "temperature_2m_sq": "Squared temperature: lets a linear model bend for heating and cooling demand",
    "shortwave_radiation": "Mean shortwave radiation of the seven sites during the hour (W/m², aligned)",
    "solar_proxy": "Expected solar generation = pv_factor × shortwave_radiation (MW)",
    "hour × day type": "One indicator per local hour, separately for working days and weekends/holidays",
    "weekday": "One indicator per weekday",
    "month": "One indicator per month",
    "is_holiday": "Public holiday in at least half of the Swiss cantons",
}


@lru_cache(maxsize=None)
def swiss_holidays(first_year: int, last_year: int) -> frozenset:
    """Public holidays observed in at least half of the Swiss cantons.

    Only New Year, Ascension, National Day and Christmas are holidays everywhere.
    Good Friday, Easter Monday, Whit Monday and St Stephen's Day are cantonal, but
    most cantons observe them, and they lower the national load just as much.
    """
    years = range(first_year, last_year + 1)
    cantons = holidays.CH.subdivisions
    counts = Counter(day for canton in cantons for day in holidays.CH(subdiv=canton, years=years))
    return frozenset(day for day, n in counts.items() if n >= len(cantons) / 2)


def add_calendar(frame: pd.DataFrame) -> pd.DataFrame:
    """Calendar features derived from the local timestamp.

    The raw date is not used as a number: in a linear model it would act as a
    straight trend line and extrapolate into the test year. Its information is
    split into hour, weekday, month and public holiday instead.
    """
    out = frame.copy()
    local = out["timestamp"]
    holiday_days = swiss_holidays(int(local.dt.year.min()), int(local.dt.year.max()))
    out["hour"] = local.dt.hour
    out["weekday"] = local.dt.day_of_week
    out["month"] = local.dt.month
    out["is_holiday"] = local.dt.date.isin(holiday_days).astype(int)
    out["is_offday"] = ((out["weekday"] >= 5) | (out["is_holiday"] == 1)).astype(int)
    return out


def add_capacity_proxy(frame: pd.DataFrame,
                       window_days: int = config.CAPACITY_WINDOW_DAYS,
                       delay_hours: int = config.FORECAST_DELAY_HOURS) -> pd.DataFrame:
    """PV capacity proxy that follows the growth of installed solar capacity.

    ``pv_factor`` (MW per W/m²) = solar generation / radiation, both summed over
    the last ``window_days`` days and shifted by ``delay_hours`` so that only
    information available at forecast time is used. ``solar_proxy`` multiplies
    it with the radiation of the target hour and estimates solar generation in MW.

    Rows are consecutive hours (checked in data preparation), so a rolling
    window of ``window_days * 24`` rows covers exactly that many days.
    """
    out = frame.copy()
    window = window_days * 24
    solar_sum = out["solar"].rolling(window, min_periods=window).sum()
    radiation_sum = out["shortwave_radiation"].rolling(window, min_periods=window).sum()
    out["pv_factor"] = (solar_sum / radiation_sum).shift(delay_hours)
    out["solar_proxy"] = out["pv_factor"] * out["shortwave_radiation"]
    return out


def add_baseline(frame: pd.DataFrame, lag_hours: int = config.BASELINE_LAG_HOURS) -> pd.DataFrame:
    """Previous-week baseline: residual load 168 hours (one week) earlier.

    The lag counts absolute hours; in the week after a clock change it therefore
    points to the neighbouring local hour, which is negligible here.
    """
    out = frame.copy()
    out["baseline"] = out[config.TARGET].shift(lag_hours)
    return out


def build_model_frame(merged: pd.DataFrame) -> pd.DataFrame:
    """Merged data plus all features; drops the warm-up hours without proxy or baseline."""
    frame = add_baseline(add_capacity_proxy(add_calendar(merged)))
    frame["temperature_2m_sq"] = frame["temperature_2m"] ** 2
    return frame.dropna(subset=["pv_factor", "baseline"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Design matrices for the linear regression
# ---------------------------------------------------------------------------
def _one_hot(values: pd.Series, categories: list, prefix: str) -> pd.DataFrame:
    """Indicator columns with fixed categories, so train and test always match."""
    categorical = pd.Categorical(values, categories=categories)
    return pd.get_dummies(categorical, prefix=prefix, drop_first=True, dtype=float).set_axis(values.index)


def weather_matrix(frame: pd.DataFrame, proxy: bool = True, sites: bool = False) -> pd.DataFrame:
    """Experiment A inputs: temperature, radiation and (optionally) the capacity proxy.

    ``sites=True`` uses the seven site radiations instead of their equal-weight mean.
    """
    radiation = config.SITE_RADIATION_COLUMNS if sites else ["shortwave_radiation"]
    columns = ["temperature_2m", "temperature_2m_sq", *radiation]
    if proxy:
        columns.append("solar_proxy")
    return frame[columns].astype(float)


def calendar_matrix(frame: pd.DataFrame) -> pd.DataFrame:
    """Calendar inputs added in Experiment B."""
    day_type = np.where(frame["is_offday"] == 1, "off", "work")
    hour_day = pd.Series([f"{h:02d}_{d}" for h, d in zip(frame["hour"], day_type)], index=frame.index)
    hour_day_categories = [f"{h:02d}_{d}" for d in ("work", "off") for h in range(24)]
    return pd.concat([
        _one_hot(hour_day, hour_day_categories, "hour"),
        _one_hot(frame["weekday"], list(range(7)), "weekday"),
        _one_hot(frame["month"], list(range(1, 13)), "month"),
        frame[["is_holiday"]].astype(float),
    ], axis=1)


def design_matrix(frame: pd.DataFrame, experiment: str, proxy: bool = True,
                  sites: bool = False) -> pd.DataFrame:
    """Feature matrix for Experiment ``"A"`` (weather) or ``"B"`` (weather + calendar)."""
    weather = weather_matrix(frame, proxy=proxy, sites=sites)
    if experiment == "A":
        return weather
    if experiment == "B":
        return pd.concat([weather, calendar_matrix(frame)], axis=1)
    raise ValueError("experiment must be 'A' or 'B'")
