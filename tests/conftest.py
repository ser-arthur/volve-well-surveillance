import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from surveillance import context, data, trust  # noqa: E402


@pytest.fixture(scope="session")
def daily():
    return data.load_daily()


@pytest.fixture(scope="session")
def days(daily):
    return context.classify(daily)


@pytest.fixture(scope="session")
def table(daily):
    return trust.build(daily)
