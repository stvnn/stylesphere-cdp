import pytest

from stylesphere_gen.config import load_config
from stylesphere_gen.generate import generate


@pytest.fixture(scope="session")
def small():
    """600 people: large enough for rate checks, fast enough for CI."""
    cfg = load_config("ci", customers=600)
    tables, report = generate(cfg)
    return cfg, tables, report
