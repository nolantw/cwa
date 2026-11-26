import time
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import anyio
import httpx2
import pytest

from cwa import CWA, AsyncCWA, ConfigurationError, NotFoundError
from tests.test_observations import observation_response

_FORECAST = "F-D0047-089"
_EARTHQUAKE = "E-A0015-001"
_WARNING = "W-C0033-001"

type Responder = Callable[[httpx2.Request], httpx2.Response]


def _upstream(calls: Counter[tuple[str, str]], status: int = 200) -> Responder:
    def respond(request: httpx2.Request) -> httpx2.Response:
        dataset = request.url.path.rsplit("/", 1)[1]
        calls[request.headers["Authorization"], dataset] += 1
        return httpx2.Response(status, json={"success": "true"})

    return respond


@pytest.fixture
def isolated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _mock_network(monkeypatch: pytest.MonkeyPatch, respond: Responder) -> None:
    def handle(_: httpx2.HTTPTransport, request: httpx2.Request) -> httpx2.Response:
        return respond(request)

    async def handle_async(
        _: httpx2.AsyncHTTPTransport, request: httpx2.Request
    ) -> httpx2.Response:
        return respond(request)

    monkeypatch.setattr(httpx2.HTTPTransport, "handle_request", handle)
    monkeypatch.setattr(httpx2.AsyncHTTPTransport, "handle_async_request", handle_async)


def test_reuses_fresh_responses_in_memory(
    monkeypatch: pytest.MonkeyPatch, isolated: Path
) -> None:
    calls: Counter[tuple[str, str]] = Counter()
    _mock_network(monkeypatch, _upstream(calls))

    with CWA("first") as client:
        assert client.datasets.get(_FORECAST) == client.datasets.get(_FORECAST)
        client.datasets.get(_FORECAST, params={"locationName": "信義區"})
        assert client.datasets.raw(_FORECAST) == client.datasets.raw(_FORECAST)
    with CWA("second") as client:
        client.datasets.get(_FORECAST)
    with CWA("first", cache=False) as client:
        client.datasets.get(_FORECAST)
        client.datasets.get(_FORECAST)

    assert calls == {("first", _FORECAST): 5, ("second", _FORECAST): 1}
    assert not any(isolated.iterdir())


def test_failed_responses_are_not_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: Counter[tuple[str, str]] = Counter()
    _mock_network(monkeypatch, _upstream(calls, 404))

    with CWA("key") as client:
        for _ in range(2):
            with pytest.raises(NotFoundError):
                client.datasets.get(_FORECAST)

    assert calls[("key", _FORECAST)] == 2


def test_warnings_are_always_fetched(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: Counter[tuple[str, str]] = Counter()
    _mock_network(monkeypatch, _upstream(calls))

    with CWA("key") as client:
        client.datasets.get(_WARNING)
        client.datasets.get(_WARNING)

    assert calls[("key", _WARNING)] == 2


def test_reuse_ends_at_the_freshness_ceiling(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: Counter[tuple[str, str]] = Counter()
    _mock_network(monkeypatch, _upstream(calls))
    now = time.time()
    clock = [now]
    monkeypatch.setattr(time, "time", lambda: clock[0])

    with CWA("key") as client:
        client.datasets.get(_EARTHQUAKE)
        clock[0] = now + 59
        client.datasets.get(_EARTHQUAKE)
        clock[0] = now + 61
        client.datasets.get(_EARTHQUAKE)

    assert calls[("key", _EARTHQUAKE)] == 2


def test_async_client_reuses_fresh_responses(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: Counter[tuple[str, str]] = Counter()
    _mock_network(monkeypatch, _upstream(calls))

    async def main() -> None:
        async with AsyncCWA("key") as client:
            await client.datasets.get(_FORECAST)
            await client.datasets.get([_FORECAST, _EARTHQUAKE])

    anyio.run(main)
    assert calls == {("key", _FORECAST): 1, ("key", _EARTHQUAKE): 1}


def test_borrowed_client_is_not_cached() -> None:
    calls: Counter[tuple[str, str]] = Counter()
    with httpx2.Client(transport=httpx2.MockTransport(_upstream(calls))) as http:
        with pytest.raises(ConfigurationError, match="caching"):
            CWA("key", cache=True, http_client=http)
        with CWA("key", http_client=http) as client:
            client.datasets.get(_FORECAST)
            client.datasets.get(_FORECAST)

    assert calls[("key", _FORECAST)] == 2


def test_cached_results_keep_their_retrieval_time(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    taipei = ZoneInfo("Asia/Taipei")
    sent = datetime(2026, 11, 28, 4, tzinfo=taipei)
    clock = [sent + timedelta(seconds=5)]
    monkeypatch.setattr("cwa._time.now", lambda: clock[0])

    def respond(request: httpx2.Request) -> httpx2.Response:
        body = observation_response(request).content
        return httpx2.Response(
            200,
            content=body,
            headers={"Date": format_datetime(sent.astimezone(UTC), usegmt=True)},
        )

    _mock_network(monkeypatch, respond)
    with CWA("key") as client:
        fresh = client.stations.get("OLD")
        clock[0] = sent + timedelta(minutes=3)
        cached = client.stations.get("OLD")
    assert fresh.source.retrieved_at == sent + timedelta(seconds=5)
    assert cached.source.retrieved_at == sent
