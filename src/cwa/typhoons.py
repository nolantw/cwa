"""Active tropical cyclones in the CWA analysis feed."""

from ._cyclone_data import CycloneClassification, CycloneTrackPoint, TropicalCyclone

__all__ = ["CycloneClassification", "CycloneTrackPoint", "TropicalCyclone", "active"]


def active() -> tuple[TropicalCyclone, ...]:
    """Retrieve active cyclones, including tropical depressions.

    Returns:
        Active cyclones and their available forecast tracks. An empty tuple
        indicates that the bulletin contains no active cyclones.

    Raises:
        ConfigurationError: The CWA authorization key is missing.
        AuthenticationError: CWA rejected the authorization key.
        TransportError: The request could not reach CWA or timed out.
        UpstreamError: CWA could not serve the request.
        DataValidationError: The cyclone bulletin could not be validated.

    Examples:
        ```python
        from cwa import typhoons

        for cyclone in typhoons.active():
            print(cyclone.name, cyclone.analyzed_at)
        ```
    """
    from ._client import CWA

    with CWA() as client:
        return client.typhoons.active()
