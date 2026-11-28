"""Find stations in the CWA hourly weather feed."""

from collections.abc import Mapping, Sequence
from typing import overload

from ._geo import PointInput
from ._observation_data import NearbyStation, Station
from .locations import County

__all__ = ["NearbyStation", "Station", "get", "list", "nearest"]


@overload
def get(station: str) -> Station: ...  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
@overload
def get(station: Sequence[str]) -> Mapping[str, Station]: ...
def get(station: str | Sequence[str]) -> Station | Mapping[str, Station]:
    """Look up one or more stations by ID.

    Args:
        station: One station ID or a sequence of station IDs.

    Returns:
        The station or a mapping keyed by station ID.

    Raises:
        NotFoundError: The requested station ID is unknown.
        BatchError: At least one station in the sequence could not be retrieved.

    Examples:
        ```python
        import cwa

        stations = cwa.stations.list()
        if stations:
            station = cwa.stations.get(stations[0].id)
        ```
    """
    from ._client import CWA

    with CWA() as client:
        if isinstance(station, str):
            return client.stations.get(station)
        return client.stations.get(station)


def list(*, county: County | None = None) -> tuple[Station, ...]:
    """List stations, optionally within one county.

    Args:
        county: Restrict the result to this county or municipality.

    Returns:
        Stations in the requested area, or all stations if county is omitted.

    Examples:
        ```python
        import cwa

        stations = cwa.stations.list(county=cwa.County.TAIPEI)
        ```
    """
    from ._client import CWA

    with CWA() as client:
        return client.stations.list(county=county)


def nearest(
    location: PointInput, *, limit: int = 1, max_distance_km: float | None = None
) -> tuple[NearbyStation, ...]:
    """Find stations closest to a township or coordinate.

    Args:
        location: A township name, Township, or Coordinates.
        limit: Maximum number of stations to return.
        max_distance_km: Maximum distance in kilometres, or None for no limit.

    Returns:
        Nearby stations with distances, or an empty tuple if none qualify.

    Raises:
        ValueError: The limit must be positive and the distance nonnegative.
        UnknownLocationError: The township name could not be resolved.

    Examples:
        ```python
        import cwa

        stations = cwa.stations.nearest("臺北市信義區", limit=3)
        ```
    """
    from ._client import CWA

    with CWA() as client:
        return client.stations.nearest(
            location, limit=limit, max_distance_km=max_distance_km
        )
