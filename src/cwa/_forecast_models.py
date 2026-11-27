from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta
from functools import cache
from statistics import fmean
from typing import TYPE_CHECKING, Any, Literal, overload

from ._batch import ResultMapping
from ._optional import require
from ._source import Source
from ._time import TAIPEI, aware
from .exceptions import DataValidationError
from .locations import Township

if TYPE_CHECKING:
    import narwhals as nw
    import pandas as pd
    import polars as pl
    import pyarrow as pa

_DAY = timedelta(days=1)


@dataclass(frozen=True, slots=True)
class WeatherCondition:
    """CWA's weather description and optional category code."""

    description: str
    code: str | None = None


@dataclass(frozen=True, slots=True)
class ForecastSample[T]:
    """A value at an instant or over a half-open validity interval."""

    value: T | None
    start: datetime
    end: datetime | None
    source: Source

    def overlaps(self, start: datetime, end: datetime) -> bool:
        """Whether this sample intersects the requested half-open window."""
        start, end = aware(start), aware(end)
        if start >= end:
            return False
        if self.end is None:
            return start <= self.start < end
        return start < self.end and self.start < end

    def contains(self, instant: datetime) -> bool:
        """Whether this sample is valid at the given instant."""
        instant = aware(instant)
        if self.end is None:
            return self.start == instant
        return self.start <= instant < self.end


@dataclass(frozen=True, slots=True)
class NumericSeries:
    """Samples of one numeric forecast element."""

    samples: tuple[ForecastSample[float], ...]

    def __iter__(self) -> Iterator[ForecastSample[float]]:
        return iter(self.samples)

    def _values(self) -> Iterator[float]:
        return (sample.value for sample in self.samples if sample.value is not None)

    def min(self) -> float | None:
        """Return the smallest available sample."""
        return min(self._values(), default=None)

    def max(self) -> float | None:
        """Return the largest available sample."""
        return max(self._values(), default=None)

    def mean(self) -> float | None:
        """Return the unweighted mean of available samples."""
        values = tuple(self._values())
        return fmean(values) if values else None


@dataclass(frozen=True, slots=True)
class TemperatureRange:
    """Published extrema in °C, with separate extrema of hourly samples."""

    min: float | None
    max: float | None
    sampled_min: float | None = None
    sampled_max: float | None = None


@dataclass(frozen=True, slots=True)
class PrecipitationForecast:
    """Maximum published period probability in percent."""

    max_probability: int | None


@dataclass(frozen=True, slots=True)
class LowerBound:
    """A published value known only to be at least ``value``, such as ``>= 11``."""

    value: float


@dataclass(frozen=True, slots=True)
class WindForecast:
    """Maximum published wind speed in metres per second.

    When max_speed_is_lower_bound is True, at least one period was published
    as a lower bound and the maximum is at least max_speed.
    """

    max_speed: float | None
    max_speed_is_lower_bound: bool = False


type _Value = float | int | str | WeatherCondition | LowerBound


@dataclass(frozen=True, slots=True)
class ForecastPeriod:
    """An individual published forecast element, its value and validity."""

    element: str
    sample: ForecastSample[_Value]


@dataclass(frozen=True, slots=True)
class DayForecast:
    """Available forecast values overlapping one Taiwan calendar date."""

    date: date
    temperature: TemperatureRange
    precipitation: PrecipitationForecast
    wind: WindForecast
    condition: WeatherCondition | None
    periods: tuple[ForecastPeriod, ...]
    sources: tuple[Source, ...]


@dataclass(frozen=True, slots=True)
class ForecastAtTime:
    """Published values valid at an instant."""

    time: datetime
    periods: tuple[ForecastPeriod, ...]


def _sample_rank(sample: ForecastSample[_Value]) -> tuple[float, timedelta]:
    issued = sample.source.updated_at or sample.source.issued_at
    duration = timedelta(0) if sample.end is None else sample.end - sample.start
    return (issued.timestamp() if issued is not None else float("-inf"), -duration)


def _midnight(day: date) -> datetime:
    return datetime.combine(day, time.min, TAIPEI)


def _published_extremum(
    periods: tuple[ForecastPeriod, ...], element: str, start: datetime, end: datetime
) -> float | None:
    """Combine published period extremes that together cover the whole day.

    CWA publishes lows and highs for 06:00-18:00 and 18:00-06:00, so the
    periods covering a date also reach into the evening before and the next
    morning.
    """
    samples = sorted(
        (period.sample.start, period.sample.end, float(period.sample.value))
        for period in periods
        if period.element == element
        and isinstance(period.sample.value, (int, float))
        and period.sample.end is not None
        and period.sample.overlaps(start, end)
    )
    cursor = start
    for first, last, _ in samples:
        if first > cursor:
            return None
        cursor = max(cursor, last)
    if not samples or cursor < end:
        return None
    values = [value for _, _, value in samples]
    return min(values) if element == "最低溫度" else max(values)


