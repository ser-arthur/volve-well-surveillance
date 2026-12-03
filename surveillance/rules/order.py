"""Rule R7: readings that break physical order.

- Downhole pressure is above wellhead pressure in any well, by the weight of the
  fluid between them. A downhole reading below the wellhead's is flagged on the
  downhole channel, since part-day gauge outages are what produce it here.
- Downhole temperature is above wellhead temperature: temperature rises with
  depth, and fluid cools on its way up. Flagged on the downhole channel.
- A choke opening is between 0 and 100%.
- A day has 24 hours on stream at most, or 25 on the autumn clock change.
"""

from __future__ import annotations

import pandas as pd

from surveillance.context import is_autumn_clock_change
from surveillance.rules import collect, finding_rows


def findings(days: pd.DataFrame) -> pd.DataFrame:
    both_pressures = (days["dhp"] > 0) & (days["whp"] > 0)
    both_temperatures = (days["dht"] > 0) & (days["wht"] > 0)
    longest_day = is_autumn_clock_change(days["date"]).map({True: 25.0, False: 24.0})
    return collect(
        [
            finding_rows(days, both_pressures & (days["dhp"] < days["whp"]), "dhp", "pressure_order"),
            finding_rows(days, both_temperatures & (days["dht"] < days["wht"]), "dht", "temperature_order"),
            finding_rows(days, (days["choke"] < 0) | (days["choke"] > 100), "choke", "choke_range"),
            finding_rows(days, days["hours"] > longest_day, "hours", "hours_range"),
        ]
    )
