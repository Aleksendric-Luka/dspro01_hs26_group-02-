"""Evaluation helpers: uncertainty, backtest, robustness and sensitivity checks.

Used by ``04_evaluation``. Every check reuses the feature matrices, model
variants and metrics of the modelling phase, so its numbers can be compared
directly with ``03_data_modelling_A`` and ``03_data_modelling_B``.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from src import config, features, metrics, modelling


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
def year_mask(frame: pd.DataFrame, year: int) -> pd.Series:
    """Rows of one Swiss calendar year."""
    start = pd.Timestamp(f"{year}-01-01", tz=config.ZONE)
    end = pd.Timestamp(f"{year + 1}-01-01", tz=config.ZONE)
    return frame["timestamp"].ge(start) & frame["timestamp"].lt(end)


def score(frame: pd.DataFrame, predicted: pd.Series, mask: pd.Series) -> dict:
    """Regression and duck-curve metrics of one forecast on the rows in ``mask``."""
    scored = frame.loc[mask]
    result = metrics.regression_metrics(scored[config.TARGET], predicted[mask], scored)
    duck_frame = scored[["timestamp", config.TARGET]].assign(prediction=predicted[mask])
    result.update(metrics.duck_metrics(duck_frame, config.TARGET, "prediction"))
    result["nMAE"] = result["MAE"] / float(scored[config.TARGET].mean())
    return result


# ---------------------------------------------------------------------------
# Uncertainty: block bootstrap
# ---------------------------------------------------------------------------
def block_bootstrap_mae(timestamps: pd.Series, errors: pd.DataFrame, block_days: int = 7,
                        n_resamples: int = 2000, seed: int = config.RANDOM_SEED) -> pd.DataFrame:
    """MAE of each column of ``errors`` in resampled versions of the test period.

    The test period is cut into consecutive blocks of ``block_days`` days. Each
    resample draws as many blocks as there are, with replacement. Whole blocks
    keep the strong correlation between neighbouring hours and days intact, so
    the spread is not underestimated as it would be with single hours.
    Returns one row per resample and one column per forecast.
    """
    days = (timestamps.dt.tz_localize(None).dt.normalize() - timestamps.dt.tz_localize(None).dt.normalize().min()).dt.days
    block = (days // block_days).to_numpy()
    n_blocks = block.max() + 1
    counts = np.bincount(block, minlength=n_blocks)
    sums = {name: np.bincount(block, weights=errors[name].abs().to_numpy(), minlength=n_blocks)
            for name in errors.columns}
    draws = np.random.default_rng(seed).integers(0, n_blocks, size=(n_resamples, n_blocks))
    hours = counts[draws].sum(axis=1)
    return pd.DataFrame({name: total[draws].sum(axis=1) / hours for name, total in sums.items()})


def interval(values: pd.Series | np.ndarray, level: float = 0.95) -> tuple[float, float]:
    """Central percentile interval (e.g. 2.5 % and 97.5 % for ``level=0.95``)."""
    tail = 100 * (1 - level) / 2
    low, high = np.percentile(values, [tail, 100 - tail])
    return float(low), float(high)


# ---------------------------------------------------------------------------
# Generalisation: rolling-origin backtest
# ---------------------------------------------------------------------------
def rolling_origin(frame: pd.DataFrame, test_years: list[int], variant_names: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Time-series cross-validation with an expanding training window.

    For every test year, each variant is trained on all earlier hours and
    tested on the hours of that year; the baseline is scored on the same hours.
    Returns the metrics (one row per test year and model) and the weather
    coefficients of every fitted model.
    """
    rows, coefficients = [], []
    for year in test_years:
        test = year_mask(frame, year)
        train = frame["timestamp"].lt(frame.loc[test, "timestamp"].min())
        rows.append({"test_year": year, "model": "baseline", "train_hours": 0,
                     **score(frame, frame["baseline"], test)})
        for name in variant_names:
            model, predicted, columns = modelling.fit_predict(frame, train, **modelling.VARIANTS[name])
            rows.append({"test_year": year, "model": name, "train_hours": int(train.sum()),
                         **score(frame, predicted, test)})
            coefficients.append(modelling.coefficient_table(model, columns, name).assign(test_year=year))
    return pd.DataFrame(rows), pd.concat(coefficients, ignore_index=True)


# ---------------------------------------------------------------------------
# Robustness: window of the capacity proxy
# ---------------------------------------------------------------------------
def model_frame_with_window(merged: pd.DataFrame, window_days: int) -> pd.DataFrame:
    """Same as ``features.build_model_frame``, but with another proxy window."""
    frame = features.add_baseline(features.add_capacity_proxy(features.add_calendar(merged), window_days=window_days))
    frame["temperature_2m_sq"] = frame["temperature_2m"] ** 2
    return frame.dropna(subset=["pv_factor", "baseline"]).reset_index(drop=True)


def proxy_window_check(merged: pd.DataFrame, windows: list[int], variant: str = "B") -> pd.DataFrame:
    """Chronological hold-out (test 2025) of one variant for several proxy windows."""
    rows = []
    for window in windows:
        frame = model_frame_with_window(merged, window)
        train = frame["timestamp"].lt(config.TEST_START)
        _, predicted, _ = modelling.fit_predict(frame, train, **modelling.VARIANTS[variant])
        test = ~train
        summer_midday = (test & frame["timestamp"].dt.month.between(*config.DUCK_MONTHS)
                         & frame["timestamp"].dt.hour.between(11, 15))
        solar_error = frame.loc[summer_midday, "solar_proxy"] - frame.loc[summer_midday, "solar"]
        rows.append({"window_days": window, "train_hours": int(train.sum()), **score(frame, predicted, test),
                     "solar_bias_summer_midday": float(solar_error.mean()),
                     "solar_MAE_summer_midday": float(solar_error.abs().mean())})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Midday bias: two possible fixes
