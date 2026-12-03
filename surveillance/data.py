"""Read the daily sheet of the Volve production workbook.

Every row is kept, including rows with zero or blank hours on stream. Columns
get short names, and each reading is described in `CHANNELS`: what it is, its
unit, and what kind of value it is, since the rules treat a measurement, a
setting, a calculated value and a booked volume differently.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "oilwell_production_data.xlsx"
DAILY_SHEET = "Daily Production Data"

COLUMNS = {
    "DATEPRD": "date",
    "NPD_WELL_BORE_NAME": "well",
    "ON_STREAM_HRS": "hours",
    "AVG_DOWNHOLE_PRESSURE": "dhp",
    "AVG_DOWNHOLE_TEMPERATURE": "dht",
    "AVG_DP_TUBING": "dp_tubing",
    "AVG_ANNULUS_PRESS": "annulus",
    "AVG_CHOKE_SIZE_P": "choke",
    "AVG_WHP_P": "whp",
    "AVG_WHT_P": "wht",
    "DP_CHOKE_SIZE": "dp_choke",
    "BORE_OIL_VOL": "oil",
    "BORE_GAS_VOL": "gas",
    "BORE_WAT_VOL": "water",
    "BORE_WI_VOL": "wi",
    "FLOW_KIND": "flow_kind",
}

MEASURED = "measured"
SETTING = "setting"
CALCULATED = "calculated"
VOLUME = "volume"
TIME = "time"


@dataclass(frozen=True)
class Channel:
    name: str
    label: str
    unit: str
    kind: str


CHANNELS = {
    c.name: c
    for c in (
        Channel("hours", "Hours on stream", "h", TIME),
        Channel("dhp", "Downhole pressure", "bar", MEASURED),
        Channel("dht", "Downhole temperature", "°C", MEASURED),
        Channel("dp_tubing", "Tubing pressure drop", "bar", CALCULATED),
        Channel("annulus", "Annulus pressure", "bar", MEASURED),
        Channel("choke", "Choke opening", "%", SETTING),
        Channel("whp", "Wellhead pressure", "bar", MEASURED),
        Channel("wht", "Wellhead temperature", "°C", MEASURED),
        Channel("dp_choke", "Choke pressure drop", "bar", MEASURED),
        Channel("oil", "Oil", "Sm³", VOLUME),
        Channel("gas", "Gas", "Sm³", VOLUME),
        Channel("water", "Water", "Sm³", VOLUME),
        Channel("wi", "Water injected", "Sm³", VOLUME),
    )
}

PRODUCED = ["oil", "gas", "water"]
VOLUMES = [*PRODUCED, "wi"]

# The producers in the order they started, then F-5, which injected before it produced, then the injector F-4.
WELLS = ["F-12", "F-14", "F-11", "F-15 D", "F-1 C", "F-5", "F-4"]


def short_name(npd_name: str) -> str:
    """Drop the licence prefix: '15/9-F-1 C' becomes 'F-1 C'."""
    return npd_name.removeprefix("15/9-").strip()


def load_daily(path: Path | str = DATA_PATH) -> pd.DataFrame:
    sheet = pd.read_excel(path, sheet_name=DAILY_SHEET)
    df = sheet[list(COLUMNS)].rename(columns=COLUMNS)
    df["date"] = pd.to_datetime(df["date"])
    df["well"] = df["well"].map(short_name)
    return df.sort_values(["well", "date"]).reset_index(drop=True)
