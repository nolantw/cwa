from math import isfinite
from types import MappingProxyType

from pyproj import Geod

from .exceptions import UnknownLocationError
from .locations import Coordinates, County, Township

type Point = Township | Coordinates
type PointInput = Point | str

_COUNTIES = MappingProxyType({county.code: county for county in County})
_TOWNS = MappingProxyType(
    {town.code: town for county in County for town in county.townships}
)
_GEOD = Geod(ellps="WGS84")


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


def distances(
    origin: Coordinates, targets: tuple[Coordinates, ...]
) -> tuple[float, ...]:
    if not targets:
        return ()
    _, _, metres = _GEOD.inv(
        [origin.longitude] * len(targets),
        [origin.latitude] * len(targets),
        [point.longitude for point in targets],
        [point.latitude for point in targets],
    )
    return tuple(
        0.0 if point == origin else value / 1000
        for point, value in zip(targets, metres, strict=True)
    )
