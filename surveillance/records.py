"""Read the Volve daily drilling reports and line them up with the trust table.

The reports are Equinor's WITSML daily drilling reports for the seven wells,
one file per wellbore and day, kept unchanged in data/drilling_reports/. Only
the reports that fall inside a well's record in the production file are kept.
Each covers one local calendar day, from midnight to midnight, and its file is
named for the day after. The crew wrote them at the time, independently of the
production file, so they are evidence about what happened to a well. They are
not an input to the rules.

The reports file the work on F-11 under F-11 B, the wellbore drilled from its
slot in 2013; the production file books that well as F-11.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

from surveillance.context import FLOWING, FLOWING_PART, INJECTING, INJECTING_PART, SHUT_IN

REPORTS_PATH = Path(__file__).resolve().parents[1] / "data" / "drilling_reports"
RECORDS_PATH = Path(__file__).resolve().parents[1] / "review" / "well_records.csv"
REPORT_DAYS_PATH = Path(__file__).resolve().parents[1] / "review" / "report_days.csv"
NS = "{http://www.witsml.org/schemas/1series}"
WELLBORES = {
    "NO 15/9-F-1 C": "F-1 C",
    "NO 15/9-F-11 B": "F-11",
    "NO 15/9-F-12": "F-12",
    "NO 15/9-F-14": "F-14",
    "NO 15/9-F-15 D": "F-15 D",
    "NO 15/9-F-4": "F-4",
    "NO 15/9-F-5": "F-5",
}
ON_STREAM = [FLOWING, FLOWING_PART, INJECTING, INJECTING_PART]
FLOW_WORDS = re.compile(
    r"bean(?:ed)? up|flowed|flowing|produc(?:ed|ing) (?:the )?well|open(?:ed)? (?:up )?(?:the )?well to|routed|"
    r"handed .* (?:back )?to production|started (?:up|injection)|inject",
    re.IGNORECASE,
)


def _text(node: ET.Element | None, tag: str) -> str | None:
    found = None if node is None else node.find(f"{NS}{tag}")
    return None if found is None or found.text is None else found.text.strip()


def read(folder: Path = REPORTS_PATH) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One row per report, and one per timed activity in it, with local times."""
    reports, activities = [], []
    for path in sorted(folder.glob("*.xml")):
        report = ET.parse(path).getroot().find(f"{NS}drillReport")
        well = WELLBORES[_text(report, "nameWellbore")]
        date = pd.Timestamp(_text(report, "dTimStart")[:10])
        summary = _text(report.find(f"{NS}statusInfo"), "sum24Hr")
        reports.append({"report": path.name, "well": well, "date": date, "summary": summary})
        for activity in report.findall(f"{NS}activity"):
            activities.append(
                {
                    "report": path.name,
                    "well": well,
                    "date": date,
                    "start": _text(activity, "dTimStart")[11:16],
                    "end": _text(activity, "dTimEnd")[11:16],
                    "comments": _text(activity, "comments") or "",
                }
            )
    return pd.DataFrame(reports), pd.DataFrame(activities)


def report_days(table: pd.DataFrame, reports: pd.DataFrame, activities: pd.DataFrame) -> pd.DataFrame:
    """Each report with the day's context and hours, and whether its activities mention flow."""
    days = table[table["channel"] == "hours"].set_index(["well", "date"])[["context", "value"]]
    out = reports.join(days.rename(columns={"value": "hours"}), on=["well", "date"])
    mentions = activities[activities["comments"].str.contains(FLOW_WORDS)].groupby(["well", "date"]).size()
    out["mentions_flow"] = [(w, d) in mentions.index for w, d in zip(out["well"], out["date"])]
    return out


def read_records(path: Path = RECORDS_PATH) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["date"], keep_default_na=False)


def read_report_days(path: Path = REPORT_DAYS_PATH) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["date"], keep_default_na=False)


def main() -> None:
    from surveillance import trust

    reports, activities = read()
    days = report_days(trust.build(), reports, activities)
    checked = days[days["context"].isin([*ON_STREAM, SHUT_IN])]
    print(f"{len(reports)} reports, {len(activities)} activities, {len(checked)} on days on stream or shut in")
    print(days["context"].value_counts().to_string())


if __name__ == "__main__":
    main()
