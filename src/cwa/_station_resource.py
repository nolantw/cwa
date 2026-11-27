from collections.abc import Callable, Hashable, Mapping, Sequence
from datetime import datetime, timedelta
from types import MappingProxyType
from typing import overload

from . import _time
from ._batch import require_sequence
from ._datasets import AsyncDatasetResource, DatasetResource
from ._domain_resources import AsyncObservationExtras, ObservationExtras
from ._geo import Point, PointInput, coordinates, resolve_point, validate_distance
from ._observation_data import (
    DEFAULT_AGE,
    DEFAULT_DISTANCE_KM,
    HOURLY_OBSERVATIONS,
    LocatedObservation,
    NearbyStation,
    Observation,
    Snapshot,
    Station,
)
from ._transport import Settings
from .exceptions import (
    BatchError,
    DataValidationError,
    NotFoundError,
    TransportError,
    UpstreamError,
)
from .locations import Coordinates, County, Township

type StationInput = Station | str


def _station_id(value: StationInput) -> str:
    identifier = value.id if isinstance(value, Station) else value
    if not identifier.strip():
        raise ValueError("Expected a station identifier.")
    return identifier


def _ids(value: Sequence[StationInput]) -> tuple[str, ...]:
    require_sequence(value)
    return tuple(dict.fromkeys(_station_id(item) for item in value))


def _strict[K: Hashable, V](
    keys: tuple[K, ...], lookup: Callable[[K], V]
) -> Mapping[K, V]:
    results: dict[K, V] = {}
    failures: list[tuple[K, NotFoundError]] = []
    for key in keys:
        try:
            results[key] = lookup(key)
        except NotFoundError as error:
            failures.append((key, error))
    if failures:
        raise BatchError(failures, results)
    return MappingProxyType(results)


def _point(value: PointInput) -> Point:
    point = resolve_point(value)
    coordinates(point)
    return point


def _points(value: Sequence[PointInput]) -> tuple[Point, ...]:
    require_sequence(value)
    return tuple(dict.fromkeys(_point(item) for item in value))


def _list(snapshot: Snapshot, county: County | None) -> tuple[Station, ...]:
    return tuple(
        station
        for _, station in sorted(snapshot.stations.items())
        if county is None or station.county is county
    )


def _nearest_points(
    snapshot: Snapshot,
    points: tuple[Point, ...],
    as_of: datetime,
    distance: float | None,
    age: timedelta | None,
) -> Mapping[Point, LocatedObservation | None]:
    return MappingProxyType(
        {point: snapshot.nearest(point, as_of, distance, age) for point in points}
    )


def _age(age: timedelta | None) -> None:
    if age is not None and age < timedelta(0):
        raise ValueError("max_age must be nonnegative.")


def _limit(limit: int) -> None:
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer.")


_READ_ERRORS = (DataValidationError, NotFoundError, TransportError, UpstreamError)


def read_snapshot(
    datasets: DatasetResource, keys: tuple[Hashable, ...] = ()
) -> Snapshot:
    try:
        retrieved = datasets.retrieve(HOURLY_OBSERVATIONS)
        return Snapshot.from_dataset(retrieved.value, retrieved.retrieved_at)
    except _READ_ERRORS as error:
        if keys:
            raise BatchError(((key, error) for key in keys), ()) from error
        raise


async def read_snapshot_async(
    datasets: AsyncDatasetResource,
    keys: tuple[Hashable, ...] = (),
) -> Snapshot:
    try:
        retrieved = await datasets.retrieve(HOURLY_OBSERVATIONS)
        return Snapshot.from_dataset(retrieved.value, retrieved.retrieved_at)
    except _READ_ERRORS as error:
        if keys:
            raise BatchError(((key, error) for key in keys), ()) from error
        raise


class StationsResource:
    def __init__(self, datasets: DatasetResource, settings: Settings) -> None:
        self._datasets = datasets
        self._settings = settings

    @overload
    def get(self, station: str) -> Station: ...  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    @overload
    def get(self, station: Sequence[str]) -> Mapping[str, Station]: ...
    def get(self, station: str | Sequence[str]) -> Station | Mapping[str, Station]:
        """Retrieve a station ID or an ordered sequence of IDs."""
        self._settings.check_open()
        if isinstance(station, str):
            key = _station_id(station)
            return read_snapshot(self._datasets).station(key)
        keys = _ids(station)
        return (
            _strict(keys, read_snapshot(self._datasets, keys).station)
            if keys
            else MappingProxyType({})
        )

    def list(self, *, county: County | None = None) -> tuple[Station, ...]:
        """List stations in ID order, optionally restricted to a county."""
        return _list(read_snapshot(self._datasets), county)

    def nearest(
        self,
        location: PointInput,
        *,
        limit: int = 1,
        max_distance_km: float | None = None,
    ) -> tuple[NearbyStation, ...]:
        """Find the closest stations by horizontal WGS84 distance."""
        self._settings.check_open()
        _limit(limit)
        validate_distance(max_distance_km)
        point = _point(location)
        return read_snapshot(self._datasets).nearby(point, limit, max_distance_km)


