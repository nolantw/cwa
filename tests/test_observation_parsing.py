from collections.abc import Generator, Mapping
from contextlib import contextmanager
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import anyio
import httpx2
import pytest

from cwa import (
    CWA,
    AsyncCWA,
    BatchError,
    County,
    DataValidationError,
    DirectionKind,
    NotFoundError,
    Township,
    UpstreamError,
)
from cwa.datasets import JsonValue

_AS_OF = datetime(2026, 11, 28, 4, tzinfo=ZoneInfo("Asia/Taipei"))
XINYI = Township.TAIPEI.XINYI


def _record(
    identifier: str = "466920",
    stamp: str = "2026-11-28T03:00:00+08:00",
    *,
    coordinate: str = "WGS84",
    readings: Mapping[str, JsonValue] | None = None,
) -> JsonValue:
    elements: dict[str, JsonValue] = {
        "AirTemperature": "18.5",
        "RelativeHumidity": "70",
        "AirPressure": "1012.3",
        "WindSpeed": "2.0",
        "WindDirection": "90",
        "Now": {"Precipitation": "0.0"},
        "Weather": "陰",
    }
    elements.update(readings or {})
    return {
        "StationName": "臺北",
        "StationId": identifier,
        "ObsTime": {"DateTime": stamp},
        "GeoInfo": {
            "Coordinates": [
                {
                    "CoordinateName": coordinate,
                    "CoordinateFormat": "decimal degrees",
                    "StationLatitude": 25.0377,
                    "StationLongitude": 121.5149,
                }
            ],
            "StationAltitude": "6.3",
            "CountyCode": "63000",
            "TownCode": "63000050",
        },
        "WeatherElement": elements,
    }


def _body(*records: JsonValue) -> JsonValue:
    return {"success": "true", "records": {"Station": list(records)}}


@contextmanager
def _client(monkeypatch: pytest.MonkeyPatch, body: JsonValue) -> Generator[CWA]:
    monkeypatch.setattr("cwa._time.now", lambda: _AS_OF)
    with (
        httpx2.Client(
            transport=httpx2.MockTransport(lambda _: httpx2.Response(200, json=body))
        ) as http,
        CWA("key", http_client=http) as client,
    ):
        yield client


@pytest.mark.parametrize(
    ("direction", "kind", "degrees"),
    [
        ("0", DirectionKind.CALM, None),
        ("990", DirectionKind.VARIABLE, None),
        ("-99", DirectionKind.UNKNOWN, None),
        ("X", DirectionKind.UNKNOWN, None),
        ("360", DirectionKind.DEGREES, 360.0),
        ("22.5", DirectionKind.DEGREES, 22.5),
    ],
)
def test_wind_directions(
    monkeypatch: pytest.MonkeyPatch,
    direction: str,
    kind: DirectionKind,
    degrees: float | None,
) -> None:
    with _client(
        monkeypatch, _body(_record(readings={"WindDirection": direction}))
    ) as client:
        observation = client.observations.latest("466920")
    assert observation is not None
    assert observation.wind.direction.kind is kind
    assert observation.wind.direction.degrees == degrees


def test_reported_values_and_units(monkeypatch: pytest.MonkeyPatch) -> None:
    body = _body(_record(readings={"Now": {"Precipitation": "2.5"}, "Weather": "X"}))
    with _client(monkeypatch, body) as client:
        observation = client.observations.latest("466920")
        located = client.observations.nearest(XINYI)
    assert observation is not None
    assert (observation.temperature, observation.humidity, observation.pressure) == (
        18.5,
        70,
        1012.3,
    )
    assert observation.wind.speed == 2
    assert observation.precipitation.millimetres == 2.5
    assert not observation.precipitation.trace
    assert observation.condition is None
    assert observation.station.township is Township.TAIPEI.ZHONGZHENG
    assert observation.station.elevation_m == 6.3
    assert located is not None
    assert located.observed_at == observation.observed_at
    assert located.temperature == observation.temperature
    assert located.station == observation.station


