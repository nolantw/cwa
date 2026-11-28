"""Active tropical cyclones in the CWA analysis feed."""

from ._cyclone_data import CycloneClassification, CycloneTrackPoint, TropicalCyclone

__all__ = ["CycloneClassification", "CycloneTrackPoint", "TropicalCyclone", "active"]


def active() -> tuple[TropicalCyclone, ...]:
    """Retrieve active cyclones, including tropical depressions."""
    from ._client import CWA

    with CWA() as client:
        return client.typhoons.active()
