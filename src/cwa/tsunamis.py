"""Tsunami reports, warnings and cancellations from CWA."""

from ._tsunami_data import Tsunami, TsunamiArea, TsunamiEarthquake, TsunamiStation

__all__ = [
    "Tsunami",
    "TsunamiArea",
    "TsunamiEarthquake",
    "TsunamiStation",
    "latest",
    "recent",
]


def recent(*, limit: int = 20) -> tuple[Tsunami, ...]:
    """Return tsunami reports, newest first.

    Examples:
        ```python
        from cwa import tsunamis

        reports = tsunamis.recent(limit=5)
        ```
    """
    from ._client import CWA

    with CWA() as client:
        return client.tsunamis.recent(limit=limit)


def latest() -> Tsunami | None:
    """Return the newest tsunami report, or None when there is none."""
    from ._client import CWA

    with CWA() as client:
        return client.tsunamis.latest()
