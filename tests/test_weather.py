from collections import Counter
from typing import assert_type

import httpx2
import pytest

from cwa import (
    CWA,
    AlertType,
    AsyncCWA,
    BatchResult,
    County,
    NotFoundError,
    Township,
    Weather,
)
from tests.test_alerts import ALERT_AS_OF, alert_response
from tests.test_forecast import forecast_payload
from tests.test_observations import observation_response


def _respond(request: httpx2.Request) -> httpx2.Response:
    identifier = request.url.path.rsplit("/", 1)[1]
    if identifier in ("F-D0047-061", "F-D0047-063"):
        return httpx2.Response(200, json=forecast_payload(County.TAIPEI, identifier))
    if identifier in ("F-D0047-065", "F-D0047-067"):
        return httpx2.Response(200, json=forecast_payload(County.KAOHSIUNG, identifier))
    if identifier == "O-A0001-001":
        return observation_response(request)
    if identifier.startswith("W-"):
        return alert_response(request)
    return httpx2.Response(404)


def test_weather_shares_upstream_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)
    xinyi = Township.TAIPEI.XINYI
    zuoying = Township.KAOHSIUNG.ZUOYING
    calls: Counter[str] = Counter()

    def respond(request: httpx2.Request) -> httpx2.Response:
        calls[request.url.path.rsplit("/", 1)[1]] += 1
        return _respond(request)

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        assert len(client.weather.get([], days=1)) == 0
        assert not calls
        batch = client.weather.get([xinyi, zuoying, "臺北市信義區"], days=1)

    assert tuple(batch) == (xinyi, zuoying)
    assert calls == {
        "F-D0047-061": 1,
        "F-D0047-063": 1,
        "F-D0047-065": 1,
        "F-D0047-067": 1,
        "O-A0001-001": 1,
        "W-C0033-001": 1,
        "W-C0033-002": 1,
        "W-C0034-001": 1,
    }
    snapshot = batch[xinyi]
    assert snapshot.location is xinyi
    assert (
        snapshot.as_of
        == snapshot.forecast.as_of
        == snapshot.alerts.as_of
        == ALERT_AS_OF
    )
    assert snapshot.current is not None
    assert snapshot.current.station.id == "FRESH"
    assert snapshot.today == snapshot.forecast.today
    assert snapshot.tomorrow is None
    assert [alert.type for alert in snapshot.alerts] == [
        AlertType.RAIN,
        AlertType.TYPHOON,
    ]


@pytest.mark.anyio
async def test_weather_component_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)
    xinyi = Township.TAIPEI.XINYI

    def respond(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("/O-A0001-001"):
            return httpx2.Response(404)
        return _respond(request)

    async with (
        httpx2.AsyncClient(transport=httpx2.MockTransport(respond)) as http,
        AsyncCWA("example", http_client=http) as client,
    ):
        result = assert_type(
            await client.weather.get([xinyi], days=1, errors="collect"),
            BatchResult[Township, Weather],
        )
        assert not result.successes
        assert result.failures[xinyi].kind is NotFoundError
        with pytest.raises(NotFoundError, match="O-A0001-001"):
            await client.weather.get(xinyi, days=1)
