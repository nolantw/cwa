"""Direct access to CWA datastore datasets."""

from collections.abc import Callable, Hashable, Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import overload

from pydantic import ConfigDict, TypeAdapter, ValidationError

from ._batch import load_async, load_sync, require_sequence
from ._source import Retrieved
from ._transport import AsyncTransport, SyncTransport, dataset_url, query_params
from ._transport import QueryParams as QueryParams
from ._transport import QueryValue as QueryValue
from .exceptions import (
    BatchError,
    CWAError,
    DataValidationError,
    UpstreamError,
)

__all__ = ["Dataset", "JsonValue", "QueryParams", "QueryValue", "get", "raw"]

type JsonValue = (
    bool | int | float | str | list[JsonValue] | dict[str, JsonValue] | None
)
"""A JSON scalar, array or object."""
_JSON = TypeAdapter[JsonValue](
    JsonValue, config=ConfigDict(allow_inf_nan=False, strict=True)
)


@dataclass(frozen=True, slots=True)
class Dataset[T]:
    """A dataset identifier paired with a decoder for its JSON response."""

    id: str
    decoder: Callable[[JsonValue], T]

    def __post_init__(self) -> None:
        dataset_url(self.id)


def _check_envelope(dataset: str, value: JsonValue) -> None:
    if isinstance(value, dict) and (
        value.get("success") is False or value.get("success") == "false"
    ):
        raise UpstreamError(f"{dataset}: CWA reported an unsuccessful response.")


def _json(dataset: str, body: bytes) -> JsonValue:
    try:
        value = _JSON.validate_json(body)
    except ValidationError:
        raise DataValidationError(
            f"{dataset}: expected a valid JSON response."
        ) from None
    _check_envelope(dataset, value)
    return value


def _raw(dataset: str, body: bytes) -> bytes:
    if body.lstrip().startswith(b"{"):
        try:
            value = _JSON.validate_json(body)
        except ValidationError:
            return body
        _check_envelope(dataset, value)
    return body


type _Key[T] = str | Dataset[T]


def _id[T](key: _Key[T]) -> str:
    return key if isinstance(key, str) else key.id


def _decode_typed[T](dataset: Dataset[T], body: bytes) -> T:
    value = _json(dataset.id, body)
    try:
        return dataset.decoder(value)
    except ValidationError:
        raise DataValidationError(
            f"{dataset.id}: dataset schema validation failed."
        ) from None


def _decode[T](key: _Key[T], body: bytes) -> T | JsonValue:
    return _json(key, body) if isinstance(key, str) else _decode_typed(key, body)


def _keys[T](keys: Sequence[_Key[T]]) -> tuple[_Key[T], ...]:
    require_sequence(keys)
    result = tuple(dict.fromkeys(keys))
    for key in result:
        dataset_url(_id(key))
    return result


def _result[K: Hashable, V](
    keys: Sequence[K], successes: Mapping[K, V], failures: Mapping[K, CWAError]
) -> Mapping[K, V]:
    if failures:
        raise BatchError(
            ((key, failures[key]) for key in keys if key in failures),
            (key for key in keys if key in successes),
        )
    return MappingProxyType({key: successes[key] for key in keys})


