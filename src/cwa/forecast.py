"""Retrieve and inspect township forecasts."""

from collections.abc import Mapping, Sequence
from typing import Any, Literal, cast, overload

from ._batch import BatchResult
from ._county_forecast import CountyForecast, CountyPeriod
from ._domain_select import CountyInput
from ._forecast_models import (
    DayForecast,
    Forecast,
    ForecastAtTime,
    ForecastCollection,
    ForecastPeriod,
    ForecastSample,
    LowerBound,
    NumericSeries,
    PrecipitationForecast,
    TemperatureRange,
    WeatherCondition,
    WindForecast,
)
from ._forecast_plan import ErrorMode
from .locations import BatchScope, County, Township, TownshipInput

__all__ = [
    "CountyForecast",
    "CountyPeriod",
    "DayForecast",
    "Forecast",
    "ForecastAtTime",
    "ForecastCollection",
    "ForecastPeriod",
    "ForecastSample",
    "LowerBound",
    "NumericSeries",
    "PrecipitationForecast",
    "TemperatureRange",
    "WeatherCondition",
    "WindForecast",
    "county",
    "get",
    "get_all",
]


@overload
def get(location: TownshipInput, *, days: int = 7) -> Forecast: ...  # type: ignore[overload-overlap]
@overload
def get(
    location: BatchScope, *, days: int = 7, errors: Literal["raise"] = "raise"
) -> ForecastCollection: ...
@overload
def get(
    location: BatchScope, *, days: int = 7, errors: Literal["collect"]
) -> BatchResult[Township, Forecast]: ...
def get(
    location: TownshipInput | BatchScope, *, days: int = 7, errors: ErrorMode = "raise"
) -> Forecast | ForecastCollection | BatchResult[Township, Forecast]:
    """Get forecasts for a township, county, or sequence of locations.

    Args:
        location: Township name or object, county, or sequence of locations.
        days: Number of Taiwan calendar dates, from 1 to 7.
        errors: Pass collect for a batch to keep its successes and failures.

    Returns:
        One forecast or a collection. With errors=collect, returns a BatchResult.

    Raises:
        ValueError: The number of days is outside the supported range.
        BatchError: At least one batch item failed and errors is raise.

    Examples:
        ```python
        from cwa import forecast

        result = forecast.get("臺北市信義區", days=3)
        ```
    """
    from ._client import CWA

    with CWA() as client:
        if isinstance(location, (str, Township)):
            if errors != "raise":
                raise ValueError("Use a sequence to collect errors.")
            return client.forecast.get(location, days=days)
        if errors == "collect":
            return client.forecast.get(location, days=days, errors=errors)
        return client.forecast.get(location, days=days, errors=errors)


@overload
def get_all(
    *, days: int = 7, errors: Literal["raise"] = "raise"
) -> ForecastCollection: ...
@overload
def get_all(
    *, days: int = 7, errors: Literal["collect"]
) -> BatchResult[Township, Forecast]: ...
def get_all(
    *, days: int = 7, errors: ErrorMode = "raise"
) -> ForecastCollection | BatchResult[Township, Forecast]:
    """Get forecasts for all catalog townships."""
    from ._client import CWA

    with CWA() as client:
        if errors == "collect":
            return client.forecast.get_all(days=days, errors=errors)
        return client.forecast.get_all(days=days, errors=errors)


@overload
def county(county: None = None) -> tuple[CountyForecast, ...]: ...
@overload
def county(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    county: CountyInput,
) -> CountyForecast: ...
@overload
def county(county: Sequence[CountyInput]) -> Mapping[County, CountyForecast]: ...
def county(
    county: CountyInput | Sequence[CountyInput] | None = None,
) -> CountyForecast | Mapping[County, CountyForecast] | tuple[CountyForecast, ...]:
    """Return the 36-hour county forecast in 12-hour periods.

    Examples:
        ```python
        from cwa import forecast

        result = forecast.county("臺北市")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.forecast.county
        return cast(
            CountyForecast
            | Mapping[County, CountyForecast]
            | tuple[CountyForecast, ...],
            fetch(county),
        )
