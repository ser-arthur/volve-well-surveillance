import hashlib

import pandas as pd
import pytest

from surveillance import data

WELLS = ["F-1 C", "F-11", "F-12", "F-14", "F-15 D", "F-4", "F-5"]


def test_daily_sheet_has_15634_rows_across_seven_wells(daily):
    assert len(daily) == 15634
    assert sorted(daily["well"].unique()) == sorted(WELLS)
    assert sorted(data.WELLS) == sorted(WELLS)


def test_no_well_has_two_rows_on_one_date(daily):
    assert not daily.duplicated(["well", "date"]).any()


def test_every_reading_column_is_described(daily):
    readings = [c for c in daily.columns if c not in ("date", "well", "flow_kind")]
    assert readings == list(data.CHANNELS)
    assert len(data.CHANNELS) == 13


def test_field_totals_over_the_whole_record(daily):
    totals = daily[data.VOLUMES].sum()
    assert totals["oil"] == pytest.approx(10_037_000, rel=1e-3)
    assert totals["gas"] == pytest.approx(1_475_370_000, rel=1e-3)
    assert totals["water"] == pytest.approx(15_319_000, rel=1e-3)
    assert totals["wi"] == pytest.approx(30_330_000, rel=1e-3)


@pytest.mark.parametrize(
    "month, column, expected",
    [("2012-08", "oil", 21_688), ("2012-09", "oil", 2_669), ("2012-08", "wi", 124_146), ("2012-09", "wi", 14_092)],
)
def test_figures_match_statoils_2012_annual_report_for_volve(daily, month, column, expected):
    total = daily.loc[daily["date"].dt.to_period("M") == pd.Period(month), column].sum()
    assert total == pytest.approx(expected, abs=5)


def test_the_data_file_is_equinors_original():
    digest = hashlib.sha256(data.DATA_PATH.read_bytes()).hexdigest()
    assert digest == "514d4e38763e09be7fbad12313429909b9799b1a6ec999bf5f36e0df1b6c9cae"
