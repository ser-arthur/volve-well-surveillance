"""Build the trust table and write it to output/trust.parquet.

Run from the repo root with `python -m surveillance`.
"""

from __future__ import annotations

from pathlib import Path

from surveillance import trust

OUTPUT = Path(__file__).resolve().parents[1] / "output" / "trust.parquet"


def main() -> None:
    table = trust.build()
    OUTPUT.parent.mkdir(exist_ok=True)
    table.to_parquet(OUTPUT, index=False)
    print(f"{len(table):,} readings written to {OUTPUT}")
    print(trust.summary(table).to_string())


if __name__ == "__main__":
    main()
