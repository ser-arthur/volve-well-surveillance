from helpers import flagged, keys


def test_r9_volume_booked_against_zero_hours_flags_the_hours(table):
    out = flagged(table, "hours", "volume_without_hours")
    assert out["well"].value_counts().to_dict() == {"F-4": 18, "F-5": 13, "F-11": 1, "F-12": 1, "F-14": 1}
    f11 = out[out["well"] == "F-11"]
    assert keys(f11) == [("F-11", "2015-01-17")]


def test_r9_hours_with_no_volume_flag_the_volumes_for_the_role(table):
    producer = flagged(table, "oil", "hours_without_volume")
    assert producer["well"].value_counts().to_dict() == {"F-1 C": 8, "F-15 D": 2, "F-12": 1, "F-14": 1}
    for channel in ("gas", "water"):
        assert keys(flagged(table, channel, "hours_without_volume")) == keys(producer)
    injector = flagged(table, "wi", "hours_without_volume")
    assert injector["well"].value_counts().to_dict() == {"F-4": 2, "F-5": 2}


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
