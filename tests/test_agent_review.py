import re

import pandas as pd
import pytest

from surveillance import agent_review, review, trust
from surveillance.rules import REASONS


@pytest.fixture(scope="module")
def files(table):
    return agent_review.batches(review.page_data(review.read_sample(), table))


def test_the_batches_hold_every_item_once(files):
    items = [i for _, text in files for i in re.findall(r"^## Item (V\d{3})$", text, re.MULTILINE)]
    assert len(files) == 20
    assert items == [f"V{i:03d}" for i in range(1, 201)]


def test_each_batch_starts_with_the_brief(files):
    brief = agent_review.BRIEF_PATH.read_text(encoding="utf-8")
    firsts = [text for name, text in files if name.endswith("a.md")]
    seconds = [text for name, text in files if name.endswith("b.md")]
    assert len(firsts) == len(seconds) == 10
    assert all(text.startswith(brief) for text in firsts)
    assert not any(brief in text for text in seconds)


def test_the_batches_say_nothing_about_the_rules(files):
    words = [*REASONS, *trust.TRUST[1:], *(g.name for g in review.GROUPS), review.NO_FLAG]
    for _, text in files:
        items = text.split("# Items ", 1)[1]
        assert [w for w in words if w in items] == []
        assert not re.search(r"\bR\d{1,2}\b", items)
        assert "flag" not in items.lower()


def test_an_item_shows_the_reading_to_judge_in_full(table):
    payload = review.page_data(review.read_sample(), table)
    item = payload["items"][0]
    text = agent_review.item_text(item, payload["channels"], payload["order"])
    middle = len(item["dates"]) // 2
    value = agent_review._value(item["rows"][item["channel"]][middle])
    assert f"value {value}." in text
    assert sum(line.startswith("| > ") for line in text.splitlines()) == 1
    assert text.count("; ") >= 60


def test_parse_reads_one_label_per_json_line():
    answer = (
        'Here you go\n{"item": "V001", "label": "normal", "note": "Steady."},\n{"item": "V002", "label": "cant_tell"}\n'
    )
    labels = agent_review.parse(answer)
    assert labels.to_dict("records") == [
        {"item": "V001", "label": "normal", "note": "Steady."},
        {"item": "V002", "label": "cant_tell", "note": ""},
    ]


def test_collect_refuses_gaps_repeats_and_unknown_labels(tmp_path):
    sample = review.read_sample()
    good = "\n".join(f'{{"item": "{i}", "label": "normal", "note": ""}}' for i in sample["item"])
    (tmp_path / "a.txt").write_text(good)
    assert len(agent_review.collect(tmp_path, sample)) == 200
    (tmp_path / "a.txt").write_text(good.replace('"V007", "label": "normal"', '"V007", "label": "fault"'))
    with pytest.raises(ValueError, match="Unknown labels"):
        agent_review.collect(tmp_path, sample)
    (tmp_path / "a.txt").write_text("\n".join(good.splitlines()[1:]))
    with pytest.raises(ValueError, match="not answered"):
        agent_review.collect(tmp_path, sample)
    (tmp_path / "a.txt").write_text(good)
    (tmp_path / "b.txt").write_text(good.splitlines()[0])
    with pytest.raises(ValueError, match="answered twice"):
        agent_review.collect(tmp_path, sample)


def test_agreement_and_kappa():
    a = pd.Series(["x", "x", "y", "y"])
    assert agent_review.agreement(a, a) == {"items": 4, "same_label": 1.0, "kappa": 1.0}
    b = pd.Series(["x", "y", "x", "y"])
    result = agent_review.agreement(a, b)
    assert result["same_label"] == 0.5
    assert result["kappa"] == pytest.approx(0.0)
