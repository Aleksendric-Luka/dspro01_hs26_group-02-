"""Data-quality checks against the timezone-aware hourly reference calendar."""

import pandas as pd

from src import config


def expected_calendar(start: pd.Timestamp = config.STUDY_START,
                      end: pd.Timestamp = config.STUDY_END) -> pd.DatetimeIndex:
    """Every hourly instant from ``start`` (inclusive) to ``end`` (exclusive).

    The calendar is built in Europe/Zurich, so it contains the 2024 leap day,
    skips the missing hour of each spring clock change and contains both
    occurrences of 02:00 at each autumn clock change.
    """
    return pd.date_range(start, end, freq="h", inclusive="left")


def coverage_report(timestamps: pd.Series, values: pd.DataFrame | None = None,
                    expected: pd.DatetimeIndex | None = None) -> pd.Series:
    """Counts of coverage problems; every entry must be zero for clean data."""
    expected = expected_calendar() if expected is None else expected
    actual = pd.DatetimeIndex(timestamps)
    report = {
        "Missing expected hours": len(expected.difference(actual)),
        "Unexpected timestamps": len(actual.difference(expected)),
        "Duplicate timestamps": int(actual.duplicated().sum()),
        "Missing timestamps": int(pd.Series(timestamps).isna().sum()),
    }
    if values is not None:
        for column in values.columns:
            report[f"Missing {column} values"] = int(values[column].isna().sum())
    return pd.Series(report, name="Count")


def assert_clean(report: pd.Series | pd.DataFrame, what: str = "the data") -> None:
    """Stop execution if any coverage count is non-zero."""
    if report.to_numpy().any():
        raise ValueError(f"Review the non-zero counts in {what} before continuing.")


def coverage_by_year(timestamps: pd.Series, expected: pd.DatetimeIndex | None = None) -> pd.DataFrame:
    """Expected and observed hours per Swiss calendar year."""
    expected = expected_calendar() if expected is None else expected
    actual = pd.DatetimeIndex(timestamps)
    table = pd.DataFrame({
        "expected_hours": pd.Series(expected.year).value_counts().sort_index(),
        "rows": pd.Series(actual.year).value_counts().sort_index(),
    })
    table.index.name = "year"
    return table