@pytest.mark.parametrize(
    "readings",
    [
        {"WindDirection": "400"},
        {"WindDirection": "-5"},
        {"RelativeHumidity": "101"},
        {"AirTemperature": "nan"},
        {"WindSpeed": "-1"},
        {"Now": {"Precipitation": "-2"}},
    ],
)
def test_invalid_readings_reject_the_feed(
    monkeypatch: pytest.MonkeyPatch, readings: dict[str, JsonValue]
) -> None:
    with _client(monkeypatch, _body(_record(readings=readings))) as client:
        with pytest.raises(DataValidationError, match="invalid station 466920"):
            client.observations.latest("466920")


def test_stations_need_wgs84_coordinates(monkeypatch: pytest.MonkeyPatch) -> None:
    with _client(monkeypatch, _body(_record(coordinate="TWD67"))) as client:
        with pytest.raises(DataValidationError, match="invalid station"):
            client.stations.list()


def test_repeated_station_records(monkeypatch: pytest.MonkeyPatch) -> None:
    newer = _record(
        stamp="2026-11-28T03:00:00+08:00", readings={"AirTemperature": "19"}
    )
    older = _record(
        stamp="2026-11-28T02:00:00+08:00", readings={"AirTemperature": "17"}
    )
    missing = _record(stamp="-99")
    with _client(monkeypatch, _body(older, newer, older, missing, newer)) as client:
        observation = client.observations.latest("466920")
    assert observation is not None
    assert observation.temperature == 19

    conflicting = _record(readings={"AirTemperature": "20"})
    with _client(monkeypatch, _body(newer, conflicting)) as client:
        with pytest.raises(DataValidationError, match="conflicting station 466920"):
            client.observations.latest("466920")


def test_station_lookup_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    with _client(monkeypatch, _body(_record())) as client:
        with pytest.raises(NotFoundError, match="UNKNOWN"):
            client.stations.get("UNKNOWN")
        with pytest.raises(BatchError) as raised:
            client.stations.get(["466920", "UNKNOWN"])
        assert tuple(raised.value.failures) == ("UNKNOWN",)
        assert raised.value.completed == ("466920",)
        with pytest.raises(ValueError, match="station identifier"):
            client.observations.latest(" ")
        with pytest.raises(ValueError, match="max_age"):
            client.observations.nearest(XINYI, max_age=timedelta(minutes=-1))
        assert client.observations.latest([]) == {}
        assert client.observations.nearest([]) == {}
        assert client.stations.get([]) == {}
        assert client.stations.list(county=County.HUALIEN) == ()


def test_feed_failures_in_scalar_and_batch_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: _AS_OF)
    with (
        httpx2.Client(
            transport=httpx2.MockTransport(lambda _: httpx2.Response(400))
        ) as http,
        CWA("key", http_client=http) as client,
    ):
        with pytest.raises(UpstreamError):
            client.observations.latest("466920")
        with pytest.raises(BatchError) as raised:
            client.observations.latest(["466920", "466910"])
    assert tuple(raised.value.failures) == ("466920", "466910")
    assert raised.value.completed == ()


def test_async_station_and_observation_queries(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: _AS_OF)
    body = _body(_record(), _record("466910", readings={"AirTemperature": "15"}))

    async def run() -> None:
        transport = httpx2.MockTransport(lambda _: httpx2.Response(200, json=body))
        async with httpx2.AsyncClient(transport=transport) as http:
            async with AsyncCWA("key", http_client=http) as client:
                station = await client.stations.get("466920")
                assert station.name == "臺北"
                assert tuple(await client.stations.get(["466910", "466920"])) == (
                    "466910",
                    "466920",
                )
                assert [item.id for item in await client.stations.list()] == [
                    "466910",
                    "466920",
                ]
                (nearest,) = await client.stations.nearest(XINYI)
                assert nearest.station.id in {"466910", "466920"}
                latest = await client.observations.latest(station)
                assert latest is not None
                assert latest.temperature == 18.5
                batch = await client.observations.latest(["466910"])
                assert batch["466910"] is not None
                assert batch["466910"].temperature == 15
                assert await client.observations.latest([]) == {}
                current = await client.observations.nearest([XINYI])
                assert tuple(current) == (XINYI,)
                assert await client.observations.nearest([]) == {}

    anyio.run(run)
