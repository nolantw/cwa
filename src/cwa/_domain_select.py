"""Selection logic shared by the synchronous and asynchronous resources."""

from collections.abc import Iterable, Sequence
from datetime import date, datetime
from operator import attrgetter
from types import MappingProxyType
from typing import Literal, cast

from . import _time
from ._astronomy_data import MoonDay, MoonLocation, SunDay, SunLocation
from ._batch import require_sequence
from ._climate_data import (
    AUTOMATIC_STATION_HISTORY,
    STAFFED_STATION_HISTORY,
    StationHistoryDataset,
)
from ._county_forecast import CountyForecast
from ._datasets import Dataset, QueryParams
from ._health_data import (
    COLD_INJURY_3_HOURLY,
    COLD_INJURY_DAILY,
    TEMPERATURE_DIFFERENCE_3_HOURLY,
    TEMPERATURE_DIFFERENCE_DAILY,
    HealthDataset,
)
from ._marine_data import SEA_30_DAYS, SEA_48_HOURS, SeaDataset, TideForecast
from ._observation_data import ObservationDataset, Snapshot
from ._rainfall_data import UVDataset
from ._records import pick
from ._tsunami_data import Tsunami, TsunamiDataset
from .exceptions import NotFoundError
from .locations import County, Township

type CountyInput = County | str
type StationKind = Literal["staffed", "automatic"]
type SeaPeriod = Literal[2, 30]


def county(value: object) -> County:
    if isinstance(value, County):
        return value
    if isinstance(value, str):
        return County.parse(value)
    raise TypeError("Expected a County or a county name.")


def township(value: object) -> Township:
    if isinstance(value, Township):
        return value
    if isinstance(value, str):
        return Township.parse(value)
    raise TypeError("Expected a Township or a township name.")


def station(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TypeError("Expected a station ID.")
    return value.strip()


def check_limit(limit: int) -> None:
    if type(limit) is not int or limit < 1:
        raise ValueError("limit must be a positive integer.")


def recent_tsunamis(data: TsunamiDataset, limit: int) -> tuple[Tsunami, ...]:
    check_limit(limit)
    ordered = sorted(
        data.records.tsunamis, key=lambda item: (item.issued_at, item.number)
    )
    return tuple(reversed(ordered))[:limit]


def by_county(items: Sequence[CountyForecast], wanted: object) -> object:
    return pick(
        items,
        lambda item: () if item.county is None else (item.county,),
        wanted,
        county,
        "County",
    )


def by_township(data: HealthDataset, wanted: object) -> object:
    return pick(
        data.forecasts,
        lambda item: () if item.township is None else (item.township,),
        wanted,
        township,
        "Township",
    )


def by_station[V](items: Sequence[V], wanted: object, attribute: str = "id") -> object:
    key = attrgetter(attribute)
    return pick(items, lambda item: (key(item),), wanted, station, "Station")


def uv(data: UVDataset, wanted: object) -> object:
    items = tuple(
        item.model_copy(update={"date": data.records.date})
        for item in data.records.stations
    )
    return by_station(items, wanted, "station_id")


def staffed(data: ObservationDataset, retrieved_at: datetime, wanted: object) -> object:
    snapshot = Snapshot.from_dataset(data, retrieved_at, STAFFED.id)
    items = tuple(item for item in snapshot.observations.values() if item is not None)
    return by_station(items, wanted, "station.id")


def by_tide_location(forecasts: Sequence[TideForecast], wanted: object) -> object:
    known = {item.location_id for item in forecasts} | {item.name for item in forecasts}

    def keys(item: TideForecast) -> tuple[object, ...]:
        return (item.location_id, item.name, item.township)

    def normalize(value: object) -> object:
        # Coastal points have only an ID and a name; other names are townships.
        return value if isinstance(value, str) and value in known else township(value)

    return pick(forecasts, keys, wanted, normalize, "Tide location")


def health_product(
    kind: Literal["cold", "difference"], hourly: bool
) -> Dataset[HealthDataset]:
    if type(hourly) is not bool:
        raise TypeError("hourly must be a bool.")
    if kind == "cold":
        return COLD_INJURY_3_HOURLY if hourly else COLD_INJURY_DAILY
    return TEMPERATURE_DIFFERENCE_3_HOURLY if hourly else TEMPERATURE_DIFFERENCE_DAILY


def sea_product(days: SeaPeriod) -> Dataset[SeaDataset]:
    if isinstance(cast(object, days), bool) or days not in (2, 30):
        raise ValueError("days must be 2 or 30.")
    return SEA_48_HOURS if days == 2 else SEA_30_DAYS


def history_product(kind: StationKind) -> Dataset[StationHistoryDataset]:
    if kind == "staffed":
        return STAFFED_STATION_HISTORY
    if kind == "automatic":
        return AUTOMATIC_STATION_HISTORY
    raise ValueError('kind must be "staffed" or "automatic".')


type _Counties = County | tuple[County, ...]


def _counties(wanted: object) -> _Counties:
    if isinstance(wanted, str) or not isinstance(wanted, Iterable):
        return county(wanted)
    batch = cast(Sequence[object], wanted)
    require_sequence(batch)
    return tuple(dict.fromkeys(county(item) for item in batch))


def sky_query(wanted: object, day: date | None) -> tuple[_Counties, date, QueryParams]:
    if not isinstance(cast(object, day), date | None):
        raise TypeError("date must be a datetime.date.")
    day = day or _time.now().date()
    counties = _counties(wanted)
    labels = (
        [counties.label]
        if isinstance(counties, County)
        else [item.label for item in counties]
    )
    return counties, day, {"Date": day.isoformat(), "CountyName": ",".join(labels)}


def sky_days(
    locations: Sequence[SunLocation] | Sequence[MoonLocation],
    counties: _Counties,
    day: date,
) -> object:
    found: dict[County, SunDay | MoonDay] = {}
    for location in locations:
        for item in location.days:
            if item.date == day and location.county is not None:
                found[location.county] = item

    def one(value: County) -> SunDay | MoonDay:
        if value not in found:
            raise NotFoundError(f"No {day} data for {value.label}.")
        return found[value]

    if isinstance(counties, County):
        return one(counties)
    return MappingProxyType({item: one(item) for item in counties})


# Staffed stations publish the same structure as the automatic station feed.
STAFFED = Dataset("O-A0003-001", ObservationDataset.model_validate)
