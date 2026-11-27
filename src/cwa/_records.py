"""Shared field types for CWA records decoded with Pydantic."""

from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from datetime import date, datetime
from math import isfinite
from operator import attrgetter
from types import MappingProxyType
from typing import Annotated, Any, cast

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict

from ._batch import require_sequence
from ._geo import county_by_code, township_by_code
from ._time import source_time
from .exceptions import NotFoundError
from .locations import County, Township

# Spellings CWA uses for a value that was not observed or not published.
_MISSING = frozenset(
    {"", "-", "--", "X", "None", "**", "-99", "-99.0", "-990", "-990.0", "-998"}
    | {"-998.0", "-999"}
)


class Record(BaseModel):
    """An immutable record decoded from a CWA response."""

    model_config = ConfigDict(frozen=True, allow_inf_nan=False, populate_by_name=True)


def _missing(value: object) -> bool:
    return value is None or (isinstance(value, str) and value.strip() in _MISSING)


def _number(value: object) -> float | None:
    if _missing(value) or value in (-99, -990, -998):
        return None
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError("Expected a number.")
    number = float(value)
    if not isfinite(number):
        raise ValueError("Expected a finite number.")
    return number


def _rainfall(value: object) -> float | None:
    # "T" marks a trace of rain, less than 0.1 mm.
    return 0.0 if isinstance(value, str) and value.strip() == "T" else _number(value)


def _text(value: object) -> str | None:
    if _missing(value):
        return None
    if not isinstance(value, str):
        raise ValueError("Expected text.")
    return value.strip()


def _time(value: object) -> datetime | None:
    return None if _missing(value) else source_time(value)


def _date(value: object) -> date | None:
    if _missing(value):
        return None
    if isinstance(value, str):
        return date.fromisoformat(value.strip()[:10])
    if isinstance(value, date):
        return value
    raise ValueError("Expected an ISO date.")


def _county(value: object) -> County | None:
    if _missing(value):
        return None
    if not isinstance(value, str):
        raise ValueError("Expected a county name.")
    return county_by_code(value) or County.parse(value)


def _township(value: object) -> Township | None:
    return township_by_code(value) if isinstance(value, str) else None


type Number = Annotated[float | None, BeforeValidator(_number)]
type Rainfall = Annotated[float | None, BeforeValidator(_rainfall)]
type Text = Annotated[str | None, BeforeValidator(_text)]
type Time = Annotated[datetime, BeforeValidator(source_time)]
type OptionalTime = Annotated[datetime | None, BeforeValidator(_time)]
type Day = Annotated[date, BeforeValidator(_date)]
type OptionalDay = Annotated[date | None, BeforeValidator(_date)]
type CountyName = Annotated[County | None, BeforeValidator(_county)]
type TownshipCode = Annotated[Township | None, BeforeValidator(_township)]


def pick[V, K: Hashable](
    items: Iterable[V],
    keys: Callable[[V], Iterable[K]],
    wanted: object,
    normalize: Callable[[Any], K],
    label: str,
) -> tuple[V, ...] | V | Mapping[K, V]:
    """Select all items, the item matching one key, or a mapping for a sequence.

    A str or non-iterable value is one key; ordered sequences are batches.
    """
    values = tuple(items)
    if wanted is None:
        return values
    index: dict[K, V] = {}
    for item in values:
        for key in keys(item):
            index.setdefault(key, item)

    def find(value: object) -> tuple[K, V]:
        key = normalize(value)
        if key not in index:
            raise NotFoundError(f"{label} {value!r} is not in the response.")
        return key, index[key]

    # Sets and generators are rejected below rather than treated as one key.
    if isinstance(wanted, str) or not isinstance(wanted, Iterable):
        return find(wanted)[1]
    batch = cast(Sequence[object], wanted)
    require_sequence(batch)
    return MappingProxyType(dict(find(value) for value in batch))


def ordered(attribute: str) -> AfterValidator:
    """Sort a validated tuple by an attribute; CWA lists arrive unordered."""
    key = attrgetter(attribute)

    def sort(items: tuple[Any, ...]) -> tuple[Any, ...]:
        return tuple(sorted(items, key=lambda item: (key(item) is None, key(item))))

    return AfterValidator(sort)
