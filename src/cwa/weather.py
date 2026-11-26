"""Combine forecasts, current observations, and warnings."""

from typing import Literal, overload

from ._batch import BatchResult
from ._forecast_plan import ErrorMode
from ._weather_models import Weather, WeatherCollection
from .locations import BatchScope, Township, TownshipInput

__all__ = ["Weather", "WeatherCollection", "get", "get_all"]


@overload
def get(location: TownshipInput, *, days: int = 7) -> Weather: ...  # type: ignore[overload-overlap]
@overload
def get(
    location: BatchScope, *, days: int = 7, errors: Literal["raise"] = "raise"
) -> WeatherCollection: ...
@overload
def get(
    location: BatchScope, *, days: int = 7, errors: Literal["collect"]
) -> BatchResult[Township, Weather]: ...
def get(
    location: TownshipInput | BatchScope, *, days: int = 7, errors: ErrorMode = "raise"
) -> Weather | WeatherCollection | BatchResult[Township, Weather]:
    """Get the township forecast, current observation, and active warnings.

    Args:
        location: Township name or object, county, or sequence of locations.
        days: Number of Taiwan calendar dates, from 1 to 7.
        errors: Pass collect for a batch to keep its successes and failures.

    Returns:
        One snapshot or a collection. With errors=collect, returns a BatchResult.

    Raises:
        ValueError: The number of days is outside the supported range.
        BatchError: At least one batch item failed and errors is raise.

    Examples:
        ```python
        from cwa import weather

        result = weather.get("臺北市信義區", days=1)
        ```
    """
    from ._client import CWA

    with CWA() as client:
        if isinstance(location, (str, Township)):
            if errors != "raise":
                raise ValueError("Use a sequence to collect errors.")
            return client.weather.get(location, days=days)
        if errors == "collect":
            return client.weather.get(location, days=days, errors=errors)
        return client.weather.get(location, days=days, errors=errors)


@overload
def get_all(
    *, days: int = 7, errors: Literal["raise"] = "raise"
) -> WeatherCollection: ...
@overload
def get_all(
    *, days: int = 7, errors: Literal["collect"]
) -> BatchResult[Township, Weather]: ...
def get_all(
    *, days: int = 7, errors: ErrorMode = "raise"
) -> WeatherCollection | BatchResult[Township, Weather]:
    """Get weather snapshots for all catalog townships."""
    from ._client import CWA

    with CWA() as client:
        if errors == "collect":
            return client.weather.get_all(days=days, errors=errors)
        return client.weather.get_all(days=days, errors=errors)
