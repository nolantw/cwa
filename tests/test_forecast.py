import sys
from collections import Counter
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import assert_type
from zoneinfo import ZoneInfo

import anyio
import httpx2
import pytest

from cwa import (
    CWA,
    AsyncCWA,
    BatchError,
    BatchResult,
    County,
    Forecast,
    ForecastCollection,
    LowerBound,
    MissingDependencyError,
    NotFoundError,
    Township,
    WindForecast,
    datasets,
)

_START = datetime(2026, 11, 28, tzinfo=ZoneInfo("Asia/Taipei"))
_LONG = {pair[1].id for pair in datasets.COUNTY_FORECASTS.values()}


def forecast_payload(
    county: County,
    identifier: str,
    extra: Callable[[Township], list[datasets.JsonValue]] = lambda _: [],
) -> datasets.JsonValue:
    return {
        "success": "true",
        "records": {
            "Locations": [
                {
                    "LocationsName": county.label,
                    "Dataid": identifier.removeprefix("F-"),
                    "Location": [
                        {
                            "LocationName": town.name,
                            "Geocode": town.code,
                            # The one-week product carries no hourly samples.
                            "WeatherElement": []
                            if identifier in _LONG
                            else [
                                {
                                    "ElementName": "溫度",
                                    "Time": [
                                        {
                                            "DataTime": "2026-11-28T00:00:00",
                                            "ElementValue": [{"Temperature": "-2"}],
                                        },
                                        {
                                            "DataTime": "2026-11-28T03:00:00",
                                            "ElementValue": [{"Temperature": "2"}],
                                        },
                                    ],
                                },
                                {
                                    "ElementName": "3小時降雨機率",
                                    "Time": [
                                        {
                                            "StartTime": "2026-11-28T00:00:00",
                                            "EndTime": "2026-11-28T03:00:00",
                                            "ElementValue": [
                                                {"ProbabilityOfPrecipitation": "0"}
                                            ],
                                        }
                                    ],
                                },
                                *extra(town),
                            ],
                        }
                        for town in county.townships
                    ],
                }
            ]
        },
    }


def test_mixed_batch_and_calendar_views(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: _START)
    calls: list[str] = []
    counties = {
        product.id: county
        for county, pair in datasets.COUNTY_FORECASTS.items()
        for product in pair
    }

    def respond(request: httpx2.Request) -> httpx2.Response:
        identifier = request.url.path.rsplit("/", 1)[1]
        calls.append(identifier)
        return httpx2.Response(
            200, json=forecast_payload(counties[identifier], identifier)
        )

    town = Township.TAIPEI.XINYI
    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        result = assert_type(
            client.forecast.get([town, County.KAOHSIUNG, "臺北市信義區"], days=3),
            ForecastCollection,
        )
        assert tuple(result) == (town, *County.KAOHSIUNG.townships)
        assert Counter(calls) == dict.fromkeys(
            ("F-D0047-061", "F-D0047-063", "F-D0047-065", "F-D0047-067"), 1
        )
        current = assert_type(client.forecast.get("台北市信義區", days=3), Forecast)
        assert current == result[town]
        assert current.tomorrow is None
        assert current.today is not None
        assert current.today.temperature.min is None
        assert current.today.temperature.sampled_min == -2
        assert current.today.precipitation.max_probability == 0
        assert current.temperature.mean() == 0
        assert current[0] == current.today
        assert current[:] == current.days
        one_am = current.at(_START + timedelta(hours=1))
        assert one_am is not None
        assert [item.element for item in one_am.periods] == ["3小時降雨機率"]
        at_end = current.at(_START + timedelta(hours=3))
        assert at_end is not None
        assert tuple(item.element for item in at_end.periods) == ("溫度",)
        window = current.between(
            _START + timedelta(hours=1), _START + timedelta(hours=3)
        )
        assert len(window.periods) == 1
        assert window.periods[0].sample.start == _START
        assert window.temperature.mean() is None
        assert current.at(_START.replace(tzinfo=None)) == current.at(_START)
        assert not client.forecast.get([], days=1)
        assert len(calls) == 6


def test_all_groups_once_per_county(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: _START)
    calls: list[str] = []
    counties = {
        product.id: county
        for county, pair in datasets.COUNTY_FORECASTS.items()
        for product in pair
    }

    def respond(request: httpx2.Request) -> httpx2.Response:
        identifier = request.url.path.rsplit("/", 1)[1]
        calls.append(identifier)
        return httpx2.Response(
            200, json=forecast_payload(counties[identifier], identifier)
        )

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        result = client.forecast.get_all(days=2)
    assert len(result) == 368
    assert Counter(calls) == dict.fromkeys(counties, 1)
    assert [town.code for town in result] == sorted(town.code for town in result)


