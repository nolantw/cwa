import hashlib
import math
import os
import re
import sqlite3
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from threading import BoundedSemaphore

import anyio
import anysqlite
import httpx2
from hishel import AsyncSqliteStorage, CacheOptions, SqliteStorage
from hishel.httpx2 import AsyncCacheClient, CacheClient
from tenacity import (
    AsyncRetrying,
    RetryCallState,
    Retrying,
    retry_if_exception,
    stop_after_attempt,
    stop_before_delay,
    wait_random_exponential,
)

from . import _time
from ._source import Retrieved
from .exceptions import (
    AuthenticationError,
    ClientClosedError,
    ConfigurationError,
    DataValidationError,
    NotFoundError,
    RateLimitError,
    RequestTimeoutError,
    TransportError,
    UpstreamError,
)

type _Scalar = str | int | float | bool
type QueryValue = _Scalar | Sequence[_Scalar]
"""One datastore parameter value or an ordered sequence of values."""
type QueryParams = Mapping[str, QueryValue]
"""Parameters passed to a datastore endpoint."""

_BASE = "https://opendata.cwa.gov.tw/api/v1/rest/datastore"
_MAX_BYTES = 32 * 1024 * 1024
_TRANSIENT = frozenset({429, 500, 502, 503, 504})
_BACKOFF = wait_random_exponential(multiplier=0.5, max=5)
_CACHE_BYTES = 64 * 1024 * 1024
# CWA responses carry no cache validators or freshness headers, so reuse is
# bounded by these per-family lifetimes. Warning and tropical cyclone
# products (W-) are never stored.
_NO_STORE = CacheOptions(shared=False, allow_stale=False, supported_methods=[])
_FRESHNESS = {"E": 60.0, "F": 600.0, "O": 300.0}
_DEFAULT_FRESHNESS = 60.0


def freshness_ceiling(dataset: str) -> float | None:
    """Seconds a cached response may be reused, or None when it is never cached."""
    family = dataset.split("-", 1)[0].upper()
    if family == "W":
        return None
    return _FRESHNESS.get(family, _DEFAULT_FRESHNESS)


def _memory_database() -> sqlite3.Connection:
    return sqlite3.connect(":memory:", check_same_thread=False, isolation_level=None)


def sync_client(timeout: float, *, cache: bool) -> httpx2.Client:
    if not cache:
        return httpx2.Client(timeout=timeout)
    storage = SqliteStorage(
        connection=_memory_database(),
        max_size=_CACHE_BYTES,
        max_stream_size=_MAX_BYTES,
    )
    return CacheClient(timeout=timeout, storage=storage)


def async_client(timeout: float, *, cache: bool) -> httpx2.AsyncClient:
    if not cache:
        return httpx2.AsyncClient(timeout=timeout)
    storage = AsyncSqliteStorage(
        connection=anysqlite.Connection(_memory_database()),
        max_size=_CACHE_BYTES,
        max_stream_size=_MAX_BYTES,
    )
    return AsyncCacheClient(timeout=timeout, storage=storage)


