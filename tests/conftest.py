import json
from pathlib import Path

import pytest

from coreguard.session import local_spark

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def spark():
    session = local_spark()
    session.sparkContext.setLogLevel("ERROR")
    yield session
    session.stop()


@pytest.fixture(scope="session")
def config():
    return json.loads((ROOT / "configuration" / "rules.json").read_text(encoding="utf-8"))
