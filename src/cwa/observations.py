"""Retrieve current station weather observations."""

from collections.abc import Mapping, Sequence
from datetime import timedelta
from typing import Any, cast, overload

from ._geo import Point, PointInput
from ._observation_data import (
    DEFAULT_AGE,
    DEFAULT_DISTANCE_KM,
    DirectionKind,
    LocatedObservation,
    Observation,
    ObservedPrecipitation,
    ObservedWind,
    Station,
    WindDirection,
)
from ._rainfall_data import DailyUV, RainfallObservation
from ._station_resource import StationInput
from .locations import Coordinates, Township

__all__ = [
    "DailyUV",
    "DirectionKind",
    "LocatedObservation",
    "Observation",
    "ObservedPrecipitation",
    "ObservedWind",
    "RainfallObservation",
    "WindDirection",
    "latest",
    "nearest",
    "rainfall",
    "staffed",
    "uv",
]


@overload
def latest(station: StationInput) -> Observation | None: ...  # type: ignore[overload-overlap]
@overload
def latest(station: Sequence[StationInput]) -> Mapping[str, Observation | None]: ...
def latest(
    station: StationInput | Sequence[StationInput],
) -> Observation | Mapping[str, Observation | None] | None:
    """Get the latest observation for one or more stations."""
    from ._client import CWA

    with CWA() as client:
        if isinstance(station, (str, Station)):
            return client.observations.latest(station)
        return client.observations.latest(station)


@overload
def nearest(  # type: ignore[overload-overlap]
    location: PointInput,
    *,
    max_distance_km: float | None = DEFAULT_DISTANCE_KM,
    max_age: timedelta | None = DEFAULT_AGE,
) -> LocatedObservation | None: ...
@overload
def nearest(
    location: Sequence[PointInput],
    *,
    max_distance_km: float | None = DEFAULT_DISTANCE_KM,
    max_age: timedelta | None = DEFAULT_AGE,
) -> Mapping[Point, LocatedObservation | None]: ...
def nearest(
    location: PointInput | Sequence[PointInput],
    *,
    max_distance_km: float | None = DEFAULT_DISTANCE_KM,
    max_age: timedelta | None = DEFAULT_AGE,
) -> LocatedObservation | Mapping[Point, LocatedObservation | None] | None:
    """Get observations from the nearest eligible stations.

    Args:
        location: Township name, township, coordinates, or a sequence.
        max_distance_km: Maximum distance in kilometres. None removes the distance limit.
        max_age: Maximum age of a reading. None removes the age limit.

    Returns:
        A station reading with distance, or None if no station qualifies. A batch maps locations to readings.

    Raises:
        ValueError: A distance or age limit is invalid.

    Examples:
        ```python
        from cwa import observations

        result = observations.nearest("臺北市信義區")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        if isinstance(location, (str, Township, Coordinates)):
            return client.observations.nearest(
                location, max_distance_km=max_distance_km, max_age=max_age
            )
        return client.observations.nearest(
            location, max_distance_km=max_distance_km, max_age=max_age
        )


@overload
def rainfall(station: None = None) -> tuple[RainfallObservation, ...]: ...
@overload
def rainfall(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    station: str,
) -> RainfallObservation: ...
@overload
def rainfall(station: Sequence[str]) -> Mapping[str, RainfallObservation]: ...
def rainfall(
    station: str | Sequence[str] | None = None,
) -> (
    RainfallObservation
    | Mapping[str, RainfallObservation]
    | tuple[RainfallObservation, ...]
):
    """Return the latest rain gauge accumulations.

    Examples:
        ```python
        from cwa import observations

        result = observations.rainfall("C0A9C0")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.observations.rainfall
        return cast(
            RainfallObservation
            | Mapping[str, RainfallObservation]
            | tuple[RainfallObservation, ...],
            fetch(station),
        )


@overload
def uv(station: None = None) -> tuple[DailyUV, ...]: ...
@overload
def uv(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    station: str,
) -> DailyUV: ...
@overload
def uv(station: Sequence[str]) -> Mapping[str, DailyUV]: ...
def uv(
    station: str | Sequence[str] | None = None,
) -> DailyUV | Mapping[str, DailyUV] | tuple[DailyUV, ...]:
    """Return today's maximum UV index at each station.

    Examples:
        ```python
        from cwa import observations

        result = observations.uv("466920")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.observations.uv
        return cast(
            DailyUV | Mapping[str, DailyUV] | tuple[DailyUV, ...], fetch(station)
        )


@overload
def staffed(station: None = None) -> tuple[Observation, ...]: ...
@overload
def staffed(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    station: str,
) -> Observation: ...
@overload
def staffed(station: Sequence[str]) -> Mapping[str, Observation]: ...
def staffed(
    station: str | Sequence[str] | None = None,
) -> Observation | Mapping[str, Observation] | tuple[Observation, ...]:
    """Return the latest observations from staffed stations.

    Examples:
        ```python
        from cwa import observations

        result = observations.staffed("466920")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.observations.staffed
        return cast(
            Observation | Mapping[str, Observation] | tuple[Observation, ...],
            fetch(station),
        )
