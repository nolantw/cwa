from collections.abc import Callable, Sequence
from functools import cache
from math import isfinite
from types import MappingProxyType

from .exceptions import UnknownLocationError
from .locations import Coordinates, County, Township

type Point = Township | Coordinates
type PointInput = Point | str
type _Inverse = Callable[[Coordinates, tuple[Coordinates, ...]], Sequence[float]]

_COUNTIES = MappingProxyType({county.code: county for county in County})
_TOWNS = MappingProxyType(
    {town.code: town for county in County for town in county.townships}
)


def county_by_code(code: str) -> County | None:
    return _COUNTIES.get(code)


def township_by_code(code: str) -> Township | None:
    return _TOWNS.get(code)


def resolve_point(location: PointInput) -> Point:
    return Township.parse(location) if isinstance(location, str) else location


def coordinates(point: Point) -> Coordinates:
    if isinstance(point, Coordinates):
        return point
    if point.coordinates is None:
        raise UnknownLocationError(f"No reference point for {point.full_name}.")
    return point.coordinates


def validate_distance(distance: float | None) -> None:
    if distance is not None and (not isfinite(distance) or distance < 0):
        raise ValueError("max_distance_km must be finite and nonnegative.")


def _geographiclib(
    origin: Coordinates, targets: tuple[Coordinates, ...]
) -> Sequence[float]:
    from geographiclib.geodesic import Geodesic

    wgs84 = Geodesic.WGS84
    return [
        wgs84.Inverse(
            origin.latitude,
            origin.longitude,
            point.latitude,
            point.longitude,
            Geodesic.DISTANCE,
        )["s12"]
        for point in targets
    ]


@cache
def _inverse() -> _Inverse:
    # PyProj runs Karney's algorithm from GeographicLib's C port, vectorised.
    try:
        from pyproj import Geod
    except ModuleNotFoundError as error:
        if error.name != "pyproj":
            raise
        return _geographiclib
    geod = Geod(ellps="WGS84")

    def inverse(
        origin: Coordinates, targets: tuple[Coordinates, ...]
    ) -> Sequence[float]:
        metres: Sequence[float] = geod.inv(
            [origin.longitude] * len(targets),
            [origin.latitude] * len(targets),
            [point.longitude for point in targets],
            [point.latitude for point in targets],
        )[2]
        return metres

    return inverse


def distances(
    origin: Coordinates, targets: tuple[Coordinates, ...]
) -> tuple[float, ...]:
    if not targets:
        return ()
    metres = _inverse()(origin, targets)
    return tuple(
        0.0 if point == origin else value / 1000
        for point, value in zip(targets, metres, strict=True)
    )
