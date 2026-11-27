from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import Enum
from types import MappingProxyType
from typing import TYPE_CHECKING, overload

from ._batch import ResultMapping
from ._geo import county_by_code, township_by_code
from ._optional import require
from ._source import Retrieved, Source
from ._time import source_time
from ._xml import CAP_NAMESPACE, CWA_NAMESPACES, Element, optional, parse_xml, required
from .exceptions import (
    AmbiguousLocationError,
    DataValidationError,
    UnknownLocationError,
)
from .locations import Coordinates, County, Township

if TYPE_CHECKING:
    from shapely import Polygon

REGIONAL = "W-C0033-001"
EVENTS = "W-C0033-002"
TYPHOON_CAP = "W-C0034-001"
ALERT_PRODUCTS = (REGIONAL, EVENTS, TYPHOON_CAP)
_XML_ROOTS = tuple(
    f"{{{ns}}}{tag}"
    for ns, tag in zip(CWA_NAMESPACES, ("cwaopendata", "cwbopendata"), strict=True)
)
_MAX_REGIONAL_AGE = timedelta(hours=24)

type AlertScope = County | Township | Coordinates
type AlertInput = AlertScope | str


class Match(Enum):
    """Whether published coverage includes the requested location."""

    YES = "yes"
    NO = "no"
    UNKNOWN = "unknown"


class AlertType(Enum):
    """Weather hazard categories reported by CWA."""

    RAIN = "rain"
    FOG = "fog"
    WIND = "wind"
    COLD = "cold"
    HEAT = "heat"
    TYPHOON = "typhoon"
    THUNDERSTORM = "thunderstorm"
    OTHER = "other"


# CAP products that list each hazard by township, with polygons.
HAZARD_PRODUCTS: Mapping[str, AlertType] = MappingProxyType(
    {
        "W-C0033-003": AlertType.RAIN,
        "W-C0033-004": AlertType.COLD,
        "W-C0033-005": AlertType.HEAT,
        "W-C0033-006": AlertType.WIND,
        "W-C0033-010": AlertType.FOG,
    }
)


def _category(label: str) -> AlertType:
    if label in ("大雨", "豪雨", "大豪雨", "超大豪雨", "豪大雨"):
        return AlertType.RAIN
    return {
        "濃霧": AlertType.FOG,
        "陸上強風": AlertType.WIND,
        "低溫": AlertType.COLD,
        "高溫": AlertType.HEAT,
        "颱風": AlertType.TYPHOON,
        "大雷雨": AlertType.THUNDERSTORM,
    }.get(label, AlertType.OTHER)


@dataclass(frozen=True, slots=True)
class AffectedArea:
    """Published area label and any verified administrative identity."""

    label: str
    county: County | None = None
    township: Township | None = None


@dataclass(frozen=True, slots=True)
class Alert:
    """Original warning text, validity and published spatial coverage."""

    identifier: str | None
    type: AlertType
    phenomena: str
    title: str
    text: str | None
    status: str | None
    severity: str | None
    issued_at: datetime | None
    effective_at: datetime
    expires_at: datetime
    areas: tuple[AffectedArea, ...]
    source: Source
    polygons: tuple[tuple[Coordinates, ...], ...] = ()
    geometry_complete: bool = False

    @property
    def geometry(self) -> tuple[Polygon, ...]:
        """Return the valid published polygons as Shapely geometries."""
        require("geo", "shapely", feature="precise geometry operations")
        from shapely import Polygon

        shapes = (
            Polygon(tuple((point.longitude, point.latitude) for point in ring))
            for ring in self.polygons
        )
        return tuple(shape for shape in shapes if shape.is_valid and not shape.is_empty)

    def contains(self, coordinates: Coordinates) -> Match:
        """Check whether warnings cover a coordinate, including boundaries."""
        geometry = self.geometry
        from shapely import Point

        point = Point(coordinates.longitude, coordinates.latitude)
        if any(polygon.covers(point) for polygon in geometry):
            return Match.YES
        complete = self.geometry_complete and len(geometry) == len(self.polygons)
        return Match.NO if complete else Match.UNKNOWN

    def affects(self, location: AlertInput) -> Match:
        """Match administrative scopes and coordinates against published coverage."""
        area = resolve_scope(location)
        if isinstance(area, Coordinates):
            return self.contains(area)
        unknown = not self.areas
        county = area if isinstance(area, County) else area.county
        for item in self.areas:
            if item.county is None:
                unknown = True
            elif item.county is county:
                if isinstance(area, County) or item.township == area:
                    return Match.YES
                if item.township is None:
                    unknown = True
        return Match.UNKNOWN if unknown else Match.NO


