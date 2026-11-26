from typing import assert_type

import pytest
from hypothesis import given
from hypothesis import strategies as st

from cwa import (
    AmbiguousLocationError,
    Coordinates,
    County,
    Township,
    UnknownLocationError,
)


def test_typed_names_match_local_names() -> None:
    xinyi = assert_type(Township.TAIPEI.XINYI, Township)
    assert Township.parse(" 台北市信義區 ") is xinyi
    assert Township.parse("左營") is Township.KAOHSIUNG.ZUOYING
    assert xinyi.full_name == "臺北市信義區"
    assert xinyi.county is County.TAIPEI
    assert County.parse("台北") is County.TAIPEI
    assert xinyi.code == "63000020"
    point = xinyi.coordinates
    assert point is not None
    assert 24.98 < point.latitude < 25.08
    assert 121.51 < point.longitude < 121.63
    assert hash(xinyi) == hash(Township(xinyi.code, xinyi.name, County.TAIPEI))


def test_ambiguous_and_unknown_names() -> None:
    with pytest.raises(AmbiguousLocationError) as error:
        Township.parse("信義區")
    assert error.value.candidates == ("基隆市信義區", "臺北市信義區")
    with pytest.raises(UnknownLocationError):
        Township.parse("臺北市")
    with pytest.raises(AmbiguousLocationError):
        County.parse("新竹")


def test_catalog_coverage_and_order() -> None:
    assert len(County) == 22
    assert sum(len(county.townships) for county in County) == 368
    assert County.KINMEN.code == "09020"
    assert len({item.code for county in County for item in county.townships}) == 368
    for county in County:
        codes = tuple(item.code for item in county.townships)
        assert codes == tuple(sorted(codes))
        assert all(code.startswith(county.code) for code in codes)
        for item in county.townships:
            assert item.coordinates is not None
            assert Township.parse(item.full_name) is item


@given(st.floats(), st.floats())
def test_coordinate_ranges(latitude: float, longitude: float) -> None:
    if -90 <= latitude <= 90 and -180 <= longitude <= 180:
        assert (
            Coordinates(latitude=latitude, longitude=longitude).longitude == longitude
        )
    else:
        with pytest.raises(ValueError):
            Coordinates(latitude=latitude, longitude=longitude)
