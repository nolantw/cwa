from types import TracebackType
from typing import Self

import httpx2

from ._alert_resource import AlertsResource, AsyncAlertsResource
from ._cyclone_resource import AsyncTyphoonsResource, TyphoonsResource
from ._datasets import AsyncDatasetResource, DatasetResource
from ._domain_resources import (
    AstronomyResource,
    AsyncAstronomyResource,
    AsyncClimateResource,
    AsyncHealthResource,
    AsyncMarineResource,
    AsyncTsunamisResource,
    ClimateResource,
    HealthResource,
    MarineResource,
    TsunamisResource,
)
from ._earthquake_resource import AsyncEarthquakesResource, EarthquakesResource
from ._forecast_resource import AsyncForecastResource, ForecastResource
from ._station_resource import (
    AsyncObservationsResource,
    AsyncStationsResource,
    ObservationsResource,
    StationsResource,
)
from ._transport import (
    AsyncTransport,
    Settings,
    SyncTransport,
    async_client,
    sync_client,
)
from ._weather_resource import AsyncWeatherResource, WeatherResource


class CWA:
    """Synchronous client for CWA Open Data.

    Set CWA_API_KEY or pass api_key. Use with to close the SDK client.
    Responses are cached in memory per client unless cache is False.
    A client passed as http_client is neither cached nor closed by the SDK.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        timeout: float | None = None,
        retries: int = 3,
        cache: bool | None = None,
        max_concurrency: int = 8,
        http_client: httpx2.Client | None = None,
    ) -> None:
        settings = Settings(
            api_key,
            timeout,
            retries,
            cache,
            max_concurrency,
            borrowed=http_client is not None,
        )
        client = (
            sync_client(settings.timeout, cache=settings.cache)
            if http_client is None
            else http_client
        )
        self._transport = SyncTransport(settings, client, owned=http_client is None)
        self.datasets = DatasetResource(self._transport)
        self.forecast = ForecastResource(self.datasets, settings)
        self.alerts = AlertsResource(self.datasets, settings)
        self.weather = WeatherResource(self.datasets, settings, self.alerts)
        self.typhoons = TyphoonsResource(self.datasets)
        self.earthquakes = EarthquakesResource(self.datasets)
        self.stations = StationsResource(self.datasets, settings)
        self.observations = ObservationsResource(self.datasets, settings)
        self.tsunamis = TsunamisResource(self.datasets)
        self.marine = MarineResource(self.datasets)
        self.astronomy = AstronomyResource(self.datasets)
        self.health = HealthResource(self.datasets)
        self.climate = ClimateResource(self.datasets)

    def __enter__(self) -> Self:
        self._transport.settings.check_open()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        """Close the client and release its HTTP resources."""
        self._transport.close()


class AsyncCWA:
    """Asynchronous client for CWA Open Data.

    Set CWA_API_KEY or pass api_key. Use async with to close the SDK client.
    Responses are cached in memory per client unless cache is False.
    A client passed as http_client is neither cached nor closed by the SDK.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        timeout: float | None = None,
        retries: int = 3,
        cache: bool | None = None,
        max_concurrency: int = 8,
        http_client: httpx2.AsyncClient | None = None,
    ) -> None:
        settings = Settings(
            api_key,
            timeout,
            retries,
            cache,
            max_concurrency,
            borrowed=http_client is not None,
        )
        client = (
            async_client(settings.timeout, cache=settings.cache)
            if http_client is None
            else http_client
        )
        self._transport = AsyncTransport(settings, client, owned=http_client is None)
        self.datasets = AsyncDatasetResource(self._transport)
        self.forecast = AsyncForecastResource(self.datasets, settings)
        self.alerts = AsyncAlertsResource(self.datasets, settings)
        self.weather = AsyncWeatherResource(self.datasets, settings, self.alerts)
        self.typhoons = AsyncTyphoonsResource(self.datasets)
        self.earthquakes = AsyncEarthquakesResource(self.datasets)
        self.stations = AsyncStationsResource(self.datasets, settings)
        self.observations = AsyncObservationsResource(self.datasets, settings)
        self.tsunamis = AsyncTsunamisResource(self.datasets)
        self.marine = AsyncMarineResource(self.datasets)
        self.astronomy = AsyncAstronomyResource(self.datasets)
        self.health = AsyncHealthResource(self.datasets)
        self.climate = AsyncClimateResource(self.datasets)

    async def __aenter__(self) -> Self:
        self._transport.settings.check_open()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the client and release its HTTP resources."""
        await self._transport.aclose()
