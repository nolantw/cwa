"""Read active weather warnings published by CWA."""

from collections.abc import Sequence
from typing import overload

from ._alert_data import (
    AffectedArea,
    Alert,
    AlertCollection,
    AlertInput,
    AlertSet,
    AlertType,
    Match,
)
from .locations import Coordinates, County, Township

__all__ = [
    "AffectedArea",
    "Alert",
    "AlertCollection",
    "AlertSet",
    "AlertType",
    "Match",
    "active",
    "hazards",
]


@overload
def active(  # type: ignore[overload-overlap]
    location: AlertInput | None = None, *, alert_type: AlertType | None = None
) -> AlertSet: ...
@overload
def active(
    location: Sequence[AlertInput], *, alert_type: AlertType | None = None
) -> AlertCollection: ...
def active(
    location: AlertInput | Sequence[AlertInput] | None = None,
    *,
    alert_type: AlertType | None = None,
) -> AlertSet | AlertCollection:
    """Get active weather warnings for the requested locations.

    Args:
        location: County, township, coordinates, or a sequence. Omit it for all warnings.
        alert_type: Limit the results to one warning category.

    Returns:
        A warning set, or a mapping of locations to warning sets for a batch.

    Raises:
        UnknownLocationError: The supplied place name did not match a known location.

    Examples:
        ```python
        from cwa import alerts

        result = alerts.active("臺北市信義區")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        if location is None or isinstance(
            location, (str, County, Township, Coordinates)
        ):
            return client.alerts.active(location, alert_type=alert_type)
        return client.alerts.active(location, alert_type=alert_type)


@overload
def hazards(  # type: ignore[overload-overlap]
    location: AlertInput | None = None, *, alert_type: AlertType | None = None
) -> AlertSet: ...
@overload
def hazards(
    location: Sequence[AlertInput], *, alert_type: AlertType | None = None
) -> AlertCollection: ...
def hazards(
    location: AlertInput | Sequence[AlertInput] | None = None,
    *,
    alert_type: AlertType | None = None,
) -> AlertSet | AlertCollection:
    """Get township-level rain, cold, heat, wind and fog warnings.

    These come from CWA's CAP hazard products (W-C0033-003 to W-C0033-010),
    which list affected townships and polygons.

    Examples:
        ```python
        from cwa import alerts

        result = alerts.hazards("臺東縣鹿野鄉")
        ```
    """
    from ._client import CWA

    with CWA() as client:
        if location is None or isinstance(
            location, (str, County, Township, Coordinates)
        ):
            return client.alerts.hazards(location, alert_type=alert_type)
        return client.alerts.hazards(location, alert_type=alert_type)
