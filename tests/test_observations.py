from datetime import datetime
from typing import assert_type
from zoneinfo import ZoneInfo

import anyio
import httpx2
import pytest

from cwa import (
    CWA,
    AsyncCWA,
    Coordinates,
    County,
    DirectionKind,
    LocatedObservation,
    NotFoundError,
    Observation,
    Station,
    Township,
    datasets,
)

_AS_OF = datetime(2026, 11, 28, 4, tzinfo=ZoneInfo("Asia/Taipei"))


def _station(identifier: str, longitude: float, stamp: str) -> datasets.JsonValue:
    return {
        "StationName": identifier,
        "StationId": identifier,
        "ObsTime": {"DateTime": stamp},
        "GeoInfo": {
            "Coordinates": [
                {
                    "CoordinateName": "TWD67",
                    "CoordinateFormat": "decimal degrees",
                    "StationLatitude": 25,
                    "StationLongitude": 121,
                },
                {
                    "CoordinateName": "WGS84",
                    "CoordinateFormat": "decimal degrees",
                    "StationLatitude": 25.034,
                    "StationLongitude": longitude,
                },
            ],
            "StationAltitude": "13.5",
            "CountyCode": "63000",
            "TownCode": "63000020",
        },
        "WeatherElement": {
            "AirTemperature": "-2",
            "RelativeHumidity": "-99",
            "AirPressure": "1015",
            "WindSpeed": "1.1",
            "WindDirection": "990",
            "Now": {"Precipitation": "T"},
        },
    }


def observation_response(request: httpx2.Request) -> httpx2.Response:
    assert request.url.path.endswith("/O-A0001-001")
    return httpx2.Response(
        200,
        json={
            "success": True,
            "records": {
                "Station": [
                    _station("OLD", 121.5645, "2026-11-28T00:00:00+08:00"),
                    _station("FRESH", 121.5745, "2026-11-28T03:00:00+08:00"),
                    _station("MISSING", 121.5845, "-99"),
                ]
            },
        },
    )


def test_station_catalog_and_latest(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: _AS_OF)
    center = Coordinates(latitude=25.034, longitude=121.5645)
    with (
        httpx2.Client(transport=httpx2.MockTransport(observation_response)) as http,
        CWA("example", http_client=http) as client,
    ):
        station = assert_type(client.stations.get("FRESH"), Station)
        assert station.township is Township.TAIPEI.XINYI
        assert station.elevation_m == 13.5
        assert station.coordinates == Coordinates(latitude=25.034, longitude=121.5745)
        assert [item.id for item in client.stations.list(county=County.TAIPEI)] == [
            "FRESH",
            "MISSING",
            "OLD",
        ]
        closest, next_closest = client.stations.nearest(center, limit=2)
        assert closest.station.id == "OLD"
        assert closest.distance_km == 0
        (colocated,) = client.stations.nearest(center, max_distance_km=0)
        assert colocated.station.id == closest.station.id
        assert 1 <= next_closest.distance_km <= 1.1
        latest = assert_type(client.observations.latest(station), Observation | None)
        assert latest is not None
        assert latest.temperature == -2
        assert latest.humidity is None
        assert latest.pressure == 1015
        assert latest.wind.direction.kind is DirectionKind.VARIABLE
        assert latest.precipitation.trace
        assert latest.precipitation.millimetres is None
        assert latest.precipitation.start.hour == 0
        assert latest.precipitation.end == latest.observed_at
        assert client.observations.latest("MISSING") is None
        stale = client.observations.latest("OLD")
        assert stale is not None and stale.source.stale
        with pytest.raises(NotFoundError):
            client.observations.latest("UNKNOWN")


def test_async_batch_uses_one_feed_and_skips_stale_stations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: _AS_OF)

    async def run() -> None:
        calls = 0

        def respond(request: httpx2.Request) -> httpx2.Response:
            nonlocal calls
            calls += 1
            return observation_response(request)

        center = Coordinates(latitude=25.034, longitude=121.5645)
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(respond)) as http:
            async with AsyncCWA("example", http_client=http) as client:
                results = await client.observations.nearest(
                    [center, center, "臺北市信義區"]
                )
                assert tuple(results) == (center, Township.TAIPEI.XINYI)
                fresh = results[center]
                assert fresh is not None and fresh.station.id == "FRESH"
                assert calls == 1
                old = assert_type(
                    await client.observations.nearest(center, max_age=None),
                    LocatedObservation | None,
                )
                assert old is not None and old.station.id == "OLD"
                assert (
                    await client.observations.nearest(center, max_distance_km=0.1)
                    is None
                )
                assert not await client.observations.nearest([])
                assert calls == 3

    anyio.run(run)
