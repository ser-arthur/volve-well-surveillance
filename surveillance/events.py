"""The events layer: well events taken from the drilling reports, applied to the readings.

The rules use the production file alone. This layer adds what the crew recorded
and the file can't show: when a well's Christmas tree was installed or lifted,
when its downhole gauge was connected or its cable cut, when its tubing hanger
was pulled, and a day it flowed with no hours booked. Each event in
events/well_events.csv cites its report, the time and the crew's words.

An event changes whole days only. The day it happened mixes readings from
before and after it, so that day is left to the rules, except for flow with no
hours booked, which is about that day alone.

The layer is optional: `trust.build(events=True)` applies it, and the reasons
it adds carry their own codes, E1 to E4, so its effect can be reported apart
from the rules. `python -m surveillance.events` builds the table both ways and
prints how the rules alone labelled the readings the events cover, and which
labels the events change.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from surveillance.rules import collect, finding_rows

EVENTS_PATH = Path(__file__).resolve().parents[1] / "events" / "well_events.csv"

# What each kind of event means for the readings: the reason it adds, the
# channels it covers, and whether it covers the days before or after it.
EFFECTS = {
    "tree_installed": ("no_tree", ["whp", "wht"], "before"),
    "tree_lifted": ("no_tree", ["whp", "wht"], "after"),
    "gauge_connected": ("no_gauge", ["dhp", "dht"], "before"),
    "gauge_cable_cut": ("no_gauge", ["dhp", "dht"], "after"),
    "tubing_hanger_pulled": ("annulus_opened", ["annulus"], "after"),
    "unbooked_flow": ("flow_not_booked", ["hours"], "on"),
}
EVENT_REASONS = frozenset(reason for reason, _, _ in EFFECTS.values())


def read(path: Path = EVENTS_PATH) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["date"], dtype={"time": str})


def findings(days: pd.DataFrame, events: pd.DataFrame | None = None) -> pd.DataFrame:
    """One finding per reading each event covers."""
    events = read() if events is None else events
    frames = []
    for event in events.itertuples():
        reason, channels, side = EFFECTS[event.event]
        same_well = days["well"] == event.well
        when = {
            "before": days["date"] < event.date,
            "after": days["date"] > event.date,
            "on": days["date"] == event.date,
        }
        frames.append(finding_rows(days, same_well & when[side], channels, reason))
    return collect(frames)


def event_reason(reasons: str) -> str | None:
    """The events layer's reason among a reading's reasons, if it has one."""
    return next((code for code in reasons.split(",") if code in EVENT_REASONS), None)


def comparison(rules_only: pd.DataFrame, with_events: pd.DataFrame) -> pd.DataFrame:
    """The readings with a value that the events cover, labelled by the rules alone and with the events."""
    keys = ["well", "date", "channel"]
    covered = with_events.assign(event=with_events["reasons"].map(event_reason))
    covered = covered[covered["event"].notna() & covered["value"].notna()]
    alone = rules_only.set_index(keys)["trust"].rename("rules_alone")
    out = covered.join(alone, on=keys).rename(columns={"trust": "with_events"})
    return out[[*keys, "value", "event", "rules_alone", "with_events"]].reset_index(drop=True)


def main() -> None:
    from surveillance import data, trust

    daily = data.load_daily()
    compared = comparison(trust.build(daily), trust.build(daily, events=True))
    print(f"{len(read())} events cover {len(compared):,} readings with a value.")
    print("\nHow the rules alone labelled them:")
    print(pd.crosstab(compared["event"], compared["rules_alone"]).to_string())
    changed = compared[compared["rules_alone"] != compared["with_events"]]
    print(f"\n{len(changed)} labels change with the events layer:")
    print(pd.crosstab(changed["rules_alone"], changed["with_events"]).to_string())
    left = compared[compared["rules_alone"] == "valid"]
    print(f"\n{len(left)} readings the rules alone leave valid:")
    print(left.groupby(["well", "channel", "event"])["date"].agg(["size", "min", "max"]).to_string())


if __name__ == "__main__":
    main()
