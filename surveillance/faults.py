"""Faults planted in clean stretches of real data, to measure what the rules catch.

A clean stretch is a run of at least STRETCH days on which a producer flowed all
day and every reading the rules look at was valid, or allocated gas. Faults of
one kind are planted at random places in clean stretches of a copy of the daily
sheet, at least SPACING days apart on any well and MARGIN days from the ends of
their stretch. The whole pipeline then runs on the copy.

A planted fault is caught when at least one of the readings it should get
flagged is no longer valid. A false flag is a reading in a clean stretch that the plant didn't
change, valid before and flagged after.

Kinds of fault, with the rule meant to catch each:

- held (R3): the gauge repeats one day's pressure and temperature for 3 to 6 days;
- dropout (R2): the gauge reads zero for a day;
- part_day (R4): pressure and temperature both at 30% to 90% of their real value;
- level_shift (R13): a one-day dropout, then the gauge reads 6 to 20 bar off for 10 days;
- water_spike (R10): 1,000 to 8,000 Sm³ of water added to one day;
- hours_zero (R9): a producing day booked with zero hours on stream;
- field_hold (R11): every producer's readings repeat the day before's for 1 or 2 days.

Run from the repo root with `python -m surveillance.faults`. The results go to
output/planted_faults.csv, output/planted_false_flags.csv and
output/planted_summary.csv.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from surveillance import data, trust
from surveillance.context import FLOWING

STRETCH = 30
MARGIN = 12
SPACING = 45
KINDS = ("held", "dropout", "part_day", "level_shift", "water_spike", "hours_zero", "field_hold")
INTENDED = {
    "held": "held_value",
    "dropout": "dropout",
    "part_day": "part_day_outage",
    "level_shift": "level_shift",
    "water_spike": "volume_against_instruments",
    "hours_zero": "volume_without_hours",
    "field_hold": "field_hold",
}
CHECKED = ["hours", "dhp", "dht", "whp", "wht", "choke", "oil", "gas", "water"]
USABLE = {trust.VALID, "allocated"}


@dataclass
class Plant:
    """One planted fault: `readings` are the ones it should get flagged, `changed` every reading it altered."""

    kind: str
    well: str
    date: pd.Timestamp
    detail: str
    readings: list[tuple[str, pd.Timestamp, str]]
    changed: list[tuple[str, pd.Timestamp, str]]


def clean_days(table: pd.DataFrame) -> pd.DataFrame:
    """Producer days that flowed all day with every checked reading usable, in runs of STRETCH or more."""
    checked = table[table["channel"].isin(CHECKED)]
    flagged = checked["reasons"].str.split(",").map(lambda r: bool(set(r) - {"", "allocated_gas"}))
    usable = checked["trust"].isin(USABLE) & ~flagged
    per_day = usable.groupby([checked["well"], checked["date"]]).all()
    context = checked.groupby(["well", "date"])["context"].first()
    role = checked.groupby(["well", "date"])["role"].first()
    ok = (per_day & (context == FLOWING) & (role == "producer")).rename("ok").reset_index()

    runs = []
    for well, rows in ok.groupby("well"):
        rows = rows.sort_values("date").reset_index(drop=True)
        run = (rows["ok"] != rows["ok"].shift()).cumsum()
        for _, part in rows[rows["ok"]].groupby(run[rows["ok"]]):
            if len(part) >= STRETCH:
                part = part.assign(stretch=f"{well}:{part['date'].min().date()}")
                part["position"] = range(len(part))
                part["remaining"] = len(part) - 1 - part["position"]
                runs.append(part)
    return pd.concat(runs, ignore_index=True)[["well", "date", "stretch", "position", "remaining"]]


def _sites(clean: pd.DataFrame, rng: np.random.Generator, count: int, after: int = MARGIN) -> pd.DataFrame:
    """Random plant days in clean stretches, SPACING days apart on each well."""
    candidates = clean[(clean["position"] >= MARGIN) & (clean["remaining"] >= after)]
    candidates = candidates.sample(frac=1.0, random_state=rng.integers(1 << 31)).reset_index(drop=True)
    chosen: list[pd.Series] = []
    taken: dict[str, list[pd.Timestamp]] = {}
    for _, site in candidates.iterrows():
        dates = taken.setdefault(site["well"], [])
        if all(abs((site["date"] - d).days) >= SPACING for d in dates):
            dates.append(site["date"])
            chosen.append(site)
            if len(chosen) == count:
                break
    return pd.DataFrame(chosen)


def _gauge(well: str, date: pd.Timestamp) -> list[tuple[str, pd.Timestamp, str]]:
    return [(well, date, "dhp"), (well, date, "dht")]


def _row(daily: pd.DataFrame, well: str, date: pd.Timestamp) -> pd.Index:
    return daily.index[(daily["well"] == well) & (daily["date"] == date)]


def plant(daily: pd.DataFrame, clean: pd.DataFrame, kind: str, rng: np.random.Generator, count: int):
    """A copy of the daily sheet with up to `count` faults of one kind planted in it."""
    planted = daily.copy()
    plants: list[Plant] = []
    day = pd.Timedelta(days=1)

    if kind == "field_hold":
        usable = clean[(clean["position"] >= MARGIN) & (clean["remaining"] >= MARGIN)]
        by_date = usable.groupby("date")["well"].nunique()
        usable = usable[usable["date"].isin(by_date[by_date >= 3].index)]
        options = sorted(usable["date"].unique())
        rng.shuffle(options)
        chosen: list[pd.Timestamp] = []
        for date in options:
            if all(abs((date - d).days) >= SPACING for d in chosen):
                chosen.append(date)
            if len(chosen) == count:
                break
        for date in chosen:
            length = int(rng.integers(1, 3))
            wells = sorted(usable.loc[usable["date"] == date, "well"].unique())
            readings = []
            for well in wells:
                source = _row(planted, well, date - day)
                for offset in range(length):
                    target = _row(planted, well, date + offset * day)
                    for channel in ("dhp", "dht", "whp", "wht"):
                        planted.loc[target, channel] = planted.loc[source, channel].to_numpy()
                        readings.append((well, date + offset * day, channel))
            plants.append(Plant(kind, ",".join(wells), date, f"{length} day(s)", readings, readings))
        return planted, plants

    after = 12 if kind == "level_shift" else MARGIN
    for _, site in _sites(clean, rng, count, after).iterrows():
        well, date = site["well"], site["date"]
        target = _row(planted, well, date)
        if kind == "held":
            length = int(rng.integers(3, 7))
            readings = []
            for offset in range(1, length + 1):
                row = _row(planted, well, date + offset * day)
                planted.loc[row, ["dhp", "dht"]] = planted.loc[target, ["dhp", "dht"]].to_numpy()
                readings.append((well, date + offset * day, "dhp"))
            changed = readings + [(w, d, "dht") for w, d, _ in readings]
            plants.append(Plant(kind, well, date, f"{length} days", readings, changed))
        elif kind == "dropout":
            planted.loc[target, ["dhp", "dht"]] = 0.0
            plants.append(Plant(kind, well, date, "", [(well, date, "dhp")], _gauge(well, date)))
        elif kind == "part_day":
            fraction = float(rng.uniform(0.3, 0.9))
            planted.loc[target, ["dhp", "dht"]] *= fraction
            plants.append(Plant(kind, well, date, f"{fraction:.2f}", [(well, date, "dhp")], _gauge(well, date)))
        elif kind == "level_shift":
            step = float(rng.uniform(6, 20)) * float(rng.choice([-1, 1]))
            planted.loc[target, ["dhp", "dht"]] = 0.0
            readings = []
            for offset in range(1, 11):
                row = _row(planted, well, date + offset * day)
                planted.loc[row, "dhp"] += step
                readings.append((well, date + offset * day, "dhp"))
            plants.append(Plant(kind, well, date, f"{step:+.1f} bar", readings, readings + _gauge(well, date)))
        elif kind == "water_spike":
            added = float(rng.uniform(1000, 8000))
            usual = float(planted.loc[target, "water"].iloc[0])
            planted.loc[target, "water"] += added
            spike = [(well, date, "water")]
            plants.append(Plant(kind, well, date, f"+{added:.0f} on {usual:.0f} Sm³", spike, spike))
        elif kind == "hours_zero":
            planted.loc[target, "hours"] = 0.0
            plants.append(Plant(kind, well, date, "", [(well, date, "hours")], [(well, date, "hours")]))
        else:
            raise KeyError(kind)
    return planted, plants


def score(baseline: pd.DataFrame, after: pd.DataFrame, plants: list[Plant], clean: pd.DataFrame) -> tuple:
    """Each plant's result, the false flags on clean readings the plants didn't change, and how many were examined."""
    keyed = after.set_index(["well", "date", "channel"])
    results = []
    changed = set()
    for p in plants:
        hits, intended = 0, False
        changed.update(p.changed)
        for well, date, channel in p.readings:
            row = keyed.loc[(well, date, channel)]
            if row["trust"] not in USABLE:
                hits += 1
            intended |= INTENDED[p.kind] in row["reasons"].split(",")
        results.append(
            {
                "kind": p.kind,
                "well": p.well,
                "date": p.date.date(),
                "detail": p.detail,
                "readings": len(p.readings),
                "readings_caught": hits,
                "caught": hits > 0,
                "by_intended_rule": intended,
            }
        )
    clean_keys = clean[["well", "date"]]
    before = baseline[baseline["channel"].isin(CHECKED)].merge(clean_keys, on=["well", "date"])
    now = after[after["channel"].isin(CHECKED)].merge(clean_keys, on=["well", "date"])
    merged = before.merge(now, on=["well", "date", "channel"], suffixes=("_before", "_after"))
    unchanged = pd.Series([(r.well, r.date, r.channel) not in changed for r in merged.itertuples()], index=merged.index)
    examined = merged[unchanged & merged["trust_before"].isin(USABLE)]
    newly = examined[~examined["trust_after"].isin(USABLE)]
    return pd.DataFrame(results), newly[["well", "date", "channel", "trust_after", "reasons_after"]], len(examined)


def wilson(caught: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """95% confidence interval for a proportion, which stays sensible for small samples."""
    if total == 0:
        return (float("nan"), float("nan"))
    p = caught / total
    centre = (p + z**2 / (2 * total)) / (1 + z**2 / total)
    half = z * np.sqrt(p * (1 - p) / total + z**2 / (4 * total**2)) / (1 + z**2 / total)
    return (max(0.0, centre - half), min(1.0, centre + half))


def run(rounds: int = 3, per_round: int = 40, seed: int = 2026, kinds=KINDS) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Plant every kind of fault `rounds` times and score the rules on each.

    Returns one row per plant, and one row per false flag. The number of clean
    readings examined for each kind is in the false flags' `attrs["examined"]`.
    """
    daily = data.load_daily()
    baseline = trust.build(daily)
    clean = clean_days(baseline)
    rng = np.random.default_rng(seed)
    results, false_flags, examined = [], [], {}
    for kind in kinds:
        for round_number in range(rounds):
            planted, plants = plant(daily, clean, kind, rng, per_round)
            outcome, newly, count = score(baseline, trust.build(planted), plants, clean)
            results.append(outcome.assign(round=round_number))
            false_flags.append(newly.assign(kind=kind, round=round_number))
            examined[kind] = examined.get(kind, 0) + count
    flags = pd.concat(false_flags, ignore_index=True)
    flags.attrs["examined"] = examined
    return pd.concat(results, ignore_index=True), flags


def summary(results: pd.DataFrame, false_flags: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for kind in results["kind"].unique():
        part = results[results["kind"] == kind]
        caught, total = int(part["caught"].sum()), len(part)
        low, high = wilson(caught, total)
        rows.append(
            {
                "kind": kind,
                "rule": INTENDED[kind],
                "planted": total,
                "caught": caught,
                "caught_pct": round(100 * caught / total, 1),
                "ci_low_pct": round(100 * low, 1),
                "ci_high_pct": round(100 * high, 1),
                "by_intended_rule": int(part["by_intended_rule"].sum()),
                "false_flags": int((false_flags["kind"] == kind).sum()),
                "clean_readings_examined": false_flags.attrs.get("examined", {}).get(kind, 0),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    """Run the planted faults and write the results to output/."""
    output = Path(__file__).resolve().parents[1] / "output"
    output.mkdir(exist_ok=True)
    results, false_flags = run()
    table = summary(results, false_flags)
    results.to_csv(output / "planted_faults.csv", index=False)
    false_flags.to_csv(output / "planted_false_flags.csv", index=False)
    table.to_csv(output / "planted_summary.csv", index=False)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