@dataclass(frozen=True, slots=True)
class AlertSet(Sequence[Alert]):
    """Warnings and coverage metadata at the captured reference time."""

    alerts: tuple[Alert, ...]
    as_of: datetime
    sources: tuple[Source, ...]

    @property
    def complete(self) -> bool:
        """Whether all queried feeds were fresh and structurally complete."""
        return all(not source.stale and not source.partial for source in self.sources)

    def __iter__(self) -> Iterator[Alert]:
        return iter(self.alerts)

    def __len__(self) -> int:
        return len(self.alerts)

    @overload
    def __getitem__(self, index: int, /) -> Alert: ...
    @overload
    def __getitem__(self, index: slice, /) -> tuple[Alert, ...]: ...
    def __getitem__(self, index: int | slice, /) -> Alert | tuple[Alert, ...]:
        return self.alerts[index]

    def for_scope(
        self, scope: AlertScope | None, alert_type: AlertType | None = None
    ) -> AlertSet:
        """Retain definite matches and warnings with uncertain coverage."""
        return replace(
            self,
            alerts=tuple(
                item
                for item in self.alerts
                if (alert_type is None or item.type is alert_type)
                and (scope is None or item.affects(scope) is not Match.NO)
            ),
        )


@dataclass(frozen=True, slots=True, eq=False)
class AlertCollection(ResultMapping[AlertScope, AlertSet]):
    """Warnings indexed by location."""


def resolve_scope(value: AlertInput) -> AlertScope:
    if isinstance(value, str):
        try:
            return County.parse(value)
        except UnknownLocationError:
            return Township.parse(value)
    return value


def _area(label: str, code: str | None = None) -> AffectedArea:
    if code:
        town = township_by_code(code)
        if town is not None:
            return AffectedArea(label, town.county, town)
        county = county_by_code(code)
        if county is not None:
            return AffectedArea(label, county)
    try:
        county = County.parse(label)
    except (UnknownLocationError, AmbiguousLocationError):
        try:
            town = Township.parse(label)
        except (UnknownLocationError, AmbiguousLocationError):
            return AffectedArea(label)
        return AffectedArea(label, town.county, town)
    return AffectedArea(label, county)


def _active(start: datetime, end: datetime, as_of: datetime) -> bool:
    if end < start:
        raise ValueError("Warning end precedes its start.")
    return start <= as_of < end


def _valid(node: Element, prefix: str = "validTime/") -> tuple[datetime, datetime]:
    return source_time(required(node, prefix + "startTime")), source_time(
        required(node, prefix + "endTime")
    )


def _datastore_records(root: Element) -> Element:
    records = root.find("records")
    if records is None or required(root, "success") != "true":
        raise ValueError("Expected a successful warning dataset.")
    return records


def _timestamp(node: Element, path: str) -> datetime | None:
    value = optional(node, path)
    return source_time(value) if value is not None else None


