from helpers import flagged, keys


def test_r9_a_large_volume_against_zero_hours_flags_the_hours(table):
    out = flagged(table, "hours", "volume_without_hours")
    assert keys(out) == [("F-11", "2015-01-17"), ("F-4", "2011-06-18")]


def test_r9_a_small_volume_against_zero_hours_flags_the_volume(table):
    wi = flagged(table, "wi", "volume_without_hours")
    assert wi["well"].value_counts().to_dict() == {"F-4": 17, "F-5": 13}
    for channel in ("gas", "water"):
        assert keys(flagged(table, channel, "volume_without_hours")) == [("F-12", "2011-12-26"), ("F-14", "2011-12-26")]
    assert flagged(table, "oil", "volume_without_hours").empty


def test_r9_hours_with_no_volume_flag_the_volumes_only_when_the_wellhead_warmed(table):
    producer = flagged(table, "oil", "hours_without_volume")
    assert keys(producer) == [
        ("F-12", "2011-12-13"),
        ("F-15 D", "2014-01-29"),
        ("F-15 D", "2014-01-31"),
        ("F-1 C", "2014-08-19"),
        ("F-1 C", "2014-11-24"),
        ("F-1 C", "2014-12-05"),
    ]
    for channel in ("gas", "water"):
        assert keys(flagged(table, channel, "hours_without_volume")) == keys(producer)
    assert flagged(table, "wi", "hours_without_volume").empty


def test_r9_a_well_opened_without_flowing_is_left_alone(table):
    oil = table[(table["channel"] == "oil") & (table["well"] == "F-14") & (table["date"] == "2012-09-15")].iloc[0]
    assert oil["context"] == "flowing_part"
    assert oil["reasons"] == ""


def test_r9_negative_volumes(table):
    out = flagged(table, "water", "negative_volume")
    assert sorted(keys(out)) == [
        ("F-12", "2008-04-23"),
        ("F-12", "2012-08-13"),
        ("F-14", "2009-03-03"),
        ("F-14", "2012-08-13"),
    ]
    for channel in ("oil", "gas", "wi"):
        assert flagged(table, channel, "negative_volume").empty