def _daily_condition(
    periods: tuple[ForecastPeriod, ...], start: datetime, end: datetime
) -> WeatherCondition | None:
    """Prefer a whole-day condition, then CWA's 06:00-18:00 daytime period."""
    daytime = (start + timedelta(hours=6), start + timedelta(hours=18))
    found: dict[tuple[datetime, datetime | None], WeatherCondition] = {
        (period.sample.start, period.sample.end): period.sample.value
        for period in periods
        if isinstance(period.sample.value, WeatherCondition)
    }
    return found.get((start, end)) or found.get(daytime)


def _day(
    day: date, periods: tuple[ForecastPeriod, ...], *, full_window: bool
) -> DayForecast:
    start = _midnight(day)
    end = start + _DAY
    sampled: list[float] = []
    rain: list[int] = []
    wind: list[float] = []
    wind_bounded = False
    for period in periods:
        sample = period.sample
        value = sample.value
        if period.element == "溫度" and isinstance(value, (int, float)):
            sampled.append(float(value))
        if "降雨機率" in period.element and isinstance(value, int):
            rain.append(value)
        if period.element in ("風速", "最大風速"):
            if isinstance(value, LowerBound):
                wind.append(value.value)
                wind_bounded = True
            elif isinstance(value, (float, int)):
                wind.append(float(value))
    return DayForecast(
        day,
        TemperatureRange(
            _published_extremum(periods, "最低溫度", start, end)
            if full_window
            else None,
            _published_extremum(periods, "最高溫度", start, end)
            if full_window
            else None,
            min(sampled, default=None),
            max(sampled, default=None),
        ),
        PrecipitationForecast(max(rain, default=None)),
        WindForecast(max(wind, default=None), wind_bounded),
        _daily_condition(periods, start, end) if full_window else None,
        periods,
        tuple(dict.fromkeys(period.sample.source for period in periods)),
    )


@dataclass(frozen=True, slots=True)
class Forecast(Sequence[DayForecast]):
    """Immutable township forecast with Taiwan calendar and source-time views."""

    location: Township
    as_of: datetime
    sources: tuple[Source, ...]
    periods: tuple[ForecastPeriod, ...]
    _start: datetime
    _end: datetime

    @property
    def days(self) -> tuple[DayForecast, ...]:
        """Available calendar days in ascending date order."""
        if self._start >= self._end:
            return ()
        result: list[DayForecast] = []
        day = self._start.astimezone(TAIPEI).date()
        while (start := _midnight(day)) < self._end:
            end = start + _DAY
            periods = tuple(
                item
                for item in self.periods
                if item.sample.overlaps(max(start, self._start), min(end, self._end))
            )
            if periods:
                result.append(
                    _day(
                        day,
                        periods,
                        full_window=self._start <= start and end <= self._end,
                    )
                )
            day += _DAY
        return tuple(result)

    @property
    def today(self) -> DayForecast | None:
        """Forecast for the Taiwan date captured at retrieval."""
        return self.on(self.as_of.astimezone(TAIPEI).date())

    @property
    def tomorrow(self) -> DayForecast | None:
        """Forecast for the Taiwan date after the captured date."""
        return self.on(self.as_of.astimezone(TAIPEI).date() + _DAY)

    @property
    def temperature(self) -> NumericSeries:
        """Short-range point temperature samples in °C."""
        samples: list[ForecastSample[float]] = []
        for period in self.periods:
            if period.element == "溫度":
                sample = period.sample
                value = sample.value
                samples.append(
                    ForecastSample(
                        float(value) if isinstance(value, (int, float)) else None,
                        sample.start,
                        sample.end,
                        sample.source,
                    )
                )
        return NumericSeries(tuple(samples))

    def __len__(self) -> int:
        return len(self.days)

    def __iter__(self) -> Iterator[DayForecast]:
        return iter(self.days)

    @overload
    def __getitem__(self, index: int, /) -> DayForecast: ...
    @overload
    def __getitem__(self, index: slice, /) -> tuple[DayForecast, ...]: ...
    def __getitem__(
        self, index: int | slice, /
    ) -> DayForecast | tuple[DayForecast, ...]:
        return self.days[index]

    def on(self, day: date) -> DayForecast | None:
        """Return an available Taiwan calendar day."""
        return next((item for item in self.days if item.date == day), None)

    def at(self, instant: datetime) -> ForecastAtTime | None:
        """Return only values valid at an instant; naive times are Taiwan time."""
        instant = aware(instant)
        if not self._start <= instant < self._end:
            return None
        selected: dict[str, ForecastPeriod] = {}
        for period in self.periods:
            if not period.sample.contains(instant):
                continue
            previous = selected.get(period.element)
            if previous is not None:
                rank, other_rank = (
                    _sample_rank(period.sample),
                    _sample_rank(previous.sample),
                )
                if rank < other_rank:
                    continue
                if rank == other_rank and period.sample.value != previous.sample.value:
                    raise DataValidationError(
                        f"Conflicting {period.element} forecasts at {instant}."
                    )
            selected[period.element] = period
        return ForecastAtTime(instant, tuple(selected.values())) if selected else None

    def between(self, start: datetime, end: datetime) -> Forecast:
        """Return a half-open window; naive times are Taiwan time."""
        start, end = aware(start), aware(end)
        if start >= end:
            raise ValueError("The window start must precede its end.")
        start, end = max(start, self._start), min(end, self._end)
        return replace(
            self,
            _start=start,
            _end=end,
            periods=tuple(
                item for item in self.periods if item.sample.overlaps(start, end)
            ),
        )

    def to_polars(self) -> pl.DataFrame:
        """Export one row per available township calendar date."""
        return _polars((self,))

    def to_pandas(self) -> pd.DataFrame:
        """Export the daily schema using nullable Arrow-backed Pandas columns."""
        return _pandas((self,))

    def to_arrow(self) -> pa.Table:
        """Export the daily schema as a PyArrow table."""
        return _arrow((self,))