def _regional(
    root: Element, as_of: datetime, fetched: datetime
) -> tuple[Source, tuple[Alert, ...]]:
    datastore = root.tag == "dataset"
    sent = _timestamp(root, "sent")
    status = optional(root, "status")
    identifier = optional(root, "identifier")
    stale = sent is not None and not timedelta(0) <= as_of - sent <= _MAX_REGIONAL_AGE
    locations = (
        _datastore_records(root).findall("location")
        if datastore
        else root.findall("dataset/location")
    )
    coverage: set[County] = set()
    warnings: list[Alert] = []
    source = Source(REGIONAL, fetched, updated_at=sent, stale=stale)
    for node in locations:
        label = required(node, "locationName")
        area = _area(label, optional(node, "geocode"))
        if area.county is not None:
            coverage.add(area.county)
        for info in node.findall("hazardConditions/hazards"):
            if info.find("info") is None and info.find("validTime") is None:
                continue
            name = required(info, "info/phenomena")
            start, end = _valid(info)
            if (status == "Actual" or (datastore and status is None)) and _active(
                start, end, as_of
            ):
                warnings.append(
                    Alert(
                        identifier,
                        _category(name),
                        name,
                        name,
                        None,
                        status,
                        optional(info, "info/significance"),
                        sent,
                        start,
                        end,
                        (area,),
                        source,
                    )
                )
    source = replace(
        source,
        partial=len(coverage) < len(County)
        or status not in (None, "Actual")
        # The live datastore response never carries a send time.
        or (sent is None and not datastore),
    )
    return source, tuple(replace(item, source=source) for item in warnings)


def _events(
    root: Element, as_of: datetime, fetched: datetime
) -> tuple[Source, tuple[Alert, ...]]:
    datastore = root.tag == "dataset"
    sent = _timestamp(root, "sent")
    status = optional(root, "status")
    identifier = optional(root, "identifier")
    datasets = (
        _datastore_records(root).findall("record")
        if datastore
        else root.findall("dataset")
    )
    if not datasets and not datastore:
        raise ValueError("Missing weather event dataset.")
    updates = tuple(
        stamp
        for dataset in datasets
        if (stamp := _timestamp(dataset, "datasetInfo/update")) is not None
    )
    source = Source(
        EVENTS,
        fetched,
        updated_at=sent or max(updates, default=None),
        partial=status not in (None, "Actual"),
    )
    if source.partial or optional(root, "msgType") == "Cancel":
        return source, ()
    result: list[Alert] = []
    for dataset in datasets:
        hazards = dataset.findall("hazardConditions/hazards/hazard/info")
        if not hazards:
            continue
        issued = source_time(required(dataset, "datasetInfo/issueTime"))
        start, end = _valid(dataset, "datasetInfo/validTime/")
        if not _active(start, end, as_of):
            continue
        for info in hazards:
            phenomena = required(info, "phenomena")
            areas = tuple(
                _area(required(node, "locationName"), optional(node, "geocode"))
                for node in info.findall("affectedAreas/location")
            )
            result.append(
                Alert(
                    identifier,
                    _category(phenomena),
                    phenomena,
                    optional(dataset, "datasetInfo/datasetDescription") or phenomena,
                    optional(dataset, "contents/content/contentText"),
                    status,
                    optional(info, "significance"),
                    issued,
                    start,
                    end,
                    areas,
                    replace(
                        source,
                        issued_at=issued,
                        updated_at=_timestamp(dataset, "datasetInfo/update") or sent,
                    ),
                )
            )
    return source, tuple(result)


def _ring(value: str) -> tuple[Coordinates, ...] | None:
    try:
        points = tuple(
            Coordinates(latitude=float(lat), longitude=float(lon))
            for lat, lon in (token.split(",") for token in value.split())
        )
    except (TypeError, ValueError):
        return None
    return points if len(points) >= 4 and points[0] == points[-1] else None


