"""Rule R13: a downhole gauge that comes back from an outage reading differently.

After each spell of downhole dropouts or part-day outages, the downhole minus
wellhead pressure is compared over up to DAYS full flowing days on each side
of the spell, within REACH of it, on days the gauge was working. Days whose
choke is more than CHOKE_STEADY from their side's median, or whose oil rate is
more than RATE_STEADY from it, are left out, and each side needs MIN_DAYS
left. If the difference moved by more than STEP while the choke stayed within
CHOKE_STEADY and the oil rate within RATE_STEADY, the downhole readings on the
days after are flagged: the well was producing the same way, so the gauge
itself moved.

Shut-in days aren't compared. Work from surface can change the wellhead
pressure of a shut-in well by tens of bar, and some wells keep building
pressure for weeks, so a step there says nothing about the gauge.
"""

from __future__ import annotations

import pandas as pd

from surveillance.context import FLOWING
from surveillance.rules import collect, finding_rows, gauge

DAYS = 7
MIN_DAYS = 3
REACH = pd.Timedelta(days=30)
STEP = 5.0
CHOKE_STEADY = 2.0
RATE_STEADY = 0.10


def _steady(side: pd.DataFrame) -> pd.DataFrame:
    """The days on one side of a spell that produced like the rest of that side."""
    rate = side["oil"] * 24 / side["hours"]
    choke_ok = (side["choke"] - side["choke"].median()).abs() <= CHOKE_STEADY
    rate_ok = (rate / rate.median() - 1).abs() <= RATE_STEADY if rate.median() > 0 else rate == 0
    return side[choke_ok & rate_ok]


def shifted(days: pd.DataFrame, found: dict[str, pd.Series] | None = None) -> pd.Series:
    found = gauge.masks(days) if found is None else found
    outage = (found["dropout"] | found["part_day_outage"]) & ~found["commissioning"]
    comparable = found["working"] & (days["context"] == FLOWING) & (days["whp"] > 0) & (days["hours"] > 0)
    flagged = pd.Series(False, index=days.index)

    for _, rows in days.sort_values(["well", "date"]).groupby("well", sort=False):
        out = outage.loc[rows.index]
        if not out.any():
            continue
        spell = (out != out.shift()).cumsum()
        for _, spell_rows in rows[out].groupby(spell[out]):
            start, end = spell_rows["date"].min(), spell_rows["date"].max()
            ok = rows[comparable.loc[rows.index]]
            before = _steady(ok[(ok["date"] < start) & (ok["date"] >= start - REACH)].tail(DAYS))
            after = _steady(ok[(ok["date"] > end) & (ok["date"] <= end + REACH)].head(DAYS))
            if len(before) < MIN_DAYS or len(after) < MIN_DAYS:
                continue
            step = (after["dhp"] - after["whp"]).median() - (before["dhp"] - before["whp"]).median()
            choke = after["choke"].median() - before["choke"].median()
            rate_before = (before["oil"] * 24 / before["hours"]).median()
            rate = (after["oil"] * 24 / after["hours"]).median() / rate_before - 1 if rate_before > 0 else 1.0
            if abs(step) > STEP and abs(choke) <= CHOKE_STEADY and abs(rate) <= RATE_STEADY:
                flagged.loc[after.index] = True
    return flagged


def findings(days: pd.DataFrame) -> pd.DataFrame:
    return collect([finding_rows(days, shifted(days), "dhp", "level_shift")])
