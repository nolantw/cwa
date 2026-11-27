from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime, time, timedelta
from enum import Enum
from math import isfinite
from types import MappingProxyType
from typing import Annotated

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictFloat,
    StrictInt,
)

from ._datasets import Dataset
from ._geo import Point, coordinates, county_by_code, distances, township_by_code
from ._source import Source
from ._time import TAIPEI, source_time
from .exceptions import DataValidationError, NotFoundError
from .locations import Coordinates, County, Township

DEFAULT_DISTANCE_KM = 10.0
DEFAULT_AGE = timedelta(hours=2)


@dataclass(frozen=True, slots=True)
class Station:
    """A station from CWA's current observation feed."""

    id: str
    name: str
    coordinates: Coordinates
    source: Source
    county: County | None = None
    township: Township | None = None
    elevation_m: float | None = None


@dataclass(frozen=True, slots=True)
class NearbyStation:
    """A station and its horizontal WGS84 distance in kilometres."""

    station: Station
    distance_km: float


class DirectionKind(Enum):
    """The semantics of a reported wind direction."""

    DEGREES = "degrees"
    CALM = "calm"
    VARIABLE = "variable"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class WindDirection:
    """Meteorological direction in degrees clockwise from north, when known."""

    kind: DirectionKind
    degrees: float | None = None


@dataclass(frozen=True, slots=True)
class ObservedWind:
    """Observed mean wind speed in metres per second and direction."""

    speed: float | None
    direction: WindDirection


@dataclass(frozen=True, slots=True)
class ObservedPrecipitation:
    """Accumulation since Taiwan midnight, in millimetres."""

    millimetres: float | None
    trace: bool
    start: datetime
    end: datetime


@dataclass(frozen=True, slots=True)
class Observation:
    """Station weather at the published observation time."""

    station: Station
    observed_at: datetime
    source: Source
    temperature: float | None
    humidity: float | None
    pressure: float | None
    wind: ObservedWind
    precipitation: ObservedPrecipitation
    condition: str | None


@dataclass(frozen=True, slots=True)
class LocatedObservation:
    """The selected observation, its station and its distance from the query."""

    observation: Observation
    distance_km: float

    @property
    def station(self) -> Station:
        """The station that reported the observation."""
        return self.observation.station

    @property
    def observed_at(self) -> datetime:
        """The station's published observation time."""
        return self.observation.observed_at

    @property
    def temperature(self) -> float | None:
        """The station air temperature in °C."""
        return self.observation.temperature


class _Record(BaseModel):
    model_config = ConfigDict(frozen=True, allow_inf_nan=False)


type _Reading = str | StrictInt | StrictFloat | None


def _optional_time(value: object) -> datetime | None:
    return None if value in (None, "", "X", "-99", -99) else source_time(value)


class _Coordinates(_Record):
    name: str = Field(alias="CoordinateName")
    format: str = Field(alias="CoordinateFormat")
    latitude: float = Field(alias="StationLatitude", ge=-90, le=90)
    longitude: float = Field(alias="StationLongitude", ge=-180, le=180)


class _GeoInfo(_Record):
    coordinates: tuple[_Coordinates, ...] = Field(alias="Coordinates", min_length=1)
    altitude: _Reading = Field(None, alias="StationAltitude")
    county_code: str = Field("", alias="CountyCode")
    town_code: str = Field("", alias="TownCode")


class _Rain(_Record):
    precipitation: _Reading = Field(None, alias="Precipitation")


class _Elements(_Record):
    weather: str | None = Field(None, alias="Weather")
    rain: _Rain | None = Field(None, alias="Now")
    direction: _Reading = Field(None, alias="WindDirection")
    speed: _Reading = Field(None, alias="WindSpeed")
    temperature: _Reading = Field(None, alias="AirTemperature")
    humidity: _Reading = Field(None, alias="RelativeHumidity")
    pressure: _Reading = Field(None, alias="AirPressure")


class _ObservationTime(_Record):
    timestamp: Annotated[datetime | None, BeforeValidator(_optional_time)] = Field(
        alias="DateTime"
    )


class _StationRecord(_Record):
    name: str = Field(alias="StationName", min_length=1)
    identifier: str = Field(alias="StationId", min_length=1)
    time: _ObservationTime = Field(alias="ObsTime")
    geography: _GeoInfo = Field(alias="GeoInfo")
    elements: _Elements = Field(alias="WeatherElement")


class _Records(_Record):
    stations: tuple[_StationRecord, ...] = Field(alias="Station")


class ObservationDataset(_Record):
    records: _Records


HOURLY_OBSERVATIONS = Dataset("O-A0001-001", ObservationDataset.model_validate)


_MISSING = ("", "X", "-99", "-99.0", "-990", "-990.0", "-998", "-998.0")


def _number(
    value: _Reading, lower: float | None = None, upper: float | None = None
) -> float | None:
    # -990 and -998 mark instrument faults, seen in staffed station rainfall.
    if value is None or value in _MISSING or value in (-99, -990, -998):
        return None
    numeric = float(value)
    if (
        not isfinite(numeric)
        or (lower is not None and numeric < lower)
        or (upper is not None and numeric > upper)
    ):
        raise ValueError("Observation number is outside its valid range.")
    return numeric


