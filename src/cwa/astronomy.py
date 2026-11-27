"""Sunrise, sunset, moonrise and moonset for each county."""

from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any, cast, overload

from ._astronomy_data import MoonDay, SunDay
from ._domain_select import CountyInput
from .locations import County

__all__ = [
    "MoonDay",
    "SunDay",
    "moon",
    "sun",
]


@overload
def sun(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    county: CountyInput, *, date: date | None = None
) -> SunDay: ...
@overload
def sun(
    county: Sequence[CountyInput], *, date: date | None = None
) -> Mapping[County, SunDay]: ...
def sun(
    county: CountyInput | Sequence[CountyInput], *, date: date | None = None
) -> SunDay | Mapping[County, SunDay]:
    """Return sunrise, transit and sunset for a county on a date.

    Examples:
        ```python
        from cwa import astronomy

        result = astronomy.sun("臺北市")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.astronomy.sun
        return cast(SunDay | Mapping[County, SunDay], fetch(county, date=date))


@overload
def moon(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    county: CountyInput, *, date: date | None = None
) -> MoonDay: ...
@overload
def moon(
    county: Sequence[CountyInput], *, date: date | None = None
) -> Mapping[County, MoonDay]: ...
def moon(
    county: CountyInput | Sequence[CountyInput], *, date: date | None = None
) -> MoonDay | Mapping[County, MoonDay]:
    """Return moonrise, transit and moonset for a county on a date.

    Examples:
        ```python
        from cwa import astronomy

        result = astronomy.moon("臺北市")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.astronomy.moon
        return cast(MoonDay | Mapping[County, MoonDay], fetch(county, date=date))