class DatasetResource:
    def __init__(self, transport: SyncTransport) -> None:
        self._transport = transport

    @overload
    def get[T](
        self, dataset: Dataset[T], *, params: QueryParams | None = None
    ) -> T: ...
    @overload
    def get(self, dataset: str, *, params: QueryParams | None = None) -> JsonValue: ...  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
    @overload
    def get[T](
        self, dataset: Sequence[Dataset[T]], *, params: QueryParams | None = None
    ) -> Mapping[Dataset[T], T]: ...
    @overload
    def get(
        self, dataset: Sequence[str], *, params: QueryParams | None = None
    ) -> Mapping[str, JsonValue]: ...
    def get[T](
        self, dataset: _Key[T] | Sequence[_Key[T]], *, params: QueryParams | None = None
    ) -> object:
        """Fetch JSON or decode a descriptor. Batches preserve input order."""
        return self.fetch_json(dataset, params=params)

    def fetch_json[T](
        self, dataset: _Key[T] | Sequence[_Key[T]], *, params: QueryParams | None
    ) -> object:
        self._transport.settings.check_open()
        query = query_params(params, json=True)
        if isinstance(dataset, (str, Dataset)):
            return _decode(dataset, self._transport.fetch(_id(dataset), query).value)
        keys = _keys(dataset)
        ids = tuple(dict.fromkeys(map(_id, keys)))

        def fetch(identifier: str) -> Retrieved[bytes]:
            return self._transport.fetch(identifier, query)

        bodies, errors = load_sync(ids, fetch, self._transport.settings.max_concurrency)
        return _values(_decode_batch(keys, bodies, errors))

    def raw(self, dataset: str, *, params: QueryParams | None = None) -> bytes:
        """Fetch the response body in the upstream format selected by params."""
        return self.retrieve_raw(dataset, params=params).value

    def retrieve[T](self, dataset: Dataset[T]) -> Retrieved[T]:
        self._transport.settings.check_open()
        body = self._transport.fetch(dataset.id, query_params(None, json=True))
        return _typed(dataset, body)

    def retrieve_all[T](
        self, datasets: tuple[Dataset[T], ...]
    ) -> Mapping[Dataset[T], Retrieved[T]]:
        self._transport.settings.check_open()
        query = query_params(None, json=True)

        def fetch(identifier: str) -> Retrieved[bytes]:
            return self._transport.fetch(identifier, query)

        ids = tuple(dataset.id for dataset in datasets)
        bodies, errors = load_sync(ids, fetch, self._transport.settings.max_concurrency)
        return _decode_typed_batch(datasets, bodies, errors)

    def retrieve_raw(
        self, dataset: str, *, params: QueryParams | None = None
    ) -> Retrieved[bytes]:
        self._transport.settings.check_open()
        body = self._transport.fetch(dataset, query_params(params))
        return Retrieved(_raw(dataset, body.value), body.retrieved_at)


def _typed[T](dataset: Dataset[T], body: Retrieved[bytes]) -> Retrieved[T]:
    return Retrieved(_decode_typed(dataset, body.value), body.retrieved_at)


def _decode_batch[T](
    keys: tuple[_Key[T], ...],
    bodies: Mapping[str, Retrieved[bytes]],
    errors: Mapping[str, CWAError],
) -> Mapping[_Key[T], Retrieved[T | JsonValue]]:
    return _collect(
        keys, bodies, errors, lambda key, body: _decode(key, body.value), _id
    )


def _decode_typed_batch[T](
    datasets: tuple[Dataset[T], ...],
    bodies: Mapping[str, Retrieved[bytes]],
    errors: Mapping[str, CWAError],
) -> Mapping[Dataset[T], Retrieved[T]]:
    return _collect(
        datasets,
        bodies,
        errors,
        lambda dataset, body: _decode_typed(dataset, body.value),
        lambda dataset: dataset.id,
    )


def _collect[K: Hashable, V](
    keys: tuple[K, ...],
    bodies: Mapping[str, Retrieved[bytes]],
    errors: Mapping[str, CWAError],
    decode: Callable[[K, Retrieved[bytes]], V],
    identify: Callable[[K], str],
) -> Mapping[K, Retrieved[V]]:
    values: dict[K, Retrieved[V]] = {}
    failures: dict[K, CWAError] = {}
    for key in keys:
        identifier = identify(key)
        if identifier in errors:
            failures[key] = errors[identifier]
            continue
        body = bodies[identifier]
        try:
            values[key] = Retrieved(decode(key, body), body.retrieved_at)
        except (DataValidationError, UpstreamError) as error:
            failures[key] = error
    return _result(keys, values, failures)


def _values[K, V](retrieved: Mapping[K, Retrieved[V]]) -> Mapping[K, V]:
    return MappingProxyType({key: item.value for key, item in retrieved.items()})


