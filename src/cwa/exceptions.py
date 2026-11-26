"""Errors raised by the SDK."""

from collections.abc import Hashable, Iterable, Mapping
from types import MappingProxyType


class CWAError(Exception):
    """Base class for SDK errors."""


class ConfigurationError(CWAError):
    """The client configuration is invalid."""


class ClientClosedError(ConfigurationError):
    """The client has been closed."""


class AuthenticationError(CWAError):
    """CWA rejected the authorization code."""


class UpstreamError(CWAError):
    """CWA rejected the request or failed to serve it."""

    def __init__(self, message: str, *, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class RateLimitError(UpstreamError):
    """CWA throttled the request. Retry delay is expressed in seconds."""

    def __init__(self, message: str, *, retry_after: float | None) -> None:
        super().__init__(message, status=429)
        self.retry_after = retry_after


class TransportError(CWAError):
    """A network request failed."""


class RequestTimeoutError(TransportError):
    """A network operation exceeded its timeout."""


class DataValidationError(CWAError):
    """The response could not be validated."""


class NotFoundError(CWAError):
    """The requested record does not exist."""


class MissingDependencyError(CWAError, ImportError):
    """An optional integration was requested without its extra installed."""


class BatchError(CWAError):
    """A batch failed. Inspect the failures and the completed keys."""

    def __init__(
        self,
        failures: Iterable[tuple[Hashable, CWAError]],
        completed: Iterable[Hashable],
    ) -> None:
        self._failures = MappingProxyType(dict(failures))
        super().__init__(f"{len(self._failures)} batch item(s) failed.")
        self._completed = tuple(completed)

    @property
    def failures(self) -> Mapping[Hashable, CWAError]:
        """Errors keyed by the failed batch inputs."""
        return self._failures

    @property
    def completed(self) -> tuple[Hashable, ...]:
        """Successful keys in input order."""
        return self._completed


class UnknownLocationError(CWAError):
    """The supplied location could not be resolved."""


class AmbiguousLocationError(CWAError):
    """Several locations match the supplied name."""

    def __init__(self, name: str, candidates: tuple[str, ...]) -> None:
        super().__init__(
            f"Ambiguous location {name!r}. Choose from {', '.join(candidates)}."
        )
        self._candidates = candidates

    @property
    def candidates(self) -> tuple[str, ...]:
        """Matching full names in catalog order."""
        return self._candidates