class AsyncStationsResource:
    def __init__(self, datasets: AsyncDatasetResource, settings: Settings) -> None:
        self._datasets = datasets
        self._settings = settings

    @overload
    async def get(self, station: str) -> Station: ...  # type: ignore[overload-overlap]
    @overload
    async def get(self, station: Sequence[str]) -> Mapping[str, Station]: ...
    async def get(
        self, station: str | Sequence[str]
    ) -> Station | Mapping[str, Station]:
        """Retrieve a station ID or an ordered sequence of IDs."""
        self._settings.check_open()
        if isinstance(station, str):
            key = _station_id(station)
            return (await read_snapshot_async(self._datasets)).station(key)
        keys = _ids(station)
        return (
            _strict(keys, (await read_snapshot_async(self._datasets, keys)).station)
            if keys
            else MappingProxyType({})
        )

    async def list(self, *, county: County | None = None) -> tuple[Station, ...]:
        """List stations in ID order, optionally restricted to a county."""
        return _list(await read_snapshot_async(self._datasets), county)

    async def nearest(
        self,
        location: PointInput,
        *,
        limit: int = 1,
        max_distance_km: float | None = None,
    ) -> tuple[NearbyStation, ...]:
        """Find the closest stations by horizontal WGS84 distance."""
        self._settings.check_open()
        _limit(limit)
        validate_distance(max_distance_km)
        point = _point(location)
        return (await read_snapshot_async(self._datasets)).nearby(
            point, limit, max_distance_km
        )


class ObservationsResource(ObservationExtras):
    def __init__(self, datasets: DatasetResource, settings: Settings) -> None:
        self._datasets = datasets
        self._settings = settings

    @overload
    def latest(self, station: StationInput) -> Observation | None: ...  # type: ignore[overload-overlap]
    @overload
    def latest(
        self, station: Sequence[StationInput]
    ) -> Mapping[str, Observation | None]: ...
    def latest(
        self, station: StationInput | Sequence[StationInput]
    ) -> Observation | Mapping[str, Observation | None] | None:
        """Return the newest record for each requested station."""
        self._settings.check_open()
        as_of = _time.now()
        if isinstance(station, (Station, str)):
            key = _station_id(station)
            return read_snapshot(self._datasets).observation(key, as_of)
        keys = _ids(station)
        if not keys:
            return MappingProxyType({})
        snapshot = read_snapshot(self._datasets, keys)
        return _strict(keys, lambda key: snapshot.observation(key, as_of))

    @overload
    def nearest(  # type: ignore[overload-overlap]
        self,
        location: PointInput,
        *,
        max_distance_km: float | None = DEFAULT_DISTANCE_KM,
        max_age: timedelta | None = DEFAULT_AGE,
    ) -> LocatedObservation | None: ...
    @overload
    def nearest(
        self,
        location: Sequence[PointInput],
        *,
        max_distance_km: float | None = DEFAULT_DISTANCE_KM,
        max_age: timedelta | None = DEFAULT_AGE,
    ) -> Mapping[Point, LocatedObservation | None]: ...
    def nearest(
        self,
        location: PointInput | Sequence[PointInput],
        *,
        max_distance_km: float | None = DEFAULT_DISTANCE_KM,
        max_age: timedelta | None = DEFAULT_AGE,
    ) -> LocatedObservation | Mapping[Point, LocatedObservation | None] | None:
        """Return the closest eligible observation for each requested point."""
        self._settings.check_open()
        validate_distance(max_distance_km)
        _age(max_age)
        as_of = _time.now()
        if isinstance(location, (Township, Coordinates, str)):
            point = _point(location)
            return read_snapshot(self._datasets).nearest(
                point, as_of, max_distance_km, max_age
            )
        points = _points(location)
        return (
            _nearest_points(
                read_snapshot(self._datasets, points),
                points,
                as_of,
                max_distance_km,
                max_age,
            )
            if points
            else MappingProxyType({})
        )


class AsyncObservationsResource(AsyncObservationExtras):
    def __init__(self, datasets: AsyncDatasetResource, settings: Settings) -> None:
        self._datasets = datasets
        self._settings = settings

    @overload
    async def latest(self, station: StationInput) -> Observation | None: ...  # type: ignore[overload-overlap]
    @overload
    async def latest(
        self, station: Sequence[StationInput]
    ) -> Mapping[str, Observation | None]: ...
    async def latest(
        self, station: StationInput | Sequence[StationInput]
    ) -> Observation | Mapping[str, Observation | None] | None:
        """Return the newest record for each requested station."""
        self._settings.check_open()
        as_of = _time.now()
        if isinstance(station, (Station, str)):
            key = _station_id(station)
            return (await read_snapshot_async(self._datasets)).observation(key, as_of)
        keys = _ids(station)
        if not keys:
            return MappingProxyType({})
        snapshot = await read_snapshot_async(self._datasets, keys)
        return _strict(keys, lambda key: snapshot.observation(key, as_of))

    @overload
    async def nearest(  # type: ignore[overload-overlap]
        self,
        location: PointInput,
        *,
        max_distance_km: float | None = DEFAULT_DISTANCE_KM,
        max_age: timedelta | None = DEFAULT_AGE,
    ) -> LocatedObservation | None: ...
    @overload
    async def nearest(
        self,
        location: Sequence[PointInput],
        *,
        max_distance_km: float | None = DEFAULT_DISTANCE_KM,
        max_age: timedelta | None = DEFAULT_AGE,
    ) -> Mapping[Point, LocatedObservation | None]: ...
    async def nearest(
        self,
        location: PointInput | Sequence[PointInput],
        *,
        max_distance_km: float | None = DEFAULT_DISTANCE_KM,
        max_age: timedelta | None = DEFAULT_AGE,
    ) -> LocatedObservation | Mapping[Point, LocatedObservation | None] | None:
        """Return the closest eligible observation for each requested point."""
        self._settings.check_open()
        validate_distance(max_distance_km)
        _age(max_age)
        as_of = _time.now()
        if isinstance(location, (Township, Coordinates, str)):
            point = _point(location)
            return (await read_snapshot_async(self._datasets)).nearest(
                point, as_of, max_distance_km, max_age
            )
        points = _points(location)
        return (
            _nearest_points(
                await read_snapshot_async(self._datasets, points),
                points,
                as_of,
                max_distance_km,
                max_age,
            )
            if points
            else MappingProxyType({})
        )