class AsyncDatasetResource:
    def __init__(self, transport: AsyncTransport) -> None:
        self._transport = transport

    @overload
    async def get[T](
        self, dataset: Dataset[T], *, params: QueryParams | None = None
    ) -> T: ...
    @overload
    async def get(  # type: ignore[overload-overlap]
        self, dataset: str, *, params: QueryParams | None = None
    ) -> JsonValue: ...
    @overload
    async def get[T](
        self, dataset: Sequence[Dataset[T]], *, params: QueryParams | None = None
    ) -> Mapping[Dataset[T], T]: ...
    @overload
    async def get(
        self, dataset: Sequence[str], *, params: QueryParams | None = None
    ) -> Mapping[str, JsonValue]: ...
    async def get[T](
        self, dataset: _Key[T] | Sequence[_Key[T]], *, params: QueryParams | None = None
    ) -> object:
        """Fetch JSON or decode a descriptor. Batches preserve input order."""
        self._transport.settings.check_open()
        query = query_params(params, json=True)
        if isinstance(dataset, (str, Dataset)):
            body = await self._transport.fetch(_id(dataset), query)
            return _decode(dataset, body.value)
        keys = _keys(dataset)
        ids = tuple(dict.fromkeys(map(_id, keys)))

        async def fetch(identifier: str) -> Retrieved[bytes]:
            return await self._transport.fetch(identifier, query)

        bodies, errors = await load_async(
            ids, fetch, self._transport.settings.max_concurrency
        )
        return _values(_decode_batch(keys, bodies, errors))

    async def raw(self, dataset: str, *, params: QueryParams | None = None) -> bytes:
        """Fetch the response body in the upstream format selected by params."""
        return (await self.retrieve_raw(dataset, params=params)).value

    async def retrieve[T](self, dataset: Dataset[T]) -> Retrieved[T]:
        self._transport.settings.check_open()
        body = await self._transport.fetch(dataset.id, query_params(None, json=True))
        return _typed(dataset, body)

    async def retrieve_all[T](
        self, datasets: tuple[Dataset[T], ...]
    ) -> Mapping[Dataset[T], Retrieved[T]]:
        self._transport.settings.check_open()
        query = query_params(None, json=True)

        async def fetch(identifier: str) -> Retrieved[bytes]:
            return await self._transport.fetch(identifier, query)

        ids = tuple(dataset.id for dataset in datasets)
        bodies, errors = await load_async(
            ids, fetch, self._transport.settings.max_concurrency
        )
        return _decode_typed_batch(datasets, bodies, errors)

    async def retrieve_raw(
        self, dataset: str, *, params: QueryParams | None = None
    ) -> Retrieved[bytes]:
        self._transport.settings.check_open()
        body = await self._transport.fetch(dataset, query_params(params))
        return Retrieved(_raw(dataset, body.value), body.retrieved_at)


@overload
def get[T](dataset: Dataset[T], *, params: QueryParams | None = None) -> T: ...
@overload
def get(dataset: str, *, params: QueryParams | None = None) -> JsonValue: ...  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
@overload
def get[T](
    dataset: Sequence[Dataset[T]], *, params: QueryParams | None = None
) -> Mapping[Dataset[T], T]: ...
@overload
def get(
    dataset: Sequence[str], *, params: QueryParams | None = None
) -> Mapping[str, JsonValue]: ...
def get[T](
    dataset: _Key[T] | Sequence[_Key[T]], *, params: QueryParams | None = None
) -> object:
    """Read JSON from CWA and decode it when a dataset descriptor is supplied."""
    from ._client import CWA

    with CWA() as client:
        return client.datasets.fetch_json(dataset, params=params)


def raw(dataset: str, *, params: QueryParams | None = None) -> bytes:
    """Read the dataset response as bytes."""
    from ._client import CWA

    with CWA() as client:
        return client.datasets.raw(dataset, params=params)
