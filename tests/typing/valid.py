from collections.abc import Mapping
from typing import assert_type

from cwa import (
    CWA,
    AlertSet,
    AsyncCWA,
    BatchResult,
    Coordinates,
    County,
    Forecast,
    ForecastCollection,
    LocatedObservation,
    Township,
    Weather,
    datasets,
    forecast,
)


def forecast_return_types(client: CWA) -> None:
    xinyi = assert_type(Township.TAIPEI.XINYI, Township)
    assert_type(forecast.get("臺北市信義區"), Forecast)
    assert_type(client.forecast.get(xinyi), Forecast)
    assert_type(client.forecast.get(County.TAIPEI), ForecastCollection)
    assert_type(
        client.forecast.get([xinyi, Township.KAOHSIUNG.ZUOYING], errors="collect"),
        BatchResult[Township, Forecast],
    )
    assert_type(client.weather.get(xinyi), Weather)
    assert_type(client.alerts.active(xinyi), AlertSet)


async def async_return_types(client: AsyncCWA) -> None:
    townships = [Township.TAIPEI.XINYI, Township.HUALIEN.HUALIEN]
    assert_type(
        await client.observations.nearest(townships),
        Mapping[Township | Coordinates, LocatedObservation | None],
    )
    assert_type(
        await client.datasets.get(datasets.NATIONWIDE_TOWNSHIP_3_DAY),
        datasets.TownshipForecastDataset,
    )
