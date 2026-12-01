import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "app"))


@pytest.fixture(scope="session")
def p():
    from aquatwin.params import load_params
    return load_params()


@pytest.fixture(scope="session")
def work():
    return Path(tempfile.mkdtemp(prefix="aquatwin_test_"))