def _cap(
    root: Element,
    as_of: datetime,
    fetched: datetime,
    dataset: str = TYPHOON_CAP,
    alert_type: AlertType = AlertType.TYPHOON,
    *,
    upcoming: bool = False,
) -> tuple[Source, tuple[Alert, ...]]:
    datastore = root.tag == "dataset"
    identifier, status = optional(root, "identifier"), optional(root, "status")
    sent = _timestamp(root, "sent")
    message = optional(root, "msgType")
    source = Source(dataset, fetched, sent, partial=status not in (None, "Actual"))
    if source.partial or (message is not None and message not in ("Alert", "Update")):
        return source, ()
    result: list[Alert] = []
    content = _datastore_records(root) if datastore else root
    for info in content.findall("info"):
        if optional(info, "language") not in (None, "zh-TW"):
            continue
        if optional(info, "urgency") == "Past":
            continue
        effective = _timestamp(info, "onset") or _timestamp(info, "effective") or sent
        if effective is None:
            raise ValueError("Missing warning start.")
        expires = source_time(required(info, "expires"))
        # Hazard products also list issued warnings that start later.
        if not _active(effective, expires, as_of) and not (
            upcoming and as_of < expires
        ):
            continue
        areas = info.findall("area")
        polygons: list[tuple[Coordinates, ...]] = []
        complete = bool(areas)
        for node in areas:
            rings = node.findall("polygon")
            valid = tuple(
                value for ring in rings if (value := _ring(ring.text or "")) is not None
            )
            polygons.extend(valid)
            complete &= (
                bool(rings) and len(valid) == len(rings) and node.find("circle") is None
            )
        phenomena = required(info, "event")
        description = info.find("description")
        text = (
            " ".join(part.strip() for part in description.itertext() if part.strip())
            if description is not None
            else None
        )
        result.append(
            Alert(
                identifier,
                alert_type,
                phenomena,
                optional(info, "headline") or phenomena,
                text,
                status,
                optional(info, "severity"),
                sent,
                effective,
                expires,
                tuple(_area(required(node, "areaDesc")) for node in areas),
                source,
                tuple(polygons),
                complete,
            )
        )
    return source, tuple(result)


def hazard_warnings(
    bodies: Mapping[str, Retrieved[bytes]], as_of: datetime
) -> AlertSet:
    sources: list[Source] = []
    records: list[Alert] = []
    for dataset, alert_type in HAZARD_PRODUCTS.items():
        try:
            body = bodies[dataset]
            # Some responses put the dataset root in the CAP namespace.
            roots = ("dataset", f"{{{CAP_NAMESPACE}}}dataset")
            root = parse_xml(body.value, dataset, roots)
            source, items = _cap(
                root, as_of, body.retrieved_at, dataset, alert_type, upcoming=True
            )
        except ValueError as error:
            raise DataValidationError(
                f"{dataset}: warning structure is invalid."
            ) from error
        sources.append(source)
        records.extend(items)
    return AlertSet(
        tuple(sorted(records, key=lambda item: (item.effective_at, item.phenomena))),
        as_of,
        tuple(sources),
    )


def active_warnings(
    bodies: Mapping[str, Retrieved[bytes]], as_of: datetime
) -> AlertSet:
    sources: list[Source] = []
    records: list[Alert] = []
    regional: tuple[Alert, ...] = ()
    for dataset, parser in (
        (REGIONAL, _regional),
        (EVENTS, _events),
        (TYPHOON_CAP, _cap),
    ):
        roots = _XML_ROOTS if dataset != TYPHOON_CAP else (f"{{{CAP_NAMESPACE}}}alert",)
        try:
            body = bodies[dataset]
            root = parse_xml(body.value, dataset, (*roots, "dataset"))
            source, items = parser(root, as_of, body.retrieved_at)
        except ValueError as error:
            raise DataValidationError(
                f"{dataset}: warning structure is invalid."
            ) from error
        sources.append(source)
        if dataset == REGIONAL:
            regional = items
        else:
            records.extend(items)
    for item in regional:
        county = item.areas[0].county
        if county is None or not any(
            record.type is item.type
            and record.phenomena == item.phenomena
            and record.affects(county) == Match.YES
            for record in records
        ):
            records.append(item)
    return AlertSet(
        tuple(
            sorted(
                records,
                key=lambda item: (
                    item.effective_at,
                    item.identifier or "",
                    item.phenomena,
                ),
            )
        ),
        as_of,
        tuple(sources),
    )
