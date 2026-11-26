from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from math import isfinite
from typing import Literal

from ._batch import BatchResult, finish_batch, require_sequence
from ._datasets import Dataset
from ._forecast_dataset import (
    COUNTY_FORECASTS,
    ForecastLocationGroup,
    ForecastLocationRecord,
    ForecastValues,
    TownshipForecastDataset,
)
from ._forecast_models import (
    Forecast,
    ForecastCollection,
    ForecastPeriod,
    ForecastSample,
    LowerBound,
    WeatherCondition,
)
from ._source import Retrieved, Source
from ._time import TAIPEI
from .exceptions import CWAError, DataValidationError, NotFoundError
from .locations import BatchScope, County, Township, TownshipInput

type ErrorMode = Literal["raise", "collect"]
type Product = Dataset[TownshipForecastDataset]


def _scope(location: BatchScope | TownshipInput | None) -> tuple[Township, ...]:
    if location is None:
        return tuple(
            sorted(
                (town for county in County for town in county.townships),
                key=lambda town: town.code,
            )
        )
    if isinstance(location, (str, Township)):
        return (Township.parse(location) if isinstance(location, str) else location,)
    if isinstance(location, County):
        return location.townships
    require_sequence(location)
    ordered: dict[Township, None] = {}
    for item in location:
        if isinstance(item, County):
            ordered.update(dict.fromkeys(item.townships))
        else:
            township = Township.parse(item) if isinstance(item, str) else item
            ordered[township] = None
    return tuple(ordered)


@dataclass(frozen=True, slots=True)
class Plan:
    """Resolved keys and county-level product requests for one forecast operation."""

    as_of: datetime
    start: datetime
    end: datetime
    keys: tuple[Township, ...]
    products: tuple[Product, ...]
    days: int
    scalar: bool
    errors: ErrorMode

    @classmethod
    def create(
        cls,
        location: BatchScope | TownshipInput | None,
        days: int,
        errors: ErrorMode,
        as_of: datetime,
    ) -> Plan:
        if type(days) is not int or not 1 <= days <= 7:
            raise ValueError("days must be an integer between 1 and 7.")
        if errors not in ("raise", "collect"):
            raise ValueError('errors must be "raise" or "collect".')
        scalar = isinstance(location, (str, Township))
        if scalar and errors == "collect":
            raise ValueError("Use a sequence to collect errors.")
        keys = _scope(location)
        counties = tuple(dict.fromkeys(key.county for key in keys))
        products = tuple(
            product
            for county in counties
            for product in cls.county_products(county, days)
        )
        start = datetime.combine(as_of.astimezone(TAIPEI).date(), time.min, TAIPEI)
        return cls(
            as_of,
            start,
            start + timedelta(days=days),
            keys,
            products,
            days,
            scalar,
            errors,
        )

    @staticmethod
    def county_products(county: County, days: int) -> tuple[Product, ...]:
        short, long = COUNTY_FORECASTS[county]
        return (short,) if days <= 3 else (short, long)

    def outcomes(
        self,
        datasets: Mapping[Product, Retrieved[TownshipForecastDataset]],
        failures: Mapping[Product, CWAError],
    ) -> tuple[dict[Township, Forecast], dict[Township, CWAError]]:
        indexes = {product: _index(data.value) for product, data in datasets.items()}
        successes: dict[Township, Forecast] = {}
        errors: dict[Township, CWAError] = {}
        for key in self.keys:
            products = self.county_products(key.county, self.days)
            failed = next(
                (failures[product] for product in products if product in failures), None
            )
            if failed is not None:
                errors[key] = failed
                continue
            try:
                sources: list[Source] = []
                periods: list[ForecastPeriod] = []
                for product in products:
                    pair = indexes[product].get(key.code)
                    if pair is None:
                        raise NotFoundError(
                            f"{product.id}: forecast missing for {key.full_name}."
                        )
                    group, location = pair
                    source, records = _periods(
                        product.id,
                        group,
                        location,
                        datasets[product].retrieved_at,
                        self.as_of,
                    )
                    sources.append(source)
                    periods.extend(records)
                records = _select(periods)
                successes[key] = Forecast(
                    key,
                    self.as_of,
                    tuple(sources),
                    tuple(
                        record
                        for record in records
                        if record.sample.overlaps(self.start, self.end)
                    ),
                    self.start,
                    self.end,
                )
            except (DataValidationError, NotFoundError) as error:
                errors[key] = error
        return successes, errors

    def normalize(
        self,
        datasets: Mapping[Product, Retrieved[TownshipForecastDataset]],
        failures: Mapping[Product, CWAError],
    ) -> Forecast | ForecastCollection | BatchResult[Township, Forecast]:
        successes, errors = self.outcomes(datasets, failures)
        return finish_batch(
            self.scalar, self.errors, self.keys, successes, errors, ForecastCollection
        )


