"""Rule R9: volumes against hours on stream.

- A volume booked on a day with zero hours on stream. A volume under
  SMALL_SHARE of the well's usual full day is a trace, such as leak-by, and the
  volume itself is flagged. A larger volume shows the well flowed, so the hours
  are flagged.
- Hours on stream with no volume booked. A well can be opened without flowing,
  so the volumes for the well's role are flagged only when the wellhead
  temperature reached at least WARM_SHARE of the well's usual flowing
  temperature, showing that fluid came up. The injectors have no wellhead
  readings in the file, so for them the check can't tell and stays silent.
- A negative volume is flagged on its own channel.
"""

from __future__ import annotations

import pandas as pd

from surveillance.context import FLOWING, INJECTING
from surveillance.data import PRODUCED, VOLUMES
from surveillance.rules import collect, finding_rows

SMALL_SHARE = 0.1
WARM_SHARE = 0.5


def _usual(days: pd.DataFrame, column: str) -> pd.Series:
    """Each day's well median of `column` over its full days in its role, with a value above zero."""
    full = days["context"].isin([FLOWING, INJECTING]) & (days[column] > 0)
    medians = days[full].groupby(["well", "role"])[column].median()
    keys = pd.MultiIndex.from_frame(days[["well", "role"]])
    return pd.Series(medians.reindex(keys).to_numpy(), index=days.index)


def findings(days: pd.DataFrame) -> pd.DataFrame:
    zero_hours = days["hours"] == 0
    booked = days[VOLUMES].fillna(0) > 0
    small = pd.DataFrame({c: booked[c] & (days[c] < SMALL_SHARE * _usual(days, c)) for c in VOLUMES})
    any_booked = zero_hours & booked.any(axis=1)
    all_small = (booked == small).all(axis=1)

    frames = [finding_rows(days, any_booked & ~all_small, "hours", "volume_without_hours")]
    frames += [finding_rows(days, any_booked & all_small & small[c], c, "volume_without_hours") for c in VOLUMES]

    hours_without_volume = (days["hours"] > 0) & (days["flow"] == "none")
    warm = days["wht"] >= WARM_SHARE * _usual(days, "wht")
    producer = days["role"] == "producer"
    frames.append(finding_rows(days, hours_without_volume & producer & warm, PRODUCED, "hours_without_volume"))

    frames += [finding_rows(days, days[c] < 0, c, "negative_volume") for c in VOLUMES]
    return collect(frames)
