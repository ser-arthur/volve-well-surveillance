"""What each well was doing on each day.

Each well gets one entry per calendar day from its first row to its last, so a
date the sheet leaves out becomes an explicit "no_row" entry. Each entry gets:

- hours_state: no_row, blank, zero, partial or full;
- flow: production, injection or none, from the volumes booked that day;
- role: producer or injector, from the operator's FLOW_KIND column, carried
  across days with no row;
- context: one of CONTEXTS.

The context describes the well. Whether a reading taken that day can be used is
a separate question, answered in `surveillance.trust`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from surveillance.data import PRODUCED, VOLUMES

HOURS_STATES = ("no_row", "blank", "zero", "partial", "full")
FLOWS = ("production", "injection", "none")
ROLES = {"production": "producer", "injection": "injector"}

FLOWING = "flowing"
FLOWING_PART = "flowing_part"
INJECTING = "injecting"
INJECTING_PART = "injecting_part"
SHUT_IN = "shut_in"
BEFORE_START = "before_start"
EMPTY_ROW = "empty_row"
NO_ROW = "no_row"
CONTEXTS = (FLOWING, FLOWING_PART, INJECTING, INJECTING_PART, SHUT_IN, BEFORE_START, EMPTY_ROW, NO_ROW)

FULL_DAY_HOURS = 23.5
SPRING_CHANGE_FULL_DAY_HOURS = 22.5


def is_spring_clock_change(dates: pd.Series) -> pd.Series:
    """The last Sunday of March, when the clocks go forward and the day has 23 hours."""
    return (dates.dt.month == 3) & (dates.dt.day_of_week == 6) & (dates.dt.day >= 25)


def is_autumn_clock_change(dates: pd.Series) -> pd.Series:
    """The last Sunday of October, when the clocks go back and the day has 25 hours."""
    return (dates.dt.month == 10) & (dates.dt.day_of_week == 6) & (dates.dt.day >= 25)


def expand_calendar(daily: pd.DataFrame) -> pd.DataFrame:
    frames = []
    for well, rows in daily.groupby("well", sort=True):
        rows = rows.set_index("date")
        span = pd.date_range(rows.index.min(), rows.index.max(), freq="D", name="date")
        full = rows.reindex(span)
        full["well"] = well
        full["has_row"] = full.index.isin(rows.index)
        frames.append(full.reset_index())
    return pd.concat(frames, ignore_index=True)


def hours_state(days: pd.DataFrame) -> pd.Series:
    full_day = np.where(is_spring_clock_change(days["date"]), SPRING_CHANGE_FULL_DAY_HOURS, FULL_DAY_HOURS)
    state = np.select(
        [~days["has_row"], days["hours"].isna(), days["hours"] == 0, days["hours"] >= full_day],
        ["no_row", "blank", "zero", "full"],
        default="partial",
    )
    return pd.Series(state, index=days.index)


def flow(days: pd.DataFrame) -> pd.Series:
    produced = (days[PRODUCED].fillna(0) > 0).any(axis=1)
    injected = days["wi"].fillna(0) > 0
    return pd.Series(np.select([produced, injected], ["production", "injection"], default="none"), index=days.index)


def role(days: pd.DataFrame) -> pd.Series:
    """The operator's role for the well on each day; days with no row take the role of the day before."""
    found = days["flow_kind"].map(ROLES)
    return found.groupby(days["well"]).transform(lambda s: s.ffill().bfill())


def first_volume_day(days: pd.DataFrame) -> pd.Series:
    """Each well's first day with any volume produced or injected."""
    booked = days[(days[VOLUMES].fillna(0) > 0).any(axis=1)]
    return booked.groupby("well")["date"].min()


def context(days: pd.DataFrame) -> pd.Series:
    """One context per well-day.

    When hours and volumes disagree, the well counts as on stream for part of the
    day: a volume booked against zero hours means it flowed, and hours with no
    volume booked mean it was open. Both cases are flagged by rule R9.
    """
    started = days["date"] >= days["well"].map(first_volume_day(days))
    on_stream = days["hours"].fillna(0) > 0
    producer = days["role"] == "producer"
    conditions = [
        ~days["has_row"],
        ~started,
        (days["flow"] == "production") & (days["hours_state"] == "full"),
        days["flow"] == "production",
        (days["flow"] == "injection") & (days["hours_state"] == "full"),
        days["flow"] == "injection",
        on_stream & producer,
        on_stream,
        days["hours_state"] == "zero",
    ]
    choices = [NO_ROW, BEFORE_START, FLOWING, FLOWING_PART, INJECTING, INJECTING_PART, FLOWING_PART, INJECTING_PART]
    choices.append(SHUT_IN)
    return pd.Series(np.select(conditions, choices, default=EMPTY_ROW), index=days.index)


def classify(daily: pd.DataFrame) -> pd.DataFrame:
    days = expand_calendar(daily)
    days["hours_state"] = hours_state(days)
    days["flow"] = flow(days)
    days["role"] = role(days)
    days["context"] = context(days)
    return days
