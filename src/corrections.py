"""Correction of the one-hour timing shift in the Energy-Charts load series.

In two blocks (January–August 2023 and all of 2025), the Swiss load series runs
one hour early: every feature of the daily profile – morning rise, lunch dip,
evening peak – appears one hour before its position in all other months. Solar
generation is not affected. The functions here measure the shift day by day
and move the load of the two blocks one hour later.
"""

import numpy as np
import pandas as pd

from src import config, features


def daily_shift_score(frame: pd.DataFrame, reference_years: tuple[int, ...] = (2021, 2022)) -> pd.Series:
    """Per local day: does the load profile match the reference better one hour later?

    The reference is the mean load profile of ``reference_years`` for the same
    month and day type (working day or weekend/holiday). The score is the
    correlation with the reference after moving the day one hour later minus
    the correlation without moving it, both on the hours 01–23. A score above 0
    means the day looks one hour early. Clock-change days (23 or 25 hours) are skipped.
    """
    data = features.add_calendar(frame[["timestamp", "load"]])
    data["date"] = data["timestamp"].dt.tz_localize(None).dt.normalize()
    in_reference = data["timestamp"].dt.year.isin(reference_years)
    reference = data[in_reference].groupby(["month", "is_offday", "hour"])["load"].mean()

    scores = {}
    for date, day in data.groupby("date"):
        if len(day) != 24:
            continue
        profile = day["load"].to_numpy()
        target = reference.loc[(day["month"].iloc[0], day["is_offday"].iloc[0])].to_numpy()
        as_is = np.corrcoef(profile[1:], target[1:])[0, 1]
        one_hour_later = np.corrcoef(profile[:-1], target[1:])[0, 1]
        scores[date] = one_hour_later - as_is
    return pd.Series(scores, name="shift_score").rename_axis("date")


def monthly_shift_share(scores: pd.Series) -> pd.DataFrame:
    """Share of days per year and month whose load profile looks one hour early."""
    early = scores > 0
    return early.groupby([early.index.year, early.index.month]).mean().unstack().rename_axis(
        index="Year", columns="Month")


def align_load(frame: pd.DataFrame, blocks=config.LOAD_SHIFT_BLOCKS) -> tuple[pd.DataFrame, pd.Series]:
    """Move the load of each block one hour later.

    Inside a block, the corrected load of hour *t* is the raw value stamped
    *t − 1 h*. The first hour of a block has no value of its own (the hour before
    belongs to the unshifted series) and is interpolated linearly. The last raw
    value of a block describes the first hour after the block, which already has
    a value, and is dropped. Rows must be consecutive hours.

    Returns the corrected frame and a boolean mask of the interpolated hours.
    """
    out = frame.copy()
    previous = out["load"].shift(1)
    interpolated = pd.Series(False, index=out.index)
    for start, end in blocks:
        inside = out["timestamp"].ge(start) & out["timestamp"].lt(end)
        out.loc[inside, "load"] = previous[inside]
        first = out.index[inside][0]
        out.loc[first, "load"] = np.nan
        interpolated[first] = True
    out["load"] = out["load"].interpolate(limit=1, limit_area="inside")
    if out["load"].isna().any():
        raise ValueError("A shifted block must not start in the first hour of the data.")
    return out, interpolated
