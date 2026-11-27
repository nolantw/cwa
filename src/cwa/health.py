"""Health weather forecasts: heat injury, cold injury and temperature difference."""

from collections.abc import Mapping, Sequence
from typing import Any, cast, overload

from ._health_data import HealthForecast, HealthPeriod
from .locations import Township, TownshipInput

__all__ = [
    "HealthForecast",
    "HealthPeriod",
    "cold_injury",
    "heat_injury",
    "temperature_difference",
]


@overload
def heat_injury(location: None = None) -> tuple[HealthForecast, ...]: ...
@overload
def heat_injury(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    location: TownshipInput,
) -> HealthForecast: ...
@overload
def heat_injury(
    location: Sequence[TownshipInput],
) -> Mapping[Township, HealthForecast]: ...
def heat_injury(
    location: TownshipInput | Sequence[TownshipInput] | None = None,
) -> HealthForecast | Mapping[Township, HealthForecast] | tuple[HealthForecast, ...]:
    """Return five-day, three-hourly heat injury forecasts.

    Examples:
        ```python
        from cwa import health

        result = health.heat_injury("臺北市信義區")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.health.heat_injury
        return cast(
            HealthForecast
            | Mapping[Township, HealthForecast]
            | tuple[HealthForecast, ...],
            fetch(location),
        )


@overload
def cold_injury(
    location: None = None, *, hourly: bool = False
) -> tuple[HealthForecast, ...]: ...
@overload
def cold_injury(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    location: TownshipInput, *, hourly: bool = False
) -> HealthForecast: ...
@overload
def cold_injury(
    location: Sequence[TownshipInput], *, hourly: bool = False
) -> Mapping[Township, HealthForecast]: ...
def cold_injury(
    location: TownshipInput | Sequence[TownshipInput] | None = None,
    *,
    hourly: bool = False,
) -> HealthForecast | Mapping[Township, HealthForecast] | tuple[HealthForecast, ...]:
    """Return cold injury forecasts, daily or three-hourly.

    Examples:
        ```python
        from cwa import health

        result = health.cold_injury("臺北市信義區")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.health.cold_injury
        return cast(
            HealthForecast
            | Mapping[Township, HealthForecast]
            | tuple[HealthForecast, ...],
            fetch(location, hourly=hourly),
        )


@overload
def temperature_difference(
    location: None = None, *, hourly: bool = False
) -> tuple[HealthForecast, ...]: ...
@overload
def temperature_difference(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    location: TownshipInput, *, hourly: bool = False
) -> HealthForecast: ...
@overload
def temperature_difference(
    location: Sequence[TownshipInput], *, hourly: bool = False
) -> Mapping[Township, HealthForecast]: ...
def temperature_difference(
    location: TownshipInput | Sequence[TownshipInput] | None = None,
    *,
    hourly: bool = False,
) -> HealthForecast | Mapping[Township, HealthForecast] | tuple[HealthForecast, ...]:
    """Return temperature difference forecasts, daily or three-hourly.

    Examples:
        ```python
        from cwa import health

        result = health.temperature_difference("臺北市信義區")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        fetch: Any = client.health.temperature_difference
        return cast(
            HealthForecast
            | Mapping[Township, HealthForecast]
            | tuple[HealthForecast, ...],
            fetch(location, hourly=hourly),
        )
