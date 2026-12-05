import json
import re

import pandas as pd
import pytest

from surveillance import data, events, trust, viewer
from surveillance.rules import REASONS


@pytest.fixture(scope="module")
def tables(daily, table):
    return table, trust.build(daily, events=True)


@pytest.fixture(scope="module")
def payload(tables):
    return viewer.payload(*tables)


def test_every_well_day_and_reading_is_in_the_page(payload, table):
    assert [w["name"] for w in payload["wells"]] == data.WELLS
    for well in payload["wells"]:
        rows = table[table["well"] == well["name"]]
        assert well["days"] == rows["date"].nunique() == len(well["context"])
        for name, channel in well["channels"].items():
            assert len(channel["v"]) == len(channel["t"]) == len(channel["r"]) == well["days"], name
        shown = sum(sum(v is not None for v in c["v"]) for c in well["channels"].values())
        assert shown == rows["value"].notna().sum()


def test_the_page_carries_each_readings_trust_and_reasons(payload, table):
    well = next(w for w in payload["wells"] if w["name"] == "F-12")
    start = pd.Timestamp(well["start"])
    for date, channel in [("2010-10-12", "dhp"), ("2011-01-01", "dp_tubing"), ("2009-03-16", "gas")]:
        day = (pd.Timestamp(date) - start).days
        row = table.set_index(["well", "date", "channel"]).loc[("F-12", pd.Timestamp(date), channel)]
        shown = well["channels"][channel]
        assert payload["trust"][int(shown["t"][day])] == row["trust"]
        assert payload["reason_sets"][shown["r"][day]] == row["reasons"]


def test_the_field_summary_matches_the_table(payload, table):
    with_value = table[table["value"].notna()]
    assert payload["readings"] == len(with_value) == 149866
    assert payload["summary"] == with_value["trust"].value_counts().to_dict()


def test_every_reason_on_the_page_is_explained(payload):
    codes = {c for r in payload["reason_sets"] if r for c in r.split(",")}
    assert codes <= set(payload["reasons"]) == set(REASONS)
    assert {r["rule"] for r in payload["reasons"].values()} <= set(payload["rules"])


def test_the_events_layer_changes_on_the_page_match_the_comparison(payload, tables):
    rules_only, with_events = tables
    differs = (rules_only["trust"] != with_events["trust"]) | (rules_only["reasons"] != with_events["reasons"])
    assert sum(len(w["events_diff"]) for w in payload["wells"]) == differs.sum()
    assert len(payload["events"]) == len(events.read())


def test_each_example_opens_a_reading_in_its_well(payload):
    wells = {w["name"]: w for w in payload["wells"]}
    for example in payload["examples"]:
        well = wells[example["well"]]
        assert example["channel"] in well["channels"]
        start = pd.Timestamp(well["start"])
        days = [(pd.Timestamp(example[k]) - start).days for k in ("start", "date", "end")]
        assert 0 <= days[0] <= days[1] <= days[2] < well["days"], example["title"]


def test_the_page_holds_its_data(tables):
    html = viewer.page(*tables)
    found = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.DOTALL)
    assert found and "__DATA__" not in html
    assert json.loads(found.group(1))["readings"] == 149866
