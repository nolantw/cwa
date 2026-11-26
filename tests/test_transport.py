from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import anyio
import httpx2
import pytest

from cwa import (
    CWA,
    AsyncCWA,
    ConfigurationError,
    RateLimitError,
    RequestTimeoutError,
    TransportError,
    UpstreamError,
)
from tests.test_validation import call

_DATASET = "F-D0047-061"

type Handler = Callable[[httpx2.Request], httpx2.Response]


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    def immediate(_: object) -> float:
        return 0

    monkeypatch.setattr("cwa._transport._BACKOFF", immediate)


@contextmanager
def _client(handler: Handler, *, retries: int = 3) -> Generator[CWA]:
    with (
        httpx2.Client(transport=httpx2.MockTransport(handler)) as http,
        CWA("key", http_client=http, retries=retries) as client,
    ):
        yield client


def test_query_parameters_preserve_order_and_repetition() -> None:
    seen: list[httpx2.Request] = []

    def respond(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"success": "true"})

    with _client(respond) as client:
        client.datasets.get(
            _DATASET,
            params={"locationName": ["信義區", "大安區"], "limit": 5, "format": "JSON"},
        )
        client.datasets.raw(_DATASET, params={"format": "XML", "sort": True})
    first, second = seen
    assert first.url.params.multi_items() == [
        ("locationName", "信義區"),
        ("locationName", "大安區"),
        ("limit", "5"),
        ("format", "JSON"),
    ]
    assert second.url.params.multi_items() == [("format", "XML"), ("sort", "true")]
    assert "key" not in str(first.url)


@pytest.mark.parametrize(
    "params", [{"format": "XML"}, {"Format": "JSON"}, {"format": ["JSON"]}]
)
def test_json_requests_reject_other_formats(params: dict[str, str | list[str]]) -> None:
    with _client(lambda _: httpx2.Response(200)) as client:
        with pytest.raises(ValueError, match=r"datasets\.raw"):
            client.datasets.get(_DATASET, params=params)


@pytest.mark.parametrize("name", ["Authorization", "apikey", "API_KEY"])
def test_credentials_cannot_be_passed_as_parameters(name: str) -> None:
    with _client(lambda _: httpx2.Response(200)) as client:
        with pytest.raises(ValueError, match="api_key"):
            client.datasets.raw(_DATASET, params={name: "secret"})


@pytest.mark.parametrize("dataset", ["../F-D0047-061", "F-D0047-061?x=1", "F", ""])
def test_unsafe_dataset_identifiers_are_rejected(dataset: str) -> None:
    with _client(lambda _: httpx2.Response(200)) as client:
        with pytest.raises(ValueError, match="dataset identifier"):
            client.datasets.raw(dataset)


@pytest.mark.parametrize("status", [500, 502, 503, 504])
def test_transient_statuses_are_retried(status: int) -> None:
    calls = 0

    def respond(_: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return httpx2.Response(status if calls < 3 else 200, json={"success": "true"})

    with _client(respond, retries=2) as client:
        assert client.datasets.get(_DATASET) == {"success": "true"}
    assert calls == 3


@pytest.mark.parametrize(("status", "attempts"), [(500, 2), (400, 1), (418, 1)])
def test_upstream_errors_keep_their_status(status: int, attempts: int) -> None:
    calls = 0

    def respond(_: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return httpx2.Response(status)

    with _client(respond, retries=1) as client:
        with pytest.raises(UpstreamError, match=f"HTTP {status}") as raised:
            client.datasets.raw(_DATASET)
    assert raised.value.status == status
    assert calls == attempts


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("120", 120.0),
        (format_datetime(datetime(2000, 1, 1, tzinfo=UTC), usegmt=True), 0.0),
        ("Fri, 01 Jan 2100 00:00:00", None),
        ("soon", None),
        ("99999999999", None),
        (None, None),
    ],
)
def test_retry_after_is_reported(header: str | None, expected: float | None) -> None:
    headers = {} if header is None else {"Retry-After": header}
    with _client(lambda _: httpx2.Response(429, headers=headers), retries=0) as client:
        with pytest.raises(RateLimitError) as raised:
            client.datasets.raw(_DATASET)
    if header == "Fri, 01 Jan 2100 00:00:00":
        assert raised.value.retry_after is not None
        assert raised.value.retry_after > timedelta(days=365).total_seconds()
    else:
        assert raised.value.retry_after == expected
    assert raised.value.status == 429


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (httpx2.ConnectTimeout("timed out"), RequestTimeoutError),
        (httpx2.ConnectError("refused"), TransportError),
    ],
)
def test_network_failures_are_retried_then_raised(
    error: httpx2.RequestError, expected: type[TransportError]
) -> None:
    calls = 0

    def fail(_: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        raise error

    with _client(fail, retries=2) as client:
        with pytest.raises(expected, match=_DATASET) as raised:
            client.datasets.raw(_DATASET)
    assert raised.value.__cause__ is None
    assert calls == 3

    async def run() -> None:
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(fail)) as http:
            async with AsyncCWA("key", http_client=http, retries=0) as client:
                with pytest.raises(expected, match=_DATASET):
                    await client.datasets.raw(_DATASET)

    calls = 0
    anyio.run(run)
    assert calls == 1


@pytest.mark.parametrize(
    ("options", "message"),
    [
        ({"timeout": 0.0}, "timeout"),
        ({"timeout": float("nan")}, "timeout"),
        ({"retries": -1}, "retries"),
        ({"retries": True}, "retries"),
        ({"max_concurrency": 0}, "max_concurrency"),
        ({"max_concurrency": 1.5}, "max_concurrency"),
    ],
)
def test_invalid_client_settings(options: dict[str, float], message: str) -> None:
    with pytest.raises(ConfigurationError, match=message):
        call(CWA, "key", **options)
    with pytest.raises(ConfigurationError, match=message):
        call(AsyncCWA, "key", **options)


def test_owned_clients_close_idempotently() -> None:
    client = CWA("key", timeout=5)
    client.close()
    client.close()

    async def run() -> None:
        for cache in (True, False):
            async_client = AsyncCWA("key", cache=cache)
            await async_client.aclose()
            await async_client.aclose()

    anyio.run(run)