@dataclass(frozen=True, slots=True, eq=False)
class ForecastCollection(ResultMapping[Township, Forecast]):
    """Read-only forecasts indexed by township."""

    def to_polars(self) -> pl.DataFrame:
        """Export one row per township and available calendar date."""
        return _polars(self.values())

    def to_pandas(self) -> pd.DataFrame:
        """Export the daily schema using nullable Arrow-backed Pandas columns."""
        return _pandas(self.values())

    def to_arrow(self) -> pa.Table:
        """Export the daily schema as a PyArrow table."""
        return _arrow(self.values())


def _polars(forecasts: Iterable[Forecast]) -> pl.DataFrame:
    require("polars", "polars", "narwhals")
    frame: pl.DataFrame = _frame(forecasts, "polars").to_native()
    return frame


def _pandas(forecasts: Iterable[Forecast]) -> pd.DataFrame:
    require("pandas", "pandas", "pyarrow", "narwhals")
    import pandas as pd

    table: pa.Table = _frame(forecasts, "pyarrow").to_native()
    return table.to_pandas(types_mapper=pd.ArrowDtype)  # pyright: ignore[reportUnknownMemberType]


def _arrow(forecasts: Iterable[Forecast]) -> pa.Table:
    require("arrow", "pyarrow", "narwhals")
    table: pa.Table = _frame(forecasts, "pyarrow").to_native()
    return table


@cache
def _schema() -> nw.Schema:
    import narwhals as nw

    instant = nw.Datetime("us", "Asia/Taipei")
    return nw.Schema(
        {
            "township_code": nw.String(),
            "township": nw.String(),
            "county": nw.String(),
            "date": nw.Date(),
            "temperature_min": nw.Float64(),
            "temperature_max": nw.Float64(),
            "temperature_sampled_min": nw.Float64(),
            "temperature_sampled_max": nw.Float64(),
            "precipitation_max_probability": nw.Int64(),
            "wind_max_speed": nw.Float64(),
            "wind_max_speed_is_lower_bound": nw.Boolean(),
            "condition": nw.String(),
            "as_of": instant,
            "source_ids": nw.List(nw.String()),
            "source_retrieved_at": nw.List(instant),
            "source_issued_at": nw.List(instant),
            "source_updated_at": nw.List(instant),
            "source_stale": nw.Boolean(),
            "source_partial": nw.Boolean(),
            "sample_count": nw.Int64(),
        }
    )


def _frame(
    forecasts: Iterable[Forecast], backend: Literal["polars", "pyarrow"]
) -> nw.DataFrame[Any]:
    import narwhals as nw

    rows = [
        (
            forecast.location.code,
            forecast.location.name,
            forecast.location.county.label,
            day.date,
            day.temperature.min,
            day.temperature.max,
            day.temperature.sampled_min,
            day.temperature.sampled_max,
            day.precipitation.max_probability,
            day.wind.max_speed,
            day.wind.max_speed_is_lower_bound,
            day.condition.description if day.condition is not None else None,
            forecast.as_of,
            [source.dataset_id for source in day.sources],
            [source.retrieved_at for source in day.sources],
            [source.issued_at for source in day.sources],
            [source.updated_at for source in day.sources],
            any(source.stale for source in day.sources),
            any(source.partial for source in day.sources),
            len(day.periods),
        )
        for forecast in forecasts
        for day in forecast
    ]
    schema = _schema()
    columns = {name: [row[i] for row in rows] for i, name in enumerate(schema)}
    return nw.from_dict(columns, schema=schema, backend=backend)
