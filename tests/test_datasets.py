import gzip
from collections.abc import Mapping
from typing import assert_type

import anyio
import httpx2
import pytest

from cwa import (
    CWA,
    AsyncCWA,
    AuthenticationError,
    BatchError,
    ClientClosedError,
    ConfigurationError,
    DataValidationError,
    RateLimitError,
    UpstreamError,
    datasets,
)

_FORECAST = "F-D0047-089"
_OTHER = "F-D0047-091"


def test_requires_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CWA_API_KEY", raising=False)
    with pytest.raises(ConfigurationError, match="CWA_API_KEY"):
        CWA()
    monkeypatch.setenv("CWA_API_KEY", "environment")
    with pytest.raises(ConfigurationError, match="CWA_API_KEY"):
        CWA(api_key=" ")


def test_borrowed_client_and_shapes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CWA_API_KEY", "environment")
    calls: list[str] = []

    def respond(request: httpx2.Request) -> httpx2.Response:
        assert request.url.host == "opendata.cwa.gov.tw"
        assert request.headers["Authorization"] == "explicit"
        assert "explicit" not in str(request.url)
        dataset = request.url.path.rsplit("/", 1)[1]
        calls.append(dataset)
        if request.url.params["format"] == "XML":
            return httpx2.Response(200, content=b"<records/>")
        return httpx2.Response(200, json={"success": "true", "records": [1, None]})

    descriptor = datasets.Dataset(_FORECAST, lambda value: isinstance(value, dict))
    with httpx2.Client(transport=httpx2.MockTransport(respond)) as http:
        with pytest.raises(ConfigurationError, match="timeout"):
            CWA("explicit", timeout=1, http_client=http)
        with CWA("explicit", http_client=http) as client:
            raw_json = assert_type(client.datasets.get(_FORECAST), datasets.JsonValue)
            assert raw_json == {"success": "true", "records": [1, None]}
            assert assert_type(client.datasets.get(descriptor), bool)
            typed = assert_type(
                client.datasets.get([descriptor]), Mapping[datasets.Dataset[bool], bool]
            )
            assert typed[descriptor]
            values = client.datasets.get([_OTHER, _FORECAST, _OTHER])
            assert tuple(values) == (_OTHER, _FORECAST)
            assert not client.datasets.get([])
            assert (
                client.datasets.raw(_FORECAST, params={"format": "XML"})
                == b"<records/>"
            )
            with pytest.raises(ValueError, match="dataset identifier"):
                client.datasets.get([_FORECAST, "../file"])
            with pytest.raises(ValueError, match="credentials"):
                client.datasets.raw(_FORECAST, params={"AuthorizatIon": "wrong"})
        assert len(calls) == 6
        assert not http.is_closed
        client.close()
        with pytest.raises(ClientClosedError):
            client.datasets.get(_FORECAST)


def test_authentication_rejection_is_terminal() -> None:
    calls = 0

    def respond(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        calls += 1
        return httpx2.Response(401, text=request.headers["Authorization"])

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        with pytest.raises(AuthenticationError, match="renew") as raised:
            client.datasets.get(_FORECAST)
        assert "example" not in str(raised.value)
    assert calls == 1


def test_rate_limit_retry_and_batch_errors() -> None:
    calls = 0

    def respond(request: httpx2.Request) -> httpx2.Response:
        nonlocal calls
        if request.url.path.endswith(_OTHER):
            return httpx2.Response(429, headers={"Retry-After": "3600"})
        calls += 1
        if calls == 1:
            return httpx2.Response(429, headers={"Retry-After": "0"})
        return httpx2.Response(200, json={"success": True})

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
        pytest.raises(BatchError) as raised,
    ):
        client.datasets.get([_OTHER, _FORECAST])
    assert calls == 2
    assert raised.value.completed == (_FORECAST,)
    limited = raised.value.failures[_OTHER]
    assert isinstance(limited, RateLimitError)
    assert limited.retry_after == 3600


@pytest.mark.parametrize("body", [b"null", b"[0,false,3.5]", b'"string"'])
def test_json_values(body: bytes) -> None:
    with (
        httpx2.Client(
            transport=httpx2.MockTransport(lambda _: httpx2.Response(200, content=body))
        ) as http,
        CWA("example", http_client=http) as client,
    ):
        assert client.datasets.raw(_FORECAST) == body
        client.datasets.get(_FORECAST)


def test_application_failure_and_invalid_json() -> None:
    def respond(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith(_OTHER):
            return httpx2.Response(200, content=b"<record/>")
        return httpx2.Response(200, json={"success": False})

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        with pytest.raises(UpstreamError):
            client.datasets.raw(_FORECAST)
        with pytest.raises(DataValidationError, match="valid JSON"):
            client.datasets.get(_OTHER)


def test_async_batch_limits_concurrency() -> None:
    async def run() -> None:
        current = peak = 0

        async def respond(request: httpx2.Request) -> httpx2.Response:
            nonlocal current, peak
            current += 1
            peak = max(peak, current)
            await anyio.sleep(0.01)
            current -= 1
            return httpx2.Response(200, json=request.url.path.rsplit("/", 1)[1])

        async with httpx2.AsyncClient(transport=httpx2.MockTransport(respond)) as http:
            async with AsyncCWA(
                "example", http_client=http, max_concurrency=2
            ) as client:
                keys = [_OTHER, _FORECAST, "F-D0047-093"]
                result = await client.datasets.get(keys)
                assert list(result.items()) == [(key, key) for key in keys]
                assert peak == 2
            assert not http.is_closed
            with pytest.raises(ClientClosedError):
                await client.datasets.get(_FORECAST)

    anyio.run(run)


def test_compressed_responses_are_limited_by_decoded_size(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("cwa._transport._MAX_BYTES", 1024)
    body = b'{"success": "true", "records": "' + b"x" * 4096 + b'"}'

    def respond(request: httpx2.Request) -> httpx2.Response:
        assert "gzip" in request.headers["Accept-Encoding"]
        return httpx2.Response(
            200, content=gzip.compress(body), headers={"Content-Encoding": "gzip"}
        )

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("key", http_client=http) as client,
    ):
        with pytest.raises(DataValidationError, match="download limit"):
            client.datasets.raw(_FORECAST)
