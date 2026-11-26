"""Recent felt earthquake reports from the Central Weather Administration."""

from ._earthquake_data import Earthquake, IntensityLevel, ReportedIntensity

__all__ = ["Earthquake", "IntensityLevel", "ReportedIntensity", "latest", "recent"]


def latest() -> Earthquake | None:
    """Retrieve the newest available felt earthquake report."""
    from ._client import CWA

    with CWA() as client:
        return client.earthquakes.latest()


def recent(*, limit: int = 20) -> tuple[Earthquake, ...]:
    """Retrieve reports ordered by earthquake occurrence time."""
    from ._client import CWA

    with CWA() as client:
        return client.earthquakes.recent(limit=limit)