# ---------------------------------------------------------------------------
def load_block_indicator(frame: pd.DataFrame) -> pd.Series:
    """1 in the blocks in which the load series runs one hour early (Jan–Aug 2023, 2025)."""
    inside = pd.Series(False, index=frame.index)
    for start, end in config.LOAD_SHIFT_BLOCKS:
        inside |= frame["timestamp"].ge(start) & frame["timestamp"].lt(end)
    return inside.astype(float)


def fit_predict_with_block(frame: pd.DataFrame, train: pd.Series) -> tuple[LinearRegression, pd.Series, list[str]]:
    """B1 plus an indicator of the load blocks and its interactions with sunshine.

    The model can learn from the 2023 block how a period with the other load
    definition differs in level and in its reaction to radiation and solar.
    """
    X = features.design_matrix(frame, "B", proxy=True)
    block = load_block_indicator(frame)
    X = X.assign(load_block=block,
                 load_block_x_radiation=block * frame["shortwave_radiation"],
                 load_block_x_solar_proxy=block * frame["solar_proxy"])
    model = LinearRegression().fit(X[train], frame.loc[train, config.TARGET])
    return model, pd.Series(model.predict(X), index=frame.index), list(X.columns)


def recalibration(frame: pd.DataFrame, predicted: pd.Series,
                  window_days: int = config.CAPACITY_WINDOW_DAYS, delay_days: int = 2) -> pd.Series:
    """Correction from recent errors of the same local hour.

    For the target hour *h* of day *D*, the correction is the mean error
    (actual − forecast) at hour *h* over the ``window_days`` days that end
    ``delay_days`` days before *D*. With two days of delay, the newest error used
    is at least 12 hours old when the forecast is issued at noon on *D − 1* – the
    same rule as for the capacity proxy. Hours without a full window get 0.
    """
    error = frame[config.TARGET] - predicted
    hour = frame["timestamp"].dt.hour
    correction = error.groupby(hour).transform(
        lambda values: values.rolling(window_days, min_periods=window_days).mean().shift(delay_days))
    return correction.fillna(0.0)


# ---------------------------------------------------------------------------
# Sensitivity: weather forecast errors
# ---------------------------------------------------------------------------
def perturb_weather(frame: pd.DataFrame, radiation_sd: float = 0.0, temperature_sd: float = 0.0,
                    seed: int = 0) -> pd.DataFrame:
    """Turn observed weather into a simulated day-ahead weather forecast.

    Each day gets one random radiation factor ``1 + e`` (``e`` ~ N(0, radiation_sd),
    the whole day is forecast too sunny or too cloudy) and one random temperature
    offset (~ N(0, temperature_sd) in °C). The capacity proxy is recomputed with
    the perturbed radiation; ``pv_factor`` stays unchanged because it uses
    observed solar and radiation that are known at forecast time.
    """
    rng = np.random.default_rng(seed)
    day = frame["timestamp"].dt.tz_localize(None).dt.normalize()
    days = day.unique()
    factor = pd.Series(np.clip(1 + rng.normal(0, radiation_sd, len(days)), 0, None), index=days)
    offset = pd.Series(rng.normal(0, temperature_sd, len(days)), index=days)
    out = frame.copy()
    out["shortwave_radiation"] = frame["shortwave_radiation"] * day.map(factor).to_numpy()
    out["temperature_2m"] = frame["temperature_2m"] + day.map(offset).to_numpy()
    out["temperature_2m_sq"] = out["temperature_2m"] ** 2
    out["solar_proxy"] = out["pv_factor"] * out["shortwave_radiation"]
    return out


def weather_sensitivity(frame: pd.DataFrame, model: LinearRegression, test: pd.Series, settings: list[dict],
                        repeats: int = 20) -> pd.DataFrame:
    """Score a fitted B1 when its weather inputs carry simulated forecast errors.

    ``settings`` is a list of ``perturb_weather`` arguments (``radiation_sd``,
    ``temperature_sd``). For each setting and repeat, the table records the
    realised error of the weather inputs and the metrics of the forecast. The
    model is not retrained: it was fitted on observed weather, as in the project.
    """
    test_frame = frame.loc[test].copy()
    daylight = test_frame["shortwave_radiation"] > 0
    rows = []
    for setting in settings:
        for repeat in range(repeats):
            noisy = perturb_weather(test_frame, seed=repeat, **setting)
            X = features.design_matrix(noisy, "B", proxy=True)
            predicted = pd.Series(model.predict(X), index=test_frame.index)
            radiation_error = (noisy["shortwave_radiation"] - test_frame["shortwave_radiation"])[daylight]
            rows.append({
                **setting, "repeat": repeat,
                "radiation_rMAE": float(radiation_error.abs().mean() / test_frame.loc[daylight, "shortwave_radiation"].mean()),
                "temperature_MAE": float((noisy["temperature_2m"] - test_frame["temperature_2m"]).abs().mean()),
                **score(test_frame, predicted, pd.Series(True, index=test_frame.index)),
            })
    return pd.DataFrame(rows)
