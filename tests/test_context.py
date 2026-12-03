import pandas as pd

from surveillance import context


def rows(days):
    return days[days["has_row"]]


def test_calendar_has_one_entry_per_well_and_day_and_keeps_every_row(daily, days):
    assert len(days) == 15862
    assert not days.duplicated(["well", "date"]).any()
    assert len(rows(days)) == len(daily)


def test_every_well_day_has_one_known_context(days):
    assert set(days["context"]) <= set(context.CONTEXTS)
    assert days["role"].notna().all()


def test_context_counts_by_well(days):
    counts = pd.crosstab(days["well"], days["context"]).to_dict("index")
    assert counts["F-12"] == {
        "before_start": 0,
        "empty_row": 0,
        "flowing": 2511,
        "flowing_part": 328,
        "injecting": 0,
        "injecting_part": 0,
        "no_row": 85,
        "shut_in": 217,
    }
    assert counts["F-4"] == {
        "before_start": 235,
        "empty_row": 20,
        "flowing": 0,
        "flowing_part": 0,
        "injecting": 2391,
        "injecting_part": 457,
        "no_row": 53,
        "shut_in": 224,
    }
    assert counts["F-5"]["flowing"] + counts["F-5"]["flowing_part"] == 129


def test_no_rows_are_the_dates_the_sheet_leaves_out(days):
    missing = days[days["context"] == context.NO_ROW]
    assert missing["well"].value_counts().to_dict() == {"F-12": 85, "F-14": 85, "F-4": 53, "F-11": 3, "F-15 D": 2}


def test_shut_in_days_have_zero_hours_and_no_volume(days):
    shut = days[days["context"] == context.SHUT_IN]
    assert (shut["hours"] == 0).all()
    assert (shut[["oil", "gas", "water", "wi"]].fillna(0) == 0).all().all()


def test_full_flowing_days_have_a_full_day_on_stream(days):
    full = days[days["context"] == context.FLOWING]
    assert (full["hours"] >= 22.5).all()
    assert (full["flow"] == "production").all()


def test_f14_starts_on_13_july_2008_after_151_days_of_rows(days):
    f14 = days[days["well"] == "F-14"]
    before = f14[f14["context"] == context.BEFORE_START]
    assert len(before) == 151
    assert before["date"].max() == pd.Timestamp("2008-07-12")


def test_hours_without_volume_count_as_part_days_on_stream(days):
    open_no_volume = rows(days)[(rows(days)["hours"] > 0) & (rows(days)["flow"] == "none")]
    assert open_no_volume["context"].value_counts().to_dict() == {
        context.FLOWING_PART: 11,
        context.INJECTING_PART: 4,
        context.BEFORE_START: 1,
    }
    before = open_no_volume[open_no_volume["context"] == context.BEFORE_START]
    assert [(r.well, str(r.date.date())) for r in before.itertuples()] == [("F-1 C", "2014-04-21")]


def test_f5_produces_from_11_april_2016(days):
    f5 = rows(days)[rows(days)["well"] == "F-5"]
    assert f5.loc[f5["role"] == "producer", "date"].min() == pd.Timestamp("2016-04-11")
    assert (f5.loc[f5["oil"] > 0, "role"] == "producer").all()


def test_25_hour_days_are_the_last_sundays_of_october(days):
    long_days = rows(days)[rows(days)["hours"] > 24]
    assert len(long_days) == 20
    assert context.is_autumn_clock_change(long_days["date"]).all()
