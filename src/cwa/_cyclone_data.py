from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from math import isfinite
from typing import Annotated

from pydantic import BeforeValidator, ConfigDict, ValidationError
from pydantic_xml import BaseXmlModel, element
from pydantic_xml.element.element import SearchMode

from ._source import Source
from ._time import source_time
from ._xml import parse_xml
from .exceptions import DataValidationError
from .locations import Coordinates

CYCLONE_DATASET = "W-C0034-005"
_MAX_AGE = timedelta(hours=12)


class CycloneClassification(Enum):
    """Operational CWA identifier categories."""

    TROPICAL_DEPRESSION = "tropical_depression"
    TYPHOON = "typhoon"


@dataclass(frozen=True, slots=True)
class CycloneTrackPoint:
    """A forecast point with a valid timestamp and optionally reported intensity."""

    valid_at: datetime
    position: Coordinates | None
    pressure: float | None
    max_wind_speed: float | None
    max_gust_speed: float | None


@dataclass(frozen=True, slots=True)
class TropicalCyclone:
    """An active cyclone in the CWA analysis feed."""

    id: str
    year: int
    depression_number: str | None
    typhoon_number: str | None
    name: str | None
    international_name: str | None
    classification: CycloneClassification
    analyzed_at: datetime | None
    position: Coordinates | None
    pressure: float | None
    max_wind_speed: float | None
    max_gust_speed: float | None
    moving_speed: float | None
    moving_direction: str | None
    forecast_track: tuple[CycloneTrackPoint, ...]
    source: Source


type _Timestamp = Annotated[datetime, BeforeValidator(source_time)]


class _XmlRecord(BaseXmlModel, search_mode=SearchMode.UNORDERED):
    model_config = ConfigDict(frozen=True, allow_inf_nan=False)


class _AnalysisFix(_XmlRecord, tag="Fix"):
    time: _Timestamp = element(tag="DateTime")
    longitude: float | None = element(tag="CoordinateLongitude", default=None)
    latitude: float | None = element(tag="CoordinateLatitude", default=None)
    wind: float | None = element(tag="MaxWindSpeed", default=None)
    gust: float | None = element(tag="MaxGustSpeed", default=None)
    pressure: float | None = element(tag="Pressure", default=None)
    moving_speed: float | None = element(tag="MovingSpeed", default=None)
    moving_direction: str | None = element(tag="MovingDirection", default=None)


class _ForecastFix(_XmlRecord, tag="Fix"):
    time: _Timestamp = element(tag="InitialTime")
    lead_hours: int = element(tag="ForecastHour", ge=0)
    longitude: float | None = element(tag="CoordinateLongitude", default=None)
    latitude: float | None = element(tag="CoordinateLatitude", default=None)
    wind: float | None = element(tag="MaxWindSpeed", default=None)
    gust: float | None = element(tag="MaxGustSpeed", default=None)
    pressure: float | None = element(tag="Pressure", default=None)


class _Analysis(_XmlRecord, tag="AnalysisData"):
    fixes: tuple[_AnalysisFix, ...] = element(default=())


class _Forecast(_XmlRecord, tag="ForecastData"):
    fixes: tuple[_ForecastFix, ...] = element(default=())


class _Cyclone(_XmlRecord, tag="TropicalCyclone"):
    year: int = element(tag="Year", ge=1900)
    international_name: str | None = element(tag="TyphoonName", default=None)
    name: str | None = element(tag="CwaTyphoonName", default=None)
    depression_number: str | None = element(tag="CwaTdNo", default=None)
    typhoon_number: str | None = element(tag="CwaTyNo", default=None)
    analysis: _Analysis | None = element(default=None)
    forecast: _Forecast | None = element(default=None)


class _Cyclones(_XmlRecord, tag="TropicalCyclones"):
    entries: tuple[_Cyclone, ...] = element(default=())


class _Records(_XmlRecord, tag="records"):
    cyclones: _Cyclones = element()


