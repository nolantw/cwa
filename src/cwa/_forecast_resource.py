from typing import Literal, overload

from . import _time
from ._batch import BatchResult, load_async, load_sync
from ._datasets import AsyncDatasetResource, DatasetResource
from ._domain_resources import AsyncForecastExtras, ForecastExtras
from ._forecast_dataset import TownshipForecastDataset
from ._forecast_models import Forecast, ForecastCollection
from ._forecast_plan import ErrorMode, Plan, Product
from ._source import Retrieved
from ._transport import Settings
from .locations import BatchScope, Township, TownshipInput


class ForecastResource(ForecastExtras):
    def __init__(self, datasets: DatasetResource, settings: Settings) -> None:
        self._datasets = datasets
        self._settings = settings

    @overload
    def get(self, location: TownshipInput, *, days: int = 7) -> Forecast: ...  # type: ignore[overload-overlap]
    @overload
    def get(
        self, location: BatchScope, *, days: int = 7, errors: Literal["raise"] = "raise"
    ) -> ForecastCollection: ...
    @overload
    def get(
        self, location: BatchScope, *, days: int = 7, errors: Literal["collect"]
    ) -> BatchResult[Township, Forecast]: ...
    def get(
        self,
        location: TownshipInput | BatchScope,
        *,
        days: int = 7,
        errors: ErrorMode = "raise",
    ) -> Forecast | ForecastCollection | BatchResult[Township, Forecast]:
        """Retrieve available Taiwan calendar days for a township or a batch."""
        return self._retrieve(location, days, errors)

    @overload
    def get_all(
        self, *, days: int = 7, errors: Literal["raise"] = "raise"
    ) -> ForecastCollection: ...
    @overload
    def get_all(
        self, *, days: int = 7, errors: Literal["collect"]
    ) -> BatchResult[Township, Forecast]: ...
    def get_all(
        self, *, days: int = 7, errors: ErrorMode = "raise"
    ) -> Forecast | ForecastCollection | BatchResult[Township, Forecast]:
        """Retrieve forecasts for all catalog townships in code order."""
        return self._retrieve(None, days, errors)

    def _retrieve(
        self, location: TownshipInput | BatchScope | None, days: int, errors: ErrorMode
    ) -> Forecast | ForecastCollection | BatchResult[Township, Forecast]:
        self._settings.check_open()
        plan = Plan.create(location, days, errors, _time.now())

        def fetch(product: Product) -> Retrieved[TownshipForecastDataset]:
            return self._datasets.retrieve(product)

        data, failed = load_sync(plan.products, fetch, self._settings.max_concurrency)
        return plan.normalize(data, failed)


class AsyncForecastResource(AsyncForecastExtras):
    def __init__(self, datasets: AsyncDatasetResource, settings: Settings) -> None:
        self._datasets = datasets
        self._settings = settings

    @overload
    async def get(self, location: TownshipInput, *, days: int = 7) -> Forecast: ...  # type: ignore[overload-overlap]
    @overload
    async def get(
        self, location: BatchScope, *, days: int = 7, errors: Literal["raise"] = "raise"
    ) -> ForecastCollection: ...
    @overload
    async def get(
        self, location: BatchScope, *, days: int = 7, errors: Literal["collect"]
    ) -> BatchResult[Township, Forecast]: ...
    async def get(
        self,
        location: TownshipInput | BatchScope,
        *,
        days: int = 7,
        errors: ErrorMode = "raise",
    ) -> Forecast | ForecastCollection | BatchResult[Township, Forecast]:
        """Retrieve available Taiwan calendar days for a township or a batch."""
        return await self._retrieve(location, days, errors)

    @overload
    async def get_all(
        self, *, days: int = 7, errors: Literal["raise"] = "raise"
    ) -> ForecastCollection: ...
    @overload
    async def get_all(
        self, *, days: int = 7, errors: Literal["collect"]
    ) -> BatchResult[Township, Forecast]: ...
    async def get_all(
        self, *, days: int = 7, errors: ErrorMode = "raise"
    ) -> Forecast | ForecastCollection | BatchResult[Township, Forecast]:
        """Retrieve forecasts for all catalog townships in code order."""
        return await self._retrieve(None, days, errors)

    async def _retrieve(
        self, location: TownshipInput | BatchScope | None, days: int, errors: ErrorMode
    ) -> Forecast | ForecastCollection | BatchResult[Township, Forecast]:
        self._settings.check_open()
        plan = Plan.create(location, days, errors, _time.now())

        async def fetch(product: Product) -> Retrieved[TownshipForecastDataset]:
            return await self._datasets.retrieve(product)

        data, failed = await load_async(
            plan.products, fetch, self._settings.max_concurrency
        )
        return plan.normalize(data, failed)
