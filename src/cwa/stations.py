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
    """Look up one or more stations by ID."""
    from ._client import CWA

    with CWA() as client:
        if isinstance(station, str):
            return client.stations.get(station)
        return client.stations.get(station)


def list(*, county: County | None = None) -> tuple[Station, ...]:
    """List stations, optionally within one county."""
    from ._client import CWA

    with CWA() as client:
        return client.stations.list(county=county)


def nearest(
    location: PointInput, *, limit: int = 1, max_distance_km: float | None = None
) -> tuple[NearbyStation, ...]:
    """Find stations closest to a township or coordinate."""
    from ._client import CWA

    with CWA() as client:
        return client.stations.nearest(
            location, limit=limit, max_distance_km=max_distance_km
        )