def _direction(value: _Reading) -> WindDirection:
    numeric = _number(value)
    if numeric is None:
        return WindDirection(DirectionKind.UNKNOWN)
    if numeric == 0:
        return WindDirection(DirectionKind.CALM)
    if numeric == 990:
        return WindDirection(DirectionKind.VARIABLE)
    if not 0 < numeric <= 360:
        raise ValueError("Invalid reported wind direction.")
    return WindDirection(DirectionKind.DEGREES, numeric)


def _observation(
    station: Station, time_of_observation: datetime, values: _Elements
) -> Observation:
    rainfall = values.rain.precipitation if values.rain is not None else None
    trace = rainfall == "T"
    start = datetime.combine(
        time_of_observation.astimezone(TAIPEI).date(), time.min, TAIPEI
    )
    return Observation(
        station,
        time_of_observation,
        replace(station.source, observed_at=time_of_observation),
        _number(values.temperature),
        _number(values.humidity, 0, 100),
        _number(values.pressure, 0),
        ObservedWind(_number(values.speed, 0), _direction(values.direction)),
        ObservedPrecipitation(
            None if trace else _number(rainfall, 0), trace, start, time_of_observation
        ),
        values.weather if values.weather not in ("", "X", "-99") else None,
    )


def _station(record: _StationRecord, source: Source) -> Station:
    geo = record.geography
    point = next((point for point in geo.coordinates if point.name == "WGS84"), None)
    if point is None or point.format != "decimal degrees":
        raise ValueError("Expected WGS84 decimal degrees.")
    town = township_by_code(geo.town_code)
    county = town.county if town is not None else county_by_code(geo.county_code)
    return Station(
        record.identifier,
        record.name,
        Coordinates(latitude=point.latitude, longitude=point.longitude),
        source,
        county,
        town,
        _number(geo.altitude),
    )


@dataclass(frozen=True, slots=True)
class Snapshot:
    stations: Mapping[str, Station]
    observations: Mapping[str, Observation | None]

    @classmethod
    def from_dataset(
        cls,
        dataset: ObservationDataset,
        retrieved_at: datetime,
        dataset_id: str = HOURLY_OBSERVATIONS.id,
    ) -> Snapshot:
        source = Source(dataset_id, retrieved_at)
        stations: dict[str, Station] = {}
        observations: dict[str, Observation | None] = {}
        for record in dataset.records.stations:
            key = record.identifier
            try:
                station = _station(record, source)
                stamp = record.time.timestamp
                item = (
                    None
                    if stamp is None
                    else _observation(station, stamp, record.elements)
                )
            except ValueError as error:
                raise DataValidationError(
                    f"{source.dataset_id}: invalid station {key}."
                ) from error
            previous = observations.get(key)
            if previous is not None:
                if item is None or item.observed_at < previous.observed_at:
                    continue
                if item.observed_at == previous.observed_at and item != previous:
                    raise DataValidationError(
                        f"{source.dataset_id}: conflicting station {key}."
                    )
            stations[key] = station
            observations[key] = item
        return cls(MappingProxyType(stations), MappingProxyType(observations))

    def station(self, key: str) -> Station:
        try:
            return self.stations[key]
        except KeyError:
            raise NotFoundError(f"Unknown station {key!r}.") from None

    def observation(self, key: str, as_of: datetime) -> Observation | None:
        self.station(key)
        item = self.observations[key]
        if (
            item is not None
            and not timedelta(0) <= as_of - item.observed_at <= DEFAULT_AGE
        ):
            return replace(item, source=replace(item.source, stale=True))
        return item

    def nearby(
        self, point: Point, limit: int, distance: float | None
    ) -> tuple[NearbyStation, ...]:
        stations = tuple(self.stations.values())
        candidates = _rank(coordinates(point), stations)
        return tuple(
            item
            for item in candidates
            if distance is None or item.distance_km <= distance
        )[:limit]

    def nearest(
        self,
        point: Point,
        as_of: datetime,
        distance: float | None,
        age: timedelta | None,
    ) -> LocatedObservation | None:
        eligible = {
            key: item
            for key, item in self.observations.items()
            if item is not None
            and item.observed_at <= as_of
            and (age is None or as_of - item.observed_at <= age)
        }
        candidates = _rank(
            coordinates(point), tuple(item.station for item in eligible.values())
        )
        if not candidates or (
            distance is not None and candidates[0].distance_km > distance
        ):
            return None
        first = candidates[0]
        item = eligible[first.station.id]
        if as_of - item.observed_at > DEFAULT_AGE:
            item = replace(item, source=replace(item.source, stale=True))
        return LocatedObservation(item, first.distance_km)


def _rank(origin: Coordinates, stations: tuple[Station, ...]) -> list[NearbyStation]:
    lengths = distances(origin, tuple(station.coordinates for station in stations))
    return sorted(
        (
            NearbyStation(station, length)
            for station, length in zip(stations, lengths, strict=True)
        ),
        key=lambda item: (item.distance_km, item.station.id),
    )
