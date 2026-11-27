"""Recent felt earthquake reports from the Central Weather Administration."""

from ._earthquake_data import Earthquake, IntensityLevel, Language, ReportedIntensity

__all__ = [
    "Earthquake",
    "IntensityLevel",
    "Language",
    "ReportedIntensity",
    "latest",
    "recent",
]


def latest(*, language: Language = "zh-TW") -> Earthquake | None:
    """Retrieve the newest available felt earthquake report.

    language="en" reads CWA's English reports (E-A0015-002, E-A0016-002).
    """
    from ._client import CWA

    with CWA() as client:
        return client.earthquakes.latest(language=language)


def recent(*, limit: int = 20, language: Language = "zh-TW") -> tuple[Earthquake, ...]:
    """Retrieve reports ordered by earthquake occurrence time.

    language="en" reads CWA's English reports (E-A0015-002, E-A0016-002).
    """
    from ._client import CWA

    with CWA() as client:
        return client.earthquakes.recent(limit=limit, language=language)
