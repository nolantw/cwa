# pyright: reportPrivateUsage=false
import sys
from collections.abc import Iterator
from importlib.util import find_spec

import pytest
from hypothesis import given
from hypothesis import strategies as st

from cwa import Coordinates, _geo

_TAIPEI_101 = Coordinates(latitude=25.034, longitude=121.5645)
_KAOHSIUNG = Coordinates(latitude=22.6, longitude=120.3)
_coordinates = st.builds(
    Coordinates,
    latitude=st.floats(-90, 90),
    longitude=st.floats(-180, 180),
)


@pytest.fixture
def default_backend(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setitem(sys.modules, "pyproj", None)
    _geo._inverse.cache_clear()
    yield
    _geo._inverse.cache_clear()


@pytest.mark.usefixtures("default_backend")
def test_geographiclib_without_pyproj() -> None:
    assert _geo._inverse() is _geo._geographiclib
    assert _geo.distances(_TAIPEI_101, (_TAIPEI_101, _KAOHSIUNG)) == (
        0.0,
        pytest.approx(298.78147880897595, rel=1e-12),  # pyright: ignore[reportUnknownMemberType]
    )


@pytest.mark.skipif(find_spec("pyproj") is None, reason="Needs cwa[fast].")
@given(_coordinates, _coordinates)
def test_backends_agree(origin: Coordinates, target: Coordinates) -> None:
    _geo._inverse.cache_clear()
    fast = _geo._inverse()
    assert fast is not _geo._geographiclib
    (expected,) = _geo._geographiclib(origin, (target,))
    (actual,) = fast(origin, (target,))
    assert actual == pytest.approx(expected, abs=1e-6)  # pyright: ignore[reportUnknownMemberType]
