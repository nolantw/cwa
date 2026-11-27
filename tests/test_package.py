import os
from importlib.metadata import metadata
from importlib.resources import files
from importlib.util import find_spec

import pytest


def test_typed_distribution() -> None:
    assert metadata("cwa")["Requires-Python"] == ">=3.13"
    assert files("cwa").joinpath("py.typed").is_file()


@pytest.mark.skipif(
    "CWA_TEST_EXTRAS" not in os.environ,
    reason="Set CWA_TEST_EXTRAS to the installed extras to check them.",
)
def test_installed_extras_match_the_tested_configuration() -> None:
    expected = set(filter(None, os.environ["CWA_TEST_EXTRAS"].split(",")))
    modules = {
        "arrow": {"narwhals", "pyarrow"},
        "fast": {"pyproj"},
        "geo": {"shapely"},
        "pandas": {"narwhals", "pandas", "pyarrow"},
        "polars": {"narwhals", "polars"},
    }
    required: set[str] = set()
    for extra in expected:
        required |= modules[extra]
    installed = {
        name for name in set[str]().union(*modules.values()) if find_spec(name)
    }
    assert installed == required