def dataset_url(dataset: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+", dataset, flags=re.ASCII):
        raise ValueError("Expected a CWA dataset identifier.")
    return f"{_BASE}/{dataset}"


def query_params(
    params: QueryParams | None, *, json: bool = False
) -> httpx2.QueryParams:
    values: list[tuple[str, _Scalar | None]] = []
    has_format = False
    for name, value in (params or {}).items():
        normalized = name.casefold()
        if normalized in {"authorization", "authorizationkey", "apikey", "api_key"}:
            raise ValueError("Pass credentials through api_key.")
        if json and normalized == "format":
            if (
                name != "format"
                or not isinstance(value, str)
                or value.upper() != "JSON"
            ):
                raise ValueError("Use datasets.raw() for formats other than JSON.")
            has_format = True
        if isinstance(value, (str, int, float)):
            values.append((name, value))
        else:
            values.extend((name, item) for item in value)
    if json and not has_format:
        values.append(("format", "JSON"))
    return httpx2.QueryParams(values)


def _retrieved_at(response: httpx2.Response) -> datetime:
    """When CWA produced the body: the stored Date header for a cached response."""
    if response.extensions.get("caching", {}).get("from_cache") is True:
        try:
            sent = parsedate_to_datetime(response.headers.get("Date", ""))
        except (TypeError, ValueError, OverflowError):
            sent = None
        if sent is not None and sent.tzinfo is not None:
            return sent.astimezone(_time.TAIPEI)
    return _time.now()


def _retry_after(value: str | None) -> float | None:
    if value is None:
        return None
    if value.isascii() and value.isdecimal() and len(value) <= 10:
        return float(value)
    try:
        date = parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return max(
        0,
        (date.replace(tzinfo=UTC) if date.tzinfo is None else date).timestamp()
        - datetime.now(UTC).timestamp(),
    )


def _status(dataset: str, response: httpx2.Response) -> None:
    status = response.status_code
    if 200 <= status < 300:
        return
    if status in (401, 403):
        raise AuthenticationError(
            "Check or renew your CWA API key at https://opendata.cwa.gov.tw/user/authkey."
        )
    if status == 404:
        raise NotFoundError(f"{dataset}: dataset not found.")
    if status == 429:
        raise RateLimitError(
            f"{dataset}: CWA request rate exceeded.",
            retry_after=_retry_after(response.headers.get("Retry-After")),
        )
    raise UpstreamError(f"{dataset}: CWA returned HTTP {status}.", status=status)


def _retryable(error: BaseException) -> bool:
    return isinstance(error, TransportError) or (
        isinstance(error, UpstreamError) and error.status in _TRANSIENT
    )


def _wait(state: RetryCallState) -> float:
    error = state.outcome.exception() if state.outcome is not None else None
    if isinstance(error, RateLimitError) and error.retry_after is not None:
        return error.retry_after
    return _BACKOFF(state)


def _bounded_extend(body: bytearray, chunk: bytes, dataset: str) -> None:
    if len(body) + len(chunk) > _MAX_BYTES:
        raise DataValidationError(f"{dataset}: response exceeds the download limit.")
    body.extend(chunk)


class Settings:
    def __init__(
        self,
        api_key: str | None,
        timeout: float | None,
        retries: int,
        cache: bool | None,
        max_concurrency: int,
        *,
        borrowed: bool,
    ) -> None:
        key = (os.getenv("CWA_API_KEY", "") if api_key is None else api_key).strip()
        if not key:
            raise ConfigurationError(
                "Set CWA_API_KEY or pass api_key. "
                "Get a key at https://opendata.cwa.gov.tw/user/authkey."
            )
        if borrowed and cache:
            raise ConfigurationError(
                "Configure caching on the supplied http_client, "
                "for example with a hishel.httpx2 cache transport."
            )
        if borrowed and timeout is not None:
            raise ConfigurationError("Configure timeout on the supplied http_client.")
        if timeout is not None and (not math.isfinite(timeout) or timeout <= 0):
            raise ConfigurationError("timeout must be finite and positive.")
        if type(retries) is not int or retries < 0:
            raise ConfigurationError("retries must be a nonnegative integer.")
        if type(max_concurrency) is not int or max_concurrency < 1:
            raise ConfigurationError("max_concurrency must be a positive integer.")
        self.headers = {"Authorization": key, "Accept-Encoding": "gzip"}
        self.cache = not borrowed if cache is None else cache
        self.timeout = 30.0 if timeout is None else timeout
        self._identity = hashlib.sha256(key.encode()).hexdigest()
        self.stop = stop_after_attempt(retries + 1) | stop_before_delay(30)
        self.closed = False
        self.max_concurrency = max_concurrency

    def check_open(self) -> None:
        if self.closed:
            raise ClientClosedError("The CWA client is closed.")

    def request(self, dataset: str, query: httpx2.QueryParams) -> httpx2.Request:
        request = httpx2.Request(
            "GET", dataset_url(dataset), params=query, headers=self.headers
        )
        if self.cache:
            ceiling = freshness_ceiling(dataset)
            identity = f"{self._identity} {request.url}"
            request.extensions["caching"] = {
                "key": hashlib.sha256(identity.encode()).hexdigest(),
                "ttl": ceiling,
                "rfc": _NO_STORE if ceiling is None else False,
            }
        return request


class SyncTransport:
    def __init__(
        self, settings: Settings, client: httpx2.Client, *, owned: bool
    ) -> None:
        self.settings = settings
        self.client = client
        self.owned = owned
        self.limit = BoundedSemaphore(settings.max_concurrency)

    def close(self) -> None:
        if not self.settings.closed:
            self.settings.closed = True
            if self.owned:
                self.client.close()

    def fetch(self, dataset: str, query: httpx2.QueryParams) -> Retrieved[bytes]:
        self.settings.check_open()
        retry = Retrying(
            retry=retry_if_exception(_retryable),
            stop=self.settings.stop,
            wait=_wait,
            reraise=True,
        )
        return retry(self._fetch_once, dataset, query)

    def _fetch_once(self, dataset: str, query: httpx2.QueryParams) -> Retrieved[bytes]:
        with self.limit:
            try:
                response = self.client.send(
                    self.settings.request(dataset, query),
                    stream=True,
                    auth=None,
                    follow_redirects=False,
                )
                try:
                    _status(dataset, response)
                    body = bytearray()
                    for chunk in response.iter_bytes(chunk_size=65536):
                        _bounded_extend(body, chunk, dataset)
                    return Retrieved(bytes(body), _retrieved_at(response))
                finally:
                    response.close()
            except httpx2.TimeoutException:
                raise RequestTimeoutError(f"{dataset}: request timed out.") from None
            except httpx2.RequestError:
                raise TransportError(f"{dataset}: HTTP request failed.") from None


class AsyncTransport:
    def __init__(
        self, settings: Settings, client: httpx2.AsyncClient, *, owned: bool
    ) -> None:
        self.settings = settings
        self.client = client
        self.owned = owned
        self.limit = anyio.CapacityLimiter(settings.max_concurrency)

    async def aclose(self) -> None:
        if not self.settings.closed:
            self.settings.closed = True
            if self.owned:
                await self.client.aclose()

    async def fetch(self, dataset: str, query: httpx2.QueryParams) -> Retrieved[bytes]:
        self.settings.check_open()
        retry = AsyncRetrying(
            retry=retry_if_exception(_retryable),
            stop=self.settings.stop,
            wait=_wait,
            reraise=True,
        )
        return await retry(self._fetch_once, dataset, query)

    async def _fetch_once(
        self, dataset: str, query: httpx2.QueryParams
    ) -> Retrieved[bytes]:
        async with self.limit:
            try:
                response = await self.client.send(
                    self.settings.request(dataset, query),
                    stream=True,
                    auth=None,
                    follow_redirects=False,
                )
                try:
                    _status(dataset, response)
                    body = bytearray()
                    async for chunk in response.aiter_bytes(chunk_size=65536):
                        _bounded_extend(body, chunk, dataset)
                    return Retrieved(bytes(body), _retrieved_at(response))
                finally:
                    with anyio.CancelScope(shield=True):
                        await response.aclose()
            except httpx2.TimeoutException:
                raise RequestTimeoutError(f"{dataset}: request timed out.") from None
            except httpx2.RequestError:
                raise TransportError(f"{dataset}: HTTP request failed.") from None
