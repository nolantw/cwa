from datetime import datetime
from pathlib import Path

import httpx2
import pytest

from cwa import CWA, AsyncCWA, Coordinates
from cwa.typhoons import CycloneClassification

CYCLONE_ISSUED = datetime.fromisoformat("2026-09-01T12:00:00+08:00")
_BODY = (Path(__file__).parent / "fixtures" / "tropical-cyclones.xml").read_bytes()


def cyclone_response(request: httpx2.Request) -> httpx2.Response:
    assert request.url.path.endswith("/W-C0034-005")
    assert request.url.params["format"] == "XML"
    return httpx2.Response(200, content=_BODY)


@pytest.mark.anyio
async def test_active_typhoons(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: CYCLONE_ISSUED)
    with (
        httpx2.Client(transport=httpx2.MockTransport(cyclone_response)) as http,
        CWA(api_key="test", http_client=http) as client,
    ):
        depression, typhoon = client.typhoons.active()

    assert depression.classification == CycloneClassification.TROPICAL_DEPRESSION
    assert depression.id == "2026-TD-03"
    assert depression.analyzed_at is None
    assert depression.forecast_track == ()
    assert typhoon.classification == CycloneClassification.TYPHOON
    assert typhoon.typhoon_number == "01"
    assert typhoon.depression_number == "02"
    assert typhoon.position == Coordinates(latitude=24.5, longitude=124.1)
    assert typhoon.moving_speed == 10
    assert typhoon.source.issued_at is None
    assert typhoon.source.observed_at == CYCLONE_ISSUED.replace(hour=11)
    assert typhoon.forecast_track[0].position == Coordinates(
        latitude=25.4, longitude=123.0
    )
    assert typhoon.forecast_track[0].valid_at.hour == 17
    assert typhoon.forecast_track[1].valid_at.hour == 23

    async with (
        httpx2.AsyncClient(transport=httpx2.MockTransport(cyclone_response)) as http,
        AsyncCWA(api_key="test", http_client=http) as async_client,
    ):
        assert await async_client.typhoons.active() == (depression, typhoon)


def test_empty_cyclone_bulletin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: CYCLONE_ISSUED)
    body = b"""
    <dataset>
      <success>true</success>
      <records><TropicalCyclones/></records>
    </dataset>
    """
    transport = httpx2.MockTransport(lambda _: httpx2.Response(200, content=body))
    with (
        httpx2.Client(transport=transport) as http,
        CWA(api_key="test", http_client=http) as client,
    ):
        assert client.typhoons.active() == ()


def test_dissipated_cyclones_are_not_active(monkeypatch: pytest.MonkeyPatch) -> None:
    later = CYCLONE_ISSUED.replace(day=2)
    monkeypatch.setattr("cwa._time.now", lambda: later)
    with (
        httpx2.Client(transport=httpx2.MockTransport(cyclone_response)) as http,
        CWA(api_key="test", http_client=http) as client,
    ):
        (remaining,) = client.typhoons.active()
    assert remaining.id == "2026-TD-03"
    assert remaining.analyzed_at is None
