"""Rule R9: volumes against hours on stream.

- A volume booked on a day with zero hours on stream: the hours are flagged,
  since the volume shows the well was on stream.
- Hours on stream with no volume booked: the volumes for the well's role are
  flagged (oil, gas and water for a producer, water injected for an injector).
- A negative volume is flagged on its own channel.
"""

from __future__ import annotations

import pandas as pd

from surveillance.data import PRODUCED, VOLUMES
from surveillance.rules import collect, finding_rows


def findings(days: pd.DataFrame) -> pd.DataFrame:
    booked = (days[VOLUMES].fillna(0) != 0).any(axis=1)
    volume_without_hours = (days["hours"] == 0) & booked
    hours_without_volume = (days["hours"] > 0) & (days["flow"] == "none")
    producer = days["role"] == "producer"
    frames = [
        finding_rows(days, volume_without_hours, "hours", "volume_without_hours"),
        finding_rows(days, hours_without_volume & producer, PRODUCED, "hours_without_volume"),
        finding_rows(days, hours_without_volume & ~producer, "wi", "hours_without_volume"),
    ]
    frames += [finding_rows(days, days[c] < 0, c, "negative_volume") for c in VOLUMES]
    return collect(frames)