def test_async_shared_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: _START)

    async def run() -> None:
        def respond(request: httpx2.Request) -> httpx2.Response:
            identifier = request.url.path.rsplit("/", 1)[1]
            if identifier in ("F-D0047-061", "F-D0047-063"):
                return httpx2.Response(
                    200, json=forecast_payload(County.TAIPEI, identifier)
                )
            return httpx2.Response(404)

        town = Township.TAIPEI.XINYI
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(respond)) as http:
            async with AsyncCWA("example", http_client=http) as client:
                result = assert_type(
                    await client.forecast.get(
                        [County.KAOHSIUNG, town], days=3, errors="collect"
                    ),
                    BatchResult[Township, Forecast],
                )
                assert not result.complete
                assert tuple(result.successes) == (town,)
                assert tuple(result.failures) == County.KAOHSIUNG.townships
                assert all(
                    failure.kind is NotFoundError
                    for failure in result.failures.values()
                )
                with pytest.raises(BatchError) as raised:
                    await client.forecast.get([County.KAOHSIUNG, town], days=3)
                assert raised.value.completed == (town,)
                with pytest.raises(ValueError, match="between"):
                    await client.forecast.get(town, days=8)

    anyio.run(run)


def _single_and_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Forecast, ForecastCollection]:
    monkeypatch.setattr("cwa._time.now", lambda: _START)

    def respond(request: httpx2.Request) -> httpx2.Response:
        identifier = request.url.path.rsplit("/", 1)[1]
        return httpx2.Response(200, json=forecast_payload(County.TAIPEI, identifier))

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        return client.forecast.get(Township.TAIPEI.XINYI, days=1), client.forecast.get(
            [], days=1
        )


def test_polars_export(monkeypatch: pytest.MonkeyPatch) -> None:
    pl = pytest.importorskip("polars")
    single, empty = _single_and_empty(monkeypatch)
    frame = single.to_polars()
    assert empty.to_polars().schema == frame.schema
    assert frame.height == len(single)
    assert frame.schema["date"] == pl.Date
    assert frame.schema["as_of"] == pl.Datetime("us", "Asia/Taipei")
    assert frame["source_ids"].to_list()[0] == ["F-D0047-061"]
    assert frame["as_of"][0] == _START


def test_arrow_export(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("pyarrow")
    single, empty = _single_and_empty(monkeypatch)
    table = single.to_arrow()
    assert table.schema.equals(empty.to_arrow().schema)
    assert table.num_rows == len(single)
    assert table.column("as_of").to_pylist() == [_START]
    assert empty.to_arrow().num_rows == 0


def test_backends_export_the_same_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    pl = pytest.importorskip("polars")
    pytest.importorskip("pyarrow")
    single, _ = _single_and_empty(monkeypatch)
    frame = pl.from_arrow(single.to_arrow())
    assert isinstance(frame, pl.DataFrame)
    assert frame.equals(single.to_polars())


def test_pandas_export(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("pandas")
    single, empty = _single_and_empty(monkeypatch)
    assert single.to_pandas().dtypes.equals(empty.to_pandas().dtypes)
    assert single.to_pandas()["temperature_max"].isna().all()
    assert single.to_pandas()["as_of"].iloc[0] == _START


def test_missing_export_extras(monkeypatch: pytest.MonkeyPatch) -> None:
    with CWA("example") as client:
        empty = client.forecast.get([], days=1)

    monkeypatch.setitem(sys.modules, "polars", None)
    monkeypatch.setitem(sys.modules, "pyarrow", None)
    monkeypatch.setitem(sys.modules, "pandas", None)
    with pytest.raises(MissingDependencyError, match=r"cwa\[polars\]"):
        empty.to_polars()
    with pytest.raises(MissingDependencyError, match=r"cwa\[arrow\]"):
        empty.to_arrow()
    with pytest.raises(MissingDependencyError, match=r"cwa\[pandas\]"):
        empty.to_pandas()


def test_wind_lower_bounds_are_not_exact(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: _START)

    def wind(town: Township) -> list[datasets.JsonValue]:
        speeds: list[datasets.JsonValue] = [
            {"DataTime": "2026-11-28T00:00:00", "ElementValue": [{"WindSpeed": "12"}]}
        ]
        if town is Township.TAIPEI.XINYI:
            speeds.append(
                {
                    "DataTime": "2026-11-28T03:00:00",
                    "ElementValue": [{"WindSpeed": ">= 11", "BeaufortScale": ">= 6"}],
                }
            )
        return [{"ElementName": "風速", "Time": speeds}]

    def respond(request: httpx2.Request) -> httpx2.Response:
        identifier = request.url.path.rsplit("/", 1)[1]
        return httpx2.Response(
            200, json=forecast_payload(County.TAIPEI, identifier, wind)
        )

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        forecasts = client.forecast.get(
            [Township.TAIPEI.XINYI, Township.TAIPEI.DA_AN], days=1
        )

    bounded = forecasts[Township.TAIPEI.XINYI].days[0].wind
    exact = forecasts[Township.TAIPEI.DA_AN].days[0].wind
    assert bounded == WindForecast(12.0, max_speed_is_lower_bound=True)
    assert exact == WindForecast(12.0)
    assert LowerBound(11.0) in (
        period.sample.value
        for period in forecasts[Township.TAIPEI.XINYI].days[0].periods
    )
    pytest.importorskip("polars")
    frame = forecasts.to_polars()
    assert frame["wind_max_speed_is_lower_bound"].to_list() == [True, False]


def test_exports_need_narwhals(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("pyarrow")
    single, _ = _single_and_empty(monkeypatch)
    monkeypatch.setitem(sys.modules, "narwhals", None)
    with pytest.raises(MissingDependencyError, match=r"cwa\[arrow\]"):
        single.to_arrow()
