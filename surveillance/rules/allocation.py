"""Rule R12: gas booked to a well with a field-wide ratio.

On days a producer's gas-oil ratio equals another producer's to within MATCH,
both wells' gas was booked from one ratio applied to each well's oil, so it
says nothing about either well on its own. Its gas, and the gas-oil ratio
calculated from it, are marked as allocated: usable in field totals, and only
an estimate for the well itself.
"""

from __future__ import annotations

import pandas as pd

from surveillance.rules import collect, finding_rows

MATCH = 1e-4


def shared_ratio(days: pd.DataFrame) -> pd.Series:
    producing = (days["role"] == "producer") & (days["oil"] > 0) & (days["gas"] > 0)
    gor = (days["gas"] / days["oil"]).where(producing)
    shared = pd.Series(False, index=days.index)
    for _, ratios in gor.dropna().groupby(days.loc[gor.notna(), "date"]):
        if len(ratios) < 2:
            continue
        values = ratios.to_numpy()
        close = abs(values[:, None] / values[None, :] - 1) < MATCH
        matched = close.sum(axis=1) > 1
        shared.loc[ratios.index[matched]] = True
    return shared


def findings(days: pd.DataFrame) -> pd.DataFrame:
    shared = shared_ratio(days)
    return collect([finding_rows(days, shared, ["gas", "gor"], "allocated_gas")])
