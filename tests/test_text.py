import re
from pathlib import Path

import pytest
from copy_standard import check

from surveillance.rules import REASONS

ROOT = Path(__file__).resolve().parents[1]


CREW_QUOTE = re.compile(r'(`[^`]+\.xml`: )"[^"]*"')


def prose(path: Path) -> list[str]:
    """Our own text in a document: code blocks, and the crew's words quoted from a report, are left out."""
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.DOTALL)
    text = CREW_QUOTE.sub(r"\1", text)
    pieces = []
    for line in text.splitlines():
        line = line.strip()
        if not line or set(line) <= set("|-: "):
            continue
        cells = line.strip("|").split("|") if line.startswith("|") else [line]
        pieces += [c.strip() for c in cells if c.strip()]
    return pieces


DOCS = [
    ROOT / "README.md",
    ROOT / "docs" / "rules.md",
    ROOT / "docs" / "how-it-works.md",
    ROOT / "review" / "reviewer_brief.md",
]
TEXT = [piece for path in DOCS for piece in prose(path)] + [r.text for r in REASONS.values()]


@pytest.mark.parametrize("sentence", TEXT, ids=lambda s: s[:30])
def test_copy_standard(sentence):
    check(sentence)


def test_the_text_was_found():
    assert len(TEXT) > 100


def test_no_em_dash_anywhere():
    files = [*ROOT.glob("*.md"), *ROOT.glob("docs/*.md"), *ROOT.glob("surveillance/**/*.py"), *ROOT.glob("tests/*.py")]
    assert len(files) > 15
    assert all(chr(0x2014) not in f.read_text(encoding="utf-8") for f in files)
