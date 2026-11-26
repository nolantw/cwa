"""Administrative locations and WGS84 coordinates."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from math import isfinite
from types import MappingProxyType

from ._township_names import TownshipNamespaces, install_namespaces
from .exceptions import AmbiguousLocationError, UnknownLocationError

__all__ = [
    "BatchScope",
    "Coordinates",
    "County",
    "Township",
    "TownshipInput",
    "TownshipScope",
]


def _normalize(name: str) -> str:
    return name.strip().replace("台", "臺")


@dataclass(frozen=True, slots=True, kw_only=True)
class Coordinates:
    """A point in WGS84 decimal degrees."""

    latitude: float
    longitude: float

    def __post_init__(self) -> None:
        if not isfinite(self.latitude) or not -90 <= self.latitude <= 90:
            raise ValueError("Latitude must be finite and between -90 and 90 degrees.")
        if not isfinite(self.longitude) or not -180 <= self.longitude <= 180:
            raise ValueError(
                "Longitude must be finite and between -180 and 180 degrees."
            )


class County(Enum):
    """A Taiwanese county or municipality, identified by its administrative code."""

    CHANGHUA = ("10007", "彰化縣")
    CHIAYI_CITY = ("10020", "嘉義市")
    CHIAYI_COUNTY = ("10010", "嘉義縣")
    HSINCHU_CITY = ("10018", "新竹市")
    HSINCHU_COUNTY = ("10004", "新竹縣")
    HUALIEN = ("10015", "花蓮縣")
    KAOHSIUNG = ("64000", "高雄市")
    KEELUNG = ("10017", "基隆市")
    KINMEN = ("09020", "金門縣")
    LIENCHIANG = ("09007", "連江縣")
    MIAOLI = ("10005", "苗栗縣")
    NANTOU = ("10008", "南投縣")
    NEW_TAIPEI = ("65000", "新北市")
    PENGHU = ("10016", "澎湖縣")
    PINGTUNG = ("10013", "屏東縣")
    TAICHUNG = ("66000", "臺中市")
    TAINAN = ("67000", "臺南市")
    TAIPEI = ("63000", "臺北市")
    TAITUNG = ("10014", "臺東縣")
    TAOYUAN = ("68000", "桃園市")
    YILAN = ("10002", "宜蘭縣")
    YUNLIN = ("10009", "雲林縣")

    def __init__(self, code: str, label: str) -> None:
        self._code = code
        self._label = label

    @property
    def code(self) -> str:
        """The five-character administrative code."""
        return self._code

    @property
    def label(self) -> str:
        """The official Traditional Chinese county or municipality name."""
        return self._label

    @property
    def townships(self) -> tuple[Township, ...]:
        """Townships in administrative code order."""
        return _BY_COUNTY[self]

    @classmethod
    def parse(cls, name: str) -> County:
        """Resolve a full Chinese name or an unambiguous short name."""
        normalized = _normalize(name)
        exact = tuple(county for county in cls if county.label == normalized)
        if exact:
            return exact[0]
        return _resolve(
            name, tuple(county for county in cls if county.label[:-1] == normalized)
        )


@dataclass(frozen=True, slots=True)
class Township(TownshipNamespaces):
    """An administrative district, township or county-administered city.

    The code identifies the township. The coordinates are a reference point
    for location queries.
    """

    code: str
    name: str = field(compare=False)
    county: County = field(compare=False)
    coordinates: Coordinates | None = field(default=None, compare=False)

    @property
    def full_name(self) -> str:
        """The county name followed by the township name."""
        return self.county.label + self.name

    @classmethod
    def parse(cls, name: str) -> Township:
        """Resolve a Chinese name and report ambiguous short names."""
        return _resolve(name, _BY_NAME.get(_normalize(name), ()))


def _resolve[T: (County, Township)](name: str, candidates: tuple[T, ...]) -> T:
    if len(candidates) == 1:
        return candidates[0]
    if candidates:
        raise AmbiguousLocationError(
            name,
            tuple(
                item.label if isinstance(item, County) else item.full_name
                for item in candidates
            ),
        )
    raise UnknownLocationError(f"Unknown location {name!r}.")


def _make(
    county: str, code: str, name: str, latitude: float, longitude: float
) -> Township:
    return Township(
        code, name, County[county], Coordinates(latitude=latitude, longitude=longitude)
    )


_ALL = tuple(sorted(install_namespaces(Township, _make), key=lambda item: item.code))
_BY_COUNTY = MappingProxyType(
    {county: tuple(item for item in _ALL if item.county is county) for county in County}
)


def _index() -> Mapping[str, tuple[Township, ...]]:
    index: dict[str, list[Township]] = {}
    for item in _ALL:
        for name in dict.fromkeys((item.full_name, item.name, item.name[:-1])):
            index.setdefault(_normalize(name), []).append(item)
    return MappingProxyType({name: tuple(items) for name, items in index.items()})


_BY_NAME = _index()

type TownshipInput = Township | str
type TownshipScope = TownshipInput | County
type BatchScope = County | Sequence[TownshipScope]
