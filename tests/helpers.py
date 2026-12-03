"""Helpers shared by the tests."""


def flagged(table, channel, reason):
    """Readings on `channel` that carry `reason`."""
    rows = table[table["channel"] == channel]
    return rows[rows["reasons"].str.split(",").map(lambda r: reason in r)]


def keys(rows):
    return [(r.well, str(r.date.date())) for r in rows.itertuples()]
