"""Climate statistics, normals and station history."""

from collections.abc import Mapping, Sequence
from typing import Any, cast, overload

from ._climate_data import (
    ClimateNormals,
    ClimateStation,
    DailyClimate,
    DailyRainfall,
    DailyTemperature,
    HourlyClimate,
    MonthlyNormal,
    MonthlyRainfall,
    OzoneSeries,
    OzoneValue,
    RainfallRecord,
    StationHistory,
)
from ._domain_select import StationKind

__all__ = [
    "ClimateNormals",
    "ClimateStation",
    "DailyClimate",
    "DailyRainfall",
    "DailyTemperature",
    "HourlyClimate",
    "MonthlyNormal",
    "MonthlyRainfall",
    "OzoneSeries",
    "OzoneValue",
    "RainfallRecord",
    "StationHistory",
    "StationKind",
    "daily",
    "normals",
    "ozone",
    "rainfall",
    "stations",
]


@overload
def daily(station: None = None) -> tuple[DailyClimate, ...]: ...
@overload
def daily(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    station: str,
) -> DailyClimate: ...
@overload
def daily(station: Sequence[str]) -> Mapping[str, DailyClimate]: ...
def daily(
    station: str | Sequence[str] | None = None,
) -> DailyClimate | Mapping[str, DailyClimate] | tuple[DailyClimate, ...]:
    """Return hourly records and daily temperatures from the past day.

    Examples:
        ```python
        from cwa import climate

        result = climate.daily("466920")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.climate.daily
        return cast(
            DailyClimate | Mapping[str, DailyClimate] | tuple[DailyClimate, ...],
            fetch(station),
        )


@overload
def rainfall(station: None = None) -> tuple[RainfallRecord, ...]: ...
@overload
def rainfall(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    station: str,
) -> RainfallRecord: ...
@overload
def rainfall(station: Sequence[str]) -> Mapping[str, RainfallRecord]: ...
def rainfall(
    station: str | Sequence[str] | None = None,
) -> RainfallRecord | Mapping[str, RainfallRecord] | tuple[RainfallRecord, ...]:
    """Return this year's daily and monthly precipitation.

    Examples:
        ```python
        from cwa import climate

        result = climate.rainfall("466920")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.climate.rainfall
        return cast(
            RainfallRecord | Mapping[str, RainfallRecord] | tuple[RainfallRecord, ...],
            fetch(station),
        )


@overload
def normals(station: None = None) -> tuple[ClimateNormals, ...]: ...
@overload
def normals(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    station: str,
) -> ClimateNormals: ...
@overload
def normals(station: Sequence[str]) -> Mapping[str, ClimateNormals]: ...
def normals(
    station: str | Sequence[str] | None = None,
) -> ClimateNormals | Mapping[str, ClimateNormals] | tuple[ClimateNormals, ...]:
    """Return monthly climate normals.

    Examples:
        ```python
        from cwa import climate

        result = climate.normals("466920")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.climate.normals
        return cast(
            ClimateNormals | Mapping[str, ClimateNormals] | tuple[ClimateNormals, ...],
            fetch(station),
        )


@overload
def stations(
    station: None = None, *, kind: StationKind = "staffed"
) -> tuple[StationHistory, ...]: ...
@overload
def stations(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    station: str, *, kind: StationKind = "staffed"
) -> StationHistory: ...
@overload
def stations(
    station: Sequence[str], *, kind: StationKind = "staffed"
) -> Mapping[str, StationHistory]: ...
def stations(
    station: str | Sequence[str] | None = None, *, kind: StationKind = "staffed"
) -> StationHistory | Mapping[str, StationHistory] | tuple[StationHistory, ...]:
    """Return current and past stations with their history.

    Examples:
        ```python
        from cwa import climate

        result = climate.stations()
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.climate.stations
        return cast(
            StationHistory | Mapping[str, StationHistory] | tuple[StationHistory, ...],
            fetch(station, kind=kind),
        )


def ozone() -> tuple[OzoneSeries, ...]:
    """Return total ozone series measured at Taipei, in Dobson units.

    Examples:
        ```python
        from cwa import climate

        series = climate.ozone()
        ```
    """
    from ._client import CWA

    with CWA() as client:
        return client.climate.ozone()
