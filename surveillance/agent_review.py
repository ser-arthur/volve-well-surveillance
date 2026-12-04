"""The blind review by AI agents: their batches, their answers and how far they agree.

Each review agent is a fresh instance with no access to this project. It reads
one batch file: the brief in review/reviewer_brief.md, then a set of items written
out as text. An item shows exactly what the review page shows: the reading to
judge, the well's daily readings for a week either side, that channel for 30
days either side, and the same channel on the other wells. Nothing in a batch
says whether a rule flagged an item.

Run from the repo root, with SAMPLE in place of the first sample when given:

    python -m surveillance.agent_review batches DIR [SAMPLE]           writes the batch files to DIR
    python -m surveillance.agent_review collect DIR OUT.csv [SAMPLE]   collects the answers from DIR
    python -m surveillance.agent_review agree A.csv B.csv              how far two agents agree
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

from surveillance import review, trust

BRIEF_PATH = review.ROOT / "review" / "reviewer_brief.md"
BATCH_SIZE = 20
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _value(value: float | None, decimals: int | None = None) -> str:
    if value is None:
        return ""
    if decimals is None:
        return f"{value:.6f}".rstrip("0").rstrip(".")
    return f"{value:.{decimals}f}"


def _date(text: str) -> str:
    day = pd.Timestamp(text)
    return f"{text} {WEEKDAYS[day.weekday()]}"


def item_text(item: dict, channels: dict, order: list[str]) -> str:
    """One item as text, with the reading to judge at full precision."""
    target = item["channel"]
    info = channels[target]
    middle = len(item["dates"]) // 2
    shown = [c for c in order if c == target or any(v is not None for v in item["rows"][c])]
    head = ["Date", *(f"{channels[c]['label']} ({channels[c]['unit']})" for c in shown)]
    lines = [
        f"## Item {item['item']}",
        "",
        f"Well {item['well']}, {item['role']}. Reading to judge: {info['label'].lower()} ({info['unit']}) "
        f"on {_date(item['date'])}, value {_value(item['rows'][target][middle]) or 'blank'}.",
        "",
        "Daily readings, a week either side. The day to judge is marked >. "
        f"{info['label']} is given in full; other readings are rounded.",
        "",
        "| " + " | ".join(head) + " |",
        "|" + "---|" * len(head),
    ]
    for i, date in enumerate(item["dates"]):
        mark = "> " if i == middle else ""
        note = " (no row)" if item["no_row"][i] else ""
        cells = [_value(item["rows"][c][i], None if c == target else channels[c]["decimals"]) for c in shown]
        lines.append(f"| {mark}{_date(date)}{note} | " + " | ".join(cells) + " |")
    series = "; ".join(f"{d} {_value(v) or 'blank'}" for d, v in zip(item["chart_dates"], item["chart"]))
    lines += ["", f"{info['label']} ({info['unit']}), 30 days either side: {series}", ""]
    if item["others"]:
        others = "; ".join(
            f"{o['well']}: day before {_value(o['before']) or 'blank'}, day {_value(o['value']) or 'blank'}"
            for o in item["others"]
        )
        lines.append(f"{info['label']} on the other wells: {others}")
    else:
        lines.append(f"No other well reports {info['label'].lower()} on these days.")
    return "\n".join(lines) + "\n"


def batches(payload: dict, size: int = BATCH_SIZE) -> list[tuple[str, str]]:
    """The batch files, as (name, text). Each batch of `size` items is split into two
    files of half that, so each file is short enough to read in one go. The first
    file of each batch starts with the brief."""
    brief = BRIEF_PATH.read_text(encoding="utf-8")
    items = payload["items"]
    half = size // 2
    out = []
    for n, start in enumerate(range(0, len(items), size), start=1):
        chunk = items[start : start + size]
        for part, piece in zip("ab", (chunk[:half], chunk[half:])):
            if not piece:
                continue
            body = "\n".join(item_text(i, payload["channels"], payload["order"]) for i in piece)
            title = f"# Items {piece[0]['item']} to {piece[-1]['item']}\n\n"
            text = f"{brief}\n{title}{body}" if part == "a" else f"{title}{body}"
            out.append((f"batch_{n:02d}{part}.md", text))
    return out


def parse(text: str) -> pd.DataFrame:
    """The labels in an agent's answer: one JSON object per line, other lines ignored."""
    rows = []
    for line in text.splitlines():
        line = line.strip().rstrip(",")
        if not re.match(r"^\{.*\}$", line):
            continue
        answer = json.loads(line)
        rows.append({"item": answer["item"], "label": answer["label"], "note": answer.get("note", "")})
    return pd.DataFrame(rows, columns=["item", "label", "note"])


def collect(folder: Path, sample: pd.DataFrame) -> pd.DataFrame:
    """Every answer file in `folder`, checked against the sample: each item once, with a known label."""
    labels = pd.concat([parse(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.txt"))])
    if labels["item"].duplicated().any():
        raise ValueError(f"Items answered twice: {sorted(labels.loc[labels['item'].duplicated(), 'item'])}")
    missing = sorted(set(sample["item"]) - set(labels["item"]))
    if missing:
        raise ValueError(f"Items not answered: {missing}")
    unknown = set(labels["label"]) - set(review.LABELS)
    if unknown:
        raise ValueError(f"Unknown labels: {sorted(unknown)}")
    return sample[["item", "well", "date", "channel"]].merge(labels, on="item", how="left")


def agreement(a: pd.Series, b: pd.Series) -> dict:
    """Share of items given the same label, and Cohen's kappa, which discounts agreement by chance."""
    both = pd.DataFrame({"a": a.to_numpy(), "b": b.to_numpy()}).dropna()
    observed = float((both["a"] == both["b"]).mean())
    labels = sorted(set(both["a"]) | set(both["b"]))
    pa = both["a"].value_counts(normalize=True).reindex(labels, fill_value=0)
    pb = both["b"].value_counts(normalize=True).reindex(labels, fill_value=0)
    chance = float((pa * pb).sum())
    kappa = (observed - chance) / (1 - chance) if chance < 1 else 1.0
    return {"items": len(both), "same_label": observed, "kappa": kappa}


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else argv
    if args[:1] == ["batches"] and len(args) in (2, 3):
        folder = Path(args[1])
        folder.mkdir(parents=True, exist_ok=True)
        sample = review.read_sample(Path(args[2])) if len(args) == 3 else review.read_sample()
        payload = review.page_data(sample, trust.build())
        files = batches(payload)
        for name, text in files:
            (folder / name).write_text(text, encoding="utf-8")
        print(f"{len(files)} files written to {folder}")
    elif args[:1] == ["collect"] and len(args) in (3, 4):
        sample = review.read_sample(Path(args[3])) if len(args) == 4 else review.read_sample()
        labels = collect(Path(args[1]), sample)
        labels.to_csv(args[2], index=False, date_format="%Y-%m-%d")
        print(f"{len(labels)} labels written to {args[2]}")
    elif args[:1] == ["agree"] and len(args) == 3:
        a, b = pd.read_csv(args[1]), pd.read_csv(args[2])
        merged = a.merge(b, on="item", suffixes=("_a", "_b"))
        print(agreement(merged["label_a"], merged["label_b"]))
        print(pd.crosstab(merged["label_a"], merged["label_b"]))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
