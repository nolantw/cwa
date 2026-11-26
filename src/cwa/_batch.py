from __future__ import annotations

from collections.abc import Awaitable, Callable, Hashable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

import anyio

from .exceptions import (
    AuthenticationError,
    BatchError,
    ConfigurationError,
    CWAError,
    UpstreamError,
)


@dataclass(frozen=True, slots=True)
class Failure:
    """An item failure without request metadata or a traceback."""

    kind: type[CWAError]
    message: str
    status: int | None

    @classmethod
    def from_error(cls, error: CWAError) -> Failure:
        """Capture the SDK error's diagnostic fields."""
        return cls(
            type(error),
            str(error),
            error.status if isinstance(error, UpstreamError) else None,
        )


@dataclass(frozen=True, slots=True)
class BatchResult[K: Hashable, V]:
    """Successful items and failures from a batch."""

    successes: Mapping[K, V]
    failures: Mapping[K, Failure]

    def __post_init__(self) -> None:
        object.__setattr__(self, "successes", MappingProxyType(dict(self.successes)))
        object.__setattr__(self, "failures", MappingProxyType(dict(self.failures)))

    @property
    def complete(self) -> bool:
        """Whether all requested items succeeded."""
        return not self.failures


@dataclass(frozen=True, slots=True, eq=False)
class ResultMapping[K: Hashable, V](Mapping[K, V]):
    _values: Mapping[K, V]

    def __post_init__(self) -> None:
        object.__setattr__(self, "_values", MappingProxyType(dict(self._values)))

    def __getitem__(self, key: K) -> V:
        return self._values[key]

    def __iter__(self) -> Iterator[K]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)


def load_sync[K: Hashable, V](
    keys: tuple[K, ...], fetch: Callable[[K], V], limit: int
) -> tuple[dict[K, V], dict[K, CWAError]]:
    values: dict[K, V] = {}
    errors: dict[K, CWAError] = {}
    if len(keys) == 1:
        key = keys[0]
        try:
            values[key] = fetch(key)
        except (AuthenticationError, ConfigurationError):
            raise
        except CWAError as error:
            errors[key] = error
    elif keys:
        with ThreadPoolExecutor(max_workers=min(len(keys), limit)) as pool:
            futures = {key: pool.submit(fetch, key) for key in keys}
            for key, future in futures.items():
                try:
                    values[key] = future.result()
                except (AuthenticationError, ConfigurationError):
                    for pending in futures.values():
                        pending.cancel()
                    raise
                except CWAError as error:
                    errors[key] = error
    return values, errors


async def load_async[K: Hashable, V](
    keys: tuple[K, ...], fetch: Callable[[K], Awaitable[V]], limit: int
) -> tuple[dict[K, V], dict[K, CWAError]]:
    values: dict[K, V] = {}
    errors: dict[K, CWAError] = {}
    fatal: AuthenticationError | ConfigurationError | None = None
    work = iter(keys)

    async def worker() -> None:
        nonlocal fatal
        for key in work:
            try:
                values[key] = await fetch(key)
            except (AuthenticationError, ConfigurationError) as error:
                fatal = error
                group.cancel_scope.cancel()
                return
            except CWAError as error:
                errors[key] = error

    if keys:
        async with anyio.create_task_group() as group:
            for _ in range(min(len(keys), limit)):
                group.start_soon(worker)
    if fatal is not None:
        raise fatal
    return values, errors


def require_sequence(value: object) -> None:
    if not isinstance(value, Sequence):
        raise TypeError("Expected an ordered sequence.")


def finish_batch[K: Hashable, V, R](
    scalar: bool,
    mode: Literal["raise", "collect"],
    keys: tuple[K, ...],
    successes: Mapping[K, V],
    errors: Mapping[K, CWAError],
    collection: Callable[[Mapping[K, V]], R],
) -> V | R | BatchResult[K, V]:
    if scalar:
        key = keys[0]
        if key in errors:
            raise errors[key]
        return successes[key]
    if mode == "collect":
        return BatchResult(
            successes, {key: Failure.from_error(error) for key, error in errors.items()}
        )
    if errors:
        raise BatchError(errors.items(), successes)
    return collection(successes)
