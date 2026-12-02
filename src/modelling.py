"""Shared training and evaluation loop for Experiments A and B.

Both experiments use the same splits, baseline and metrics, so their results
can be compared row by row. Only the feature set differs.
"""

import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

from src import config, features, metrics

# Model variants: experiment, capacity proxy on/off, seven site radiations instead of the mean
VARIANTS = {
    "A_no_proxy": {"experiment": "A", "proxy": False},
    "A": {"experiment": "A", "proxy": True},
    "A_sites": {"experiment": "A", "proxy": True, "sites": True},
    "B_no_proxy": {"experiment": "B", "proxy": False},
    "B": {"experiment": "B", "proxy": True},
}


def split_masks(frame: pd.DataFrame) -> dict[str, tuple[pd.Series, pd.Series]]:
    """Train and test masks of the two splits.

    * ``chronological``: hold-out by time (out-of-time test). Train on
      2021–2024, test on all hours of 2025 – the situation of a real forecast.
    * ``random``: random hold-out of 20 % of all hours (seed 42). Test hours lie
      between training hours of the same days and years, so this split is optimistic.
    """
    test_chrono = frame["timestamp"] >= config.TEST_START
    _, random_test_index = train_test_split(frame.index, test_size=config.RANDOM_TEST_SHARE,
                                            random_state=config.RANDOM_SEED)
    test_random = frame.index.isin(random_test_index)
    test_random = pd.Series(test_random, index=frame.index)
    return {
        "chronological": (~test_chrono, test_chrono),
        "random": (~test_random, test_random),
    }


def fit_predict(frame: pd.DataFrame, train: pd.Series, experiment: str, proxy: bool = True,
                sites: bool = False) -> tuple[LinearRegression, pd.Series, list[str]]:
    """Fit ordinary least squares on the training rows and predict every row."""
    X = features.design_matrix(frame, experiment, proxy=proxy, sites=sites)
    model = LinearRegression().fit(X[train], frame.loc[train, config.TARGET])
    return model, pd.Series(model.predict(X), index=frame.index), list(X.columns)


def run(frame: pd.DataFrame, variant_names: list[str]) -> dict:
    """Train every variant on both splits and score it against the baseline.

    Returns the metrics table, the predictions per split and the fitted models.
    The metrics table has one row per model and evaluation:

    * ``chronological`` – test year 2025, including the duck-curve metrics,
    * ``random`` – the random 20 % test hours,
    * ``random_2025`` – the random-split models scored on their 2025 test hours only.
    """
    splits = split_masks(frame)
    predictions = {split: frame[["timestamp"]].copy() for split in splits}
    models, columns, rows = {}, {}, []

    for split, (train, test) in splits.items():
        predictions[split]["baseline"] = frame["baseline"]
        for name in variant_names:
            model, predicted, used = fit_predict(frame, train, **VARIANTS[name])
            predictions[split][name] = predicted
            models[(name, split)], columns[name] = model, used

        evaluations = {split: test}
        if split == "random":
            evaluations["random_2025"] = test & (frame["timestamp"] >= config.TEST_START)
        for evaluation, mask in evaluations.items():
            scored = frame.loc[mask]
            for name in ["baseline", *variant_names]:
                predicted = predictions[split].loc[mask, name]
                row = {"model": name, "split": evaluation,
                       **metrics.regression_metrics(scored[config.TARGET], predicted, scored)}
                if evaluation == "chronological":
                    duck_frame = scored[["timestamp", config.TARGET]].assign(prediction=predicted)
                    row.update(metrics.duck_metrics(duck_frame, config.TARGET, "prediction"))
                rows.append(row)

    return {
        "metrics": pd.DataFrame(rows),
        "predictions": predictions,
        "models": models,
        "columns": columns,
        "splits": splits,
    }


def coefficient_table(model: LinearRegression, columns: list[str], name: str) -> pd.DataFrame:
    """Intercept and coefficients of one fitted model in long format."""
    values = pd.Series([model.intercept_, *model.coef_], index=["intercept", *columns])
    return values.rename("coefficient").rename_axis("feature").reset_index().assign(model=name)
