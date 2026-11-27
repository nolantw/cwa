"""Tide forecasts and sea observations from buoys and tide stations."""

from collections.abc import Mapping, Sequence
from typing import Any, cast, overload

from ._domain_select import SeaPeriod
from ._marine_data import (
    SeaCurrent,
    SeaObservation,
    SeaStation,
    Tide,
    TideDay,
    TideForecast,
)
from .locations import Township, TownshipInput

__all__ = [
    "SeaCurrent",
    "SeaObservation",
    "SeaPeriod",
    "SeaStation",
    "Tide",
    "TideDay",
    "TideForecast",
    "sea",
    "tides",
]


@overload
def tides(location: None = None) -> tuple[TideForecast, ...]: ...
@overload
def tides(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    location: TownshipInput,
) -> TideForecast: ...
@overload
def tides(
    location: Sequence[TownshipInput],
) -> Mapping[str | Township, TideForecast]: ...
def tides(
    location: TownshipInput | Sequence[TownshipInput] | None = None,
) -> TideForecast | Mapping[str | Township, TideForecast] | tuple[TideForecast, ...]:
    """Return one-month tide forecasts for townships or coastal points.

    Examples:
        ```python
        from cwa import marine

        result = marine.tides("花蓮縣吉安鄉")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.marine.tides
        return cast(
            TideForecast
            | Mapping[str | Township, TideForecast]
            | tuple[TideForecast, ...],
            fetch(location),
        )


@overload
def sea(station: None = None, *, days: SeaPeriod = 2) -> tuple[SeaStation, ...]: ...
@overload
def sea(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    station: str, *, days: SeaPeriod = 2
) -> SeaStation: ...
@overload
def sea(station: Sequence[str], *, days: SeaPeriod = 2) -> Mapping[str, SeaStation]: ...
def sea(
    station: str | Sequence[str] | None = None, *, days: SeaPeriod = 2
) -> SeaStation | Mapping[str, SeaStation] | tuple[SeaStation, ...]:
    """Return buoy and tide station observations from the past days.

    Examples:
        ```python
        from cwa import marine

        result = marine.sea("46694A")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.marine.sea
        return cast(
            SeaStation | Mapping[str, SeaStation] | tuple[SeaStation, ...],
            fetch(station, days=days),
        )
