from collections.abc import Sequence
from datetime import datetime
from typing import overload

from . import _time
from ._alert_data import (
    ALERT_PRODUCTS,
    AlertCollection,
    AlertInput,
    AlertScope,
    AlertSet,
    AlertType,
    active_warnings,
    resolve_scope,
)
from ._batch import load_async, load_sync, require_sequence
from ._datasets import AsyncDatasetResource, DatasetResource
from ._source import Retrieved
from ._transport import Settings
from .exceptions import (
    BatchError,
    DataValidationError,
    NotFoundError,
    TransportError,
    UpstreamError,
)
from .locations import Coordinates, County, Township

_WARNINGS_ERRORS = (DataValidationError, NotFoundError, TransportError, UpstreamError)


def _resolve(
    location: AlertInput | Sequence[AlertInput] | None,
) -> AlertScope | tuple[AlertScope, ...] | None:
    if location is None:
        return None
    if isinstance(location, (str, County, Township, Coordinates)):
        return resolve_scope(location)
    require_sequence(location)
    return tuple(dict.fromkeys(resolve_scope(item) for item in location))


def _select(
    warnings: AlertSet,
    scope: AlertScope | tuple[AlertScope, ...] | None,
    alert_type: AlertType | None,
) -> AlertSet | AlertCollection:
    if isinstance(scope, tuple):
        return AlertCollection(
            {item: warnings.for_scope(item, alert_type) for item in scope}
        )
    return warnings.for_scope(scope, alert_type)


class AlertsResource:
    def __init__(self, datasets: DatasetResource, settings: Settings) -> None:
        self._datasets = datasets
        self._settings = settings

    def read(self, as_of: datetime) -> AlertSet:
        def fetch(dataset: str) -> Retrieved[bytes]:
            return self._datasets.retrieve_raw(dataset, params={"format": "XML"})

        data, errors = load_sync(ALERT_PRODUCTS, fetch, self._settings.max_concurrency)
        if errors:
            raise next(errors[key] for key in ALERT_PRODUCTS if key in errors)
        return active_warnings(data, as_of)

    @overload
    def active(  # type: ignore[overload-overlap]
        self, location: AlertInput | None = None, *, alert_type: AlertType | None = None
    ) -> AlertSet: ...
    @overload
    def active(
        self, location: Sequence[AlertInput], *, alert_type: AlertType | None = None
    ) -> AlertCollection: ...
    def active(
        self,
        location: AlertInput | Sequence[AlertInput] | None = None,
        *,
        alert_type: AlertType | None = None,
    ) -> AlertSet | AlertCollection:
        """Retrieve warnings active at the query time."""
        self._settings.check_open()
        scope = _resolve(location)
        if scope == ():
            return AlertCollection({})
        try:
            return _select(self.read(_time.now()), scope, alert_type)
        except _WARNINGS_ERRORS as error:
            if isinstance(scope, tuple):
                raise BatchError(((key, error) for key in scope), ()) from error
            raise


class AsyncAlertsResource:
    def __init__(self, datasets: AsyncDatasetResource, settings: Settings) -> None:
        self._datasets = datasets
        self._settings = settings

    async def read(self, as_of: datetime) -> AlertSet:
        async def fetch(dataset: str) -> Retrieved[bytes]:
            return await self._datasets.retrieve_raw(dataset, params={"format": "XML"})

        data, errors = await load_async(
            ALERT_PRODUCTS, fetch, self._settings.max_concurrency
        )
        if errors:
            raise next(errors[key] for key in ALERT_PRODUCTS if key in errors)
        return active_warnings(data, as_of)

    @overload
    async def active(  # type: ignore[overload-overlap]
        self, location: AlertInput | None = None, *, alert_type: AlertType | None = None
    ) -> AlertSet: ...
    @overload
    async def active(
        self, location: Sequence[AlertInput], *, alert_type: AlertType | None = None
    ) -> AlertCollection: ...
    async def active(
        self,
        location: AlertInput | Sequence[AlertInput] | None = None,
        *,
        alert_type: AlertType | None = None,
    ) -> AlertSet | AlertCollection:
        """Retrieve warnings active at the query time."""
        self._settings.check_open()
        scope = _resolve(location)
        if scope == ():
            return AlertCollection({})
        try:
            return _select(await self.read(_time.now()), scope, alert_type)
        except _WARNINGS_ERRORS as error:
            if isinstance(scope, tuple):
                raise BatchError(((key, error) for key in scope), ()) from error
            raise
