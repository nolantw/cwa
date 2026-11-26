from typing import Literal, overload

from . import _time
from ._alert_data import AlertSet
from ._alert_resource import AlertsResource, AsyncAlertsResource
from ._batch import BatchResult, finish_batch, load_async, load_sync
from ._datasets import AsyncDatasetResource, DatasetResource
from ._forecast_dataset import TownshipForecastDataset
from ._forecast_models import Forecast
from ._forecast_plan import ErrorMode, Plan, Product
from ._observation_data import DEFAULT_AGE, DEFAULT_DISTANCE_KM, Snapshot
from ._source import Retrieved
from ._station_resource import read_snapshot, read_snapshot_async
from ._transport import Settings
from ._weather_models import Weather, WeatherCollection
from .exceptions import (
    CWAError,
    DataValidationError,
    NotFoundError,
    TransportError,
    UpstreamError,
)
from .locations import BatchScope, Township, TownshipInput

_COMPONENT_ERRORS = (DataValidationError, NotFoundError, TransportError, UpstreamError)


def _combine(
    plan: Plan,
    forecasts: dict[Township, Forecast],
    observations: Snapshot,
    alerts: AlertSet,
) -> dict[Township, Weather]:
    return {
        township: Weather(
            township,
            plan.as_of,
            observations.nearest(
                township, plan.as_of, DEFAULT_DISTANCE_KM, DEFAULT_AGE
            ),
            forecast,
            alerts.for_scope(township),
        )
        for township, forecast in forecasts.items()
    }


def _finish(
    plan: Plan, values: dict[Township, Weather], errors: dict[Township, CWAError]
) -> Weather | WeatherCollection | BatchResult[Township, Weather]:
    ordered_errors = {key: errors[key] for key in plan.keys if key in errors}
    return finish_batch(
        plan.scalar, plan.errors, plan.keys, values, ordered_errors, WeatherCollection
    )


class WeatherResource:
    def __init__(
        self, datasets: DatasetResource, settings: Settings, alerts: AlertsResource
    ) -> None:
        self._datasets = datasets
        self._settings = settings
        self._alerts = alerts

    @overload
    def get(self, location: TownshipInput, *, days: int = 7) -> Weather: ...  # type: ignore[overload-overlap]
    @overload
    def get(
        self, location: BatchScope, *, days: int = 7, errors: Literal["raise"] = "raise"
    ) -> WeatherCollection: ...
    @overload
    def get(
        self, location: BatchScope, *, days: int = 7, errors: Literal["collect"]
    ) -> BatchResult[Township, Weather]: ...
    def get(
        self,
        location: TownshipInput | BatchScope,
        *,
        days: int = 7,
        errors: ErrorMode = "raise",
    ) -> Weather | WeatherCollection | BatchResult[Township, Weather]:
        """Combine forecasts, station observations, and active warnings."""
        return self._retrieve(location, days, errors)

    @overload
    def get_all(
        self, *, days: int = 7, errors: Literal["raise"] = "raise"
    ) -> WeatherCollection: ...
    @overload
    def get_all(
        self, *, days: int = 7, errors: Literal["collect"]
    ) -> BatchResult[Township, Weather]: ...
    def get_all(
        self, *, days: int = 7, errors: ErrorMode = "raise"
    ) -> Weather | WeatherCollection | BatchResult[Township, Weather]:
        """Retrieve weather for all catalog townships in code order."""
        return self._retrieve(None, days, errors)

    def _retrieve(
        self, location: TownshipInput | BatchScope | None, days: int, errors: ErrorMode
    ) -> Weather | WeatherCollection | BatchResult[Township, Weather]:
        self._settings.check_open()
        plan = Plan.create(location, days, errors, _time.now())

        def fetch(product: Product) -> Retrieved[TownshipForecastDataset]:
            return self._datasets.retrieve(product)

        data, failed = load_sync(plan.products, fetch, self._settings.max_concurrency)
        forecasts, errors_by_key = plan.outcomes(data, failed)
        values: dict[Township, Weather] = {}
        if forecasts:
            try:
                observations = read_snapshot(self._datasets)
                alerts = self._alerts.read(plan.as_of)
                values = _combine(plan, forecasts, observations, alerts)
            except _COMPONENT_ERRORS as error:
                errors_by_key.update(dict.fromkeys(forecasts, error))
        return _finish(plan, values, errors_by_key)


class AsyncWeatherResource:
    def __init__(
        self,
        datasets: AsyncDatasetResource,
        settings: Settings,
        alerts: AsyncAlertsResource,
    ) -> None:
        self._datasets = datasets
        self._settings = settings
        self._alerts = alerts

    @overload
    async def get(self, location: TownshipInput, *, days: int = 7) -> Weather: ...  # type: ignore[overload-overlap]
    @overload
    async def get(
        self, location: BatchScope, *, days: int = 7, errors: Literal["raise"] = "raise"
    ) -> WeatherCollection: ...
    @overload
    async def get(
        self, location: BatchScope, *, days: int = 7, errors: Literal["collect"]
    ) -> BatchResult[Township, Weather]: ...
    async def get(
        self,
        location: TownshipInput | BatchScope,
        *,
        days: int = 7,
        errors: ErrorMode = "raise",
    ) -> Weather | WeatherCollection | BatchResult[Township, Weather]:
        """Combine forecasts, station observations, and active warnings."""
        return await self._retrieve(location, days, errors)

    @overload
    async def get_all(
        self, *, days: int = 7, errors: Literal["raise"] = "raise"
    ) -> WeatherCollection: ...
    @overload
    async def get_all(
        self, *, days: int = 7, errors: Literal["collect"]
    ) -> BatchResult[Township, Weather]: ...
    async def get_all(
        self, *, days: int = 7, errors: ErrorMode = "raise"
    ) -> Weather | WeatherCollection | BatchResult[Township, Weather]:
        """Retrieve weather for all catalog townships in code order."""
        return await self._retrieve(None, days, errors)

    async def _retrieve(
        self, location: TownshipInput | BatchScope | None, days: int, errors: ErrorMode
    ) -> Weather | WeatherCollection | BatchResult[Township, Weather]:
        self._settings.check_open()
        plan = Plan.create(location, days, errors, _time.now())

        async def fetch(product: Product) -> Retrieved[TownshipForecastDataset]:
            return await self._datasets.retrieve(product)

        data, failed = await load_async(
            plan.products, fetch, self._settings.max_concurrency
        )
        forecasts, errors_by_key = plan.outcomes(data, failed)
        values: dict[Township, Weather] = {}
        if forecasts:
            try:
                observations = await read_snapshot_async(self._datasets)
                alerts = await self._alerts.read(plan.as_of)
                values = _combine(plan, forecasts, observations, alerts)
            except _COMPONENT_ERRORS as error:
                errors_by_key.update(dict.fromkeys(forecasts, error))
        return _finish(plan, values, errors_by_key)