class _Envelope(_XmlRecord, tag="dataset"):
    success: bool = element()
    records: _Records = element()


def _position(latitude: float | None, longitude: float | None) -> Coordinates | None:
    if latitude is None or longitude is None:
        return None
    return Coordinates(latitude=latitude, longitude=longitude)


def _nonnegative(value: float | None) -> float | None:
    if value is not None and (not isfinite(value) or value < 0):
        raise ValueError("Cyclone measurements must be finite and nonnegative.")
    return value


def _latest_fixes(fixes: tuple[_ForecastFix, ...]) -> tuple[CycloneTrackPoint, ...]:
    latest = max((fix.time for fix in fixes), default=None)
    track: dict[datetime, CycloneTrackPoint] = {}
    for fix in fixes:
        if fix.time != latest:
            continue
        valid_at = fix.time + timedelta(hours=fix.lead_hours)
        point = CycloneTrackPoint(
            valid_at,
            _position(fix.latitude, fix.longitude),
            _nonnegative(fix.pressure),
            _nonnegative(fix.wind),
            _nonnegative(fix.gust),
        )
        if valid_at in track and point != track[valid_at]:
            raise ValueError("Conflicting cyclone track points.")
        track[valid_at] = point
    return tuple(track[key] for key in sorted(track))


def _cyclone(raw: _Cyclone, fetched: datetime) -> TropicalCyclone:
    if raw.typhoon_number is not None:
        category = CycloneClassification.TYPHOON
        identifier = f"{raw.year}-TY-{raw.typhoon_number}"
    elif raw.depression_number is not None:
        category = CycloneClassification.TROPICAL_DEPRESSION
        identifier = f"{raw.year}-TD-{raw.depression_number}"
    else:
        raise ValueError("Missing CWA cyclone number.")
    fix = (
        max(raw.analysis.fixes, key=lambda item: item.time, default=None)
        if raw.analysis
        else None
    )
    point, pressure, wind, gust, speed, direction = None, None, None, None, None, None
    if fix is not None:
        point = _position(fix.latitude, fix.longitude)
        pressure = _nonnegative(fix.pressure)
        wind = _nonnegative(fix.wind)
        gust = _nonnegative(fix.gust)
        speed_kmh = _nonnegative(fix.moving_speed)
        speed = speed_kmh / 3.6 if speed_kmh is not None else None
        direction = fix.moving_direction
    stamp = fix.time if fix is not None else None
    source = Source(
        CYCLONE_DATASET,
        fetched,
        observed_at=stamp,
        partial=fix is None,
    )
    return TropicalCyclone(
        identifier,
        raw.year,
        raw.depression_number,
        raw.typhoon_number,
        raw.name or raw.international_name,
        raw.international_name,
        category,
        stamp,
        point,
        pressure,
        wind,
        gust,
        speed,
        direction,
        _latest_fixes(raw.forecast.fixes) if raw.forecast else (),
        source,
    )


def cyclones(
    body: bytes, fetched: datetime, as_of: datetime
) -> tuple[TropicalCyclone, ...]:
    root = parse_xml(body, CYCLONE_DATASET, ("dataset",))
    try:
        response = _Envelope.from_xml_tree(root)  # type: ignore[arg-type]
        if not response.success:
            raise ValueError("Expected an operational cyclone bulletin.")
        entries = response.records.cyclones.entries
        result = {_cyclone(raw, fetched) for raw in entries}
        if len({item.id for item in result}) != len(result):
            raise ValueError("Conflicting cyclone identifiers.")
        # CWA keeps the last bulletin of a dissipated cyclone in the feed.
        active = (
            item
            for item in result
            if item.analyzed_at is None or as_of - item.analyzed_at <= _MAX_AGE
        )
        return tuple(sorted(active, key=lambda item: item.id))
    except (ValidationError, ValueError, OverflowError):
        raise DataValidationError(
            f"{CYCLONE_DATASET}: invalid cyclone records."
        ) from None