def _index(
    dataset: TownshipForecastDataset,
) -> dict[str, tuple[ForecastLocationGroup, ForecastLocationRecord]]:
    index: dict[str, tuple[ForecastLocationGroup, ForecastLocationRecord]] = {}
    ambiguous: set[str] = set()
    for group in dataset.records.locations:
        for location in group.locations:
            previous = index.get(location.geocode)
            if previous is not None and previous[1] != location:
                ambiguous.add(location.geocode)
            index[location.geocode] = (group, location)
    for code in ambiguous:
        index.pop(code)
    return index


_NUMERIC_FIELDS = {
    "溫度": "temperature",
    "平均溫度": "temperature",
    "最低溫度": "minimum_temperature",
    "最高溫度": "maximum_temperature",
    "體感溫度": "apparent_temperature",
    "最低體感溫度": "minimum_apparent_temperature",
    "最高體感溫度": "maximum_apparent_temperature",
    "露點溫度": "dew_point",
    "平均露點溫度": "dew_point",
    "相對濕度": "humidity",
    "平均相對濕度": "humidity",
    "風速": "wind_speed",
    "最大風速": "wind_speed",
    "3小時降雨機率": "probability",
    "12小時降雨機率": "probability",
    "24小時降雨機率": "probability",
    "舒適度指數": "comfort_index",
    "最小舒適度指數": "minimum_comfort_index",
    "最大舒適度指數": "maximum_comfort_index",
    "紫外線指數": "uv_index",
}


# CWA publishes strong winds as a lower bound, for example ">= 11".
_LOWER_BOUND = re.compile(r">=\s*([0-9]+(?:\.[0-9]+)?)", re.ASCII)


def _value(
    element: str, value: ForecastValues
) -> float | int | str | WeatherCondition | LowerBound | None:
    if element == "天氣現象":
        if not value.weather:
            return None
        return WeatherCondition(
            value.weather,
            None if value.weather_code is None else str(value.weather_code),
        )
    if element == "天氣預報綜合描述":
        return value.description or None
    if element == "風向":
        return value.wind_direction or None
    field = _NUMERIC_FIELDS.get(element)
    if field is None:
        return None
    raw: object = getattr(value, field)
    if raw is None or raw == "" or raw == " " or raw == "-":
        return None
    if not isinstance(raw, (str, int, float)):
        raise ValueError("Expected a numeric forecast value.")
    if "風速" in element and isinstance(raw, str):
        bound = _LOWER_BOUND.fullmatch(raw.strip())
        if bound is not None:
            return LowerBound(float(bound.group(1)))
    number = float(raw)
    if not isfinite(number):
        raise ValueError("Expected a finite numeric forecast value.")
    if "降雨機率" in element:
        if not 0 <= number <= 100 or not number.is_integer():
            raise ValueError("Expected a probability from 0 through 100 percent.")
        return int(number)
    if "濕度" in element and not 0 <= number <= 100:
        raise ValueError("Expected a humidity from 0 through 100 percent.")
    if "風速" in element and number < 0:
        raise ValueError("Expected a nonnegative wind speed.")
    return number


def _periods(
    dataset_id: str,
    group: ForecastLocationGroup,
    location: ForecastLocationRecord,
    retrieved_at: datetime,
    as_of: datetime,
) -> tuple[Source, tuple[ForecastPeriod, ...]]:
    has_samples = False
    has_future = False
    for element in location.elements:
        for record in element.times:
            has_samples = True
            if record.instant is not None:
                has_future |= record.instant >= as_of
            elif record.end is not None:
                has_future |= record.end > as_of
    source = Source(
        dataset_id,
        retrieved_at,
        group.issued_at,
        group.updated_at,
        stale=has_samples and not has_future,
        partial=not has_samples,
    )
    result: list[ForecastPeriod] = []
    for element in location.elements:
        name = element.name.replace("溼", "濕")
        if name not in _NUMERIC_FIELDS and name not in (
            "天氣現象",
            "風向",
            "天氣預報綜合描述",
        ):
            continue
        for record in element.times:
            start = record.instant or record.start
            assert start is not None
            try:
                for values in record.values:
                    result.append(
                        ForecastPeriod(
                            name,
                            ForecastSample(
                                _value(name, values), start, record.end, source
                            ),
                        )
                    )
            except ValueError:
                raise DataValidationError(
                    f"{dataset_id}: {location.geocode} invalid {name} value."
                ) from None
    return source, tuple(result)


def _select(periods: list[ForecastPeriod]) -> tuple[ForecastPeriod, ...]:
    result: dict[tuple[str, datetime, datetime | None], ForecastPeriod] = {}
    for period in periods:
        sample = period.sample
        key = (period.element, sample.start, sample.end)
        previous = result.get(key)
        if previous is not None:
            past = previous.sample
            order = sample.source.updated_at or sample.source.issued_at
            prior = past.source.updated_at or past.source.issued_at
            if prior is not None and (order is None or order < prior):
                continue
            if order == prior and past.value != sample.value:
                raise DataValidationError(
                    f"{sample.source.dataset_id}: conflicting {period.element} samples."
                )
        result[key] = period
    return tuple(
        sorted(
            result.values(),
            key=lambda item: (
                item.sample.start,
                item.sample.end or item.sample.start,
                item.element,
            ),
        )
    )
