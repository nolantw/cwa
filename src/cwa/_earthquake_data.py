from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import IntEnum
from types import MappingProxyType
from typing import Annotated, Literal, overload

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from ._batch import require_sequence
from ._datasets import Dataset
from ._geo import Point, PointInput, coordinates, distances, resolve_point
from ._source import Retrieved, Source
from ._time import source_time
from .exceptions import UnknownLocationError
from .locations import Coordinates, County, Township

type IntensityArea = County | Township
type IntensityInput = IntensityArea | str


_LABELS = ("0", "1", "2", "3", "4", "5弱", "5強", "6弱", "6強", "7")


class IntensityLevel(IntEnum):
    """Ordered categories of the CWA intensity scale."""

    ZERO = 0
    ONE = 1
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE_WEAK = 5
    FIVE_STRONG = 6
    SIX_WEAK = 7
    SIX_STRONG = 8
    SEVEN = 9

    @property
    def label(self) -> str:
        """The CWA intensity label."""
        return _LABELS[self.value]

    def __str__(self) -> str:
        return self.label


_LEVELS: Mapping[str, IntensityLevel] = MappingProxyType(
    {level.label: level for level in IntensityLevel}
)


@dataclass(frozen=True, slots=True)
class ReportedIntensity:
    """A source intensity label and its ordered category, when recognized."""

    label: str
    level: IntensityLevel | None
    county: County | None
    township: Township | None
    description: str | None
    station_id: str | None = None
    station_name: str | None = None


@dataclass(frozen=True, slots=True)
class Earthquake:
    """CWA felt-earthquake report and its original observation scope.

    number is the published report number. Small-area reports, which CWA
    leaves unnumbered, have no number.
    """

    number: str | None
    occurred_at: datetime
    published_at: datetime | None
    revision: str | None
    magnitude: float
    magnitude_scale: str
    depth_km: float
    epicenter: Coordinates
    epicenter_description: str
    maximum_intensity: IntensityLevel | None
    intensities: tuple[ReportedIntensity, ...]
    source: Source
    report_url: str | None
    report_type: str | None

    @overload
    def distance_to(self, location: PointInput) -> float: ...  # type: ignore[overload-overlap]
    @overload
    def distance_to(self, location: Sequence[PointInput]) -> Mapping[Point, float]: ...
    def distance_to(
        self, location: PointInput | Sequence[PointInput]
    ) -> float | Mapping[Point, float]:
        """Return horizontal epicentral distances in kilometres."""
        if isinstance(location, (str, Township, Coordinates)):
            return distances(self.epicenter, (coordinates(resolve_point(location)),))[0]
        require_sequence(location)
        points = tuple(dict.fromkeys(resolve_point(point) for point in location))
        lengths = distances(
            self.epicenter, tuple(coordinates(point) for point in points)
        )
        return MappingProxyType(dict(zip(points, lengths, strict=True)))

    @overload
    def intensity_at(self, location: IntensityInput) -> IntensityLevel | None: ...  # type: ignore[overload-overlap]
    @overload
    def intensity_at(
        self, location: Sequence[IntensityInput]
    ) -> Mapping[IntensityArea, IntensityLevel | None]: ...
    def intensity_at(
        self,
        location: IntensityInput | Sequence[IntensityInput],
    ) -> IntensityLevel | Mapping[IntensityArea, IntensityLevel | None] | None:
        """Look up the published intensity for the exact administrative area."""
        if isinstance(location, (str, County, Township)):
            return self._intensity(_area(location))
        require_sequence(location)
        return MappingProxyType(
            {
                area: self._intensity(area)
                for area in dict.fromkeys(_area(item) for item in location)
            }
        )

    def _intensity(self, area: IntensityArea) -> IntensityLevel | None:
        return max(
            (
                record.level
                for record in self.intensities
                if record.level is not None
                and record.station_id is None
                and (
                    record.township == area
                    if isinstance(area, Township)
                    else record.county is area and record.township is None
                )
            ),
            default=None,
        )


def _area(value: IntensityInput) -> IntensityArea:
    if not isinstance(value, str):
        return value
    try:
        return County.parse(value)
    except UnknownLocationError:
        return Township.parse(value)


class _Record(BaseModel):
    model_config = ConfigDict(frozen=True, allow_inf_nan=False)


type _Timestamp = Annotated[datetime, BeforeValidator(source_time)]


class _Epicenter(_Record):
    latitude: float = Field(alias="EpicenterLatitude", ge=-90, le=90)
    longitude: float = Field(alias="EpicenterLongitude", ge=-180, le=180)
    name: str = Field(alias="Location")


class _Magnitude(_Record):
    scale: str = Field(alias="MagnitudeType")
    value: float = Field(alias="MagnitudeValue")


class _EarthquakeInfo(_Record):
    origin: _Timestamp = Field(alias="OriginTime")
    depth: float = Field(alias="FocalDepth", ge=0)
    epicenter: _Epicenter = Field(alias="Epicenter")
    magnitude: _Magnitude = Field(alias="EarthquakeMagnitude")


class _Station(_Record):
    identifier: str = Field(alias="StationID")
    name: str = Field(alias="StationName")
    intensity: str | int | None = Field(None, alias="SeismicIntensity")


class _ShakingArea(_Record):
    description: str | None = Field(None, alias="AreaDesc")
    county: str | None = Field(None, alias="CountyName")
    township: str | None = Field(None, alias="TownName")
    intensity: str | int | None = Field(None, alias="AreaIntensity")
    stations: tuple[_Station, ...] | None = Field(None, alias="EqStation")


class _Intensity(_Record):
    areas: tuple[_ShakingArea, ...] = Field(alias="ShakingArea")


class _EarthquakeRecord(_Record):
    identifier: str | int = Field(alias="EarthquakeNo")
    published: _Timestamp | None = Field(None, alias="IssueTime")
    revision: str | int | None = Field(None, alias="Revision")
    url: str | None = Field(None, alias="Web")
    kind: str | None = Field(None, alias="ReportType")
    info: _EarthquakeInfo = Field(alias="EarthquakeInfo")
    intensity: _Intensity | None = Field(None, alias="Intensity")


class _Records(_Record):
    reports: tuple[_EarthquakeRecord, ...] = Field(alias="Earthquake")
    published: _Timestamp | None = Field(None, alias="IssueTime")


class EarthquakeDataset(_Record):
    records: _Records


type Language = Literal["zh-TW", "en"]

REPORTS = (
    Dataset("E-A0015-001", EarthquakeDataset.model_validate),
    Dataset("E-A0016-001", EarthquakeDataset.model_validate),
)
ENGLISH_REPORTS = (
    Dataset("E-A0015-002", EarthquakeDataset.model_validate),
    Dataset("E-A0016-002", EarthquakeDataset.model_validate),
)


def report_products(language: Language) -> tuple[Dataset[EarthquakeDataset], ...]:
    if language == "zh-TW":
        return REPORTS
    if language == "en":
        return ENGLISH_REPORTS
    raise ValueError('language must be "zh-TW" or "en".')


def _english_county(name: str) -> County:
    # English reports name counties such as "Chiayi City" or "Hualien County".
    key = name.strip().upper().replace(" ", "_")
    for candidate in (key, key.removesuffix("_COUNTY").removesuffix("_CITY")):
        if candidate in County.__members__:
            return County[candidate]
    raise UnknownLocationError(f"Unknown county {name!r}.")


def _location(area: _ShakingArea) -> tuple[County | None, Township | None]:
    if not area.county:
        return None, None
    try:
        county = (
            County.parse(area.county)
            if not area.county.isascii()
            else _english_county(area.county)
        )
    except UnknownLocationError:
        return None, None
    if area.township:
        try:
            return county, Township.parse(county.label + area.township)
        except UnknownLocationError:
            return county, None
    return county, None


def _intensity_level(value: str) -> IntensityLevel | None:
    normalized = "".join(value.split()).removesuffix("級")
    return _LEVELS.get(normalized)


def _intensities(report: _EarthquakeRecord) -> tuple[ReportedIntensity, ...]:
    if report.intensity is None:
        return ()
    result: list[ReportedIntensity] = []
    for area in report.intensity.areas:
        county, town = _location(area)
        if area.intensity is not None and str(area.intensity).strip():
            label = str(area.intensity)
            result.append(
                ReportedIntensity(
                    label,
                    _intensity_level(label),
                    county if area.township is None or town is not None else None,
                    town,
                    area.description,
                )
            )
        for station in area.stations or ():
            if station.intensity is not None and str(station.intensity).strip():
                label = str(station.intensity)
                result.append(
                    ReportedIntensity(
                        label,
                        _intensity_level(label),
                        county,
                        town,
                        area.description,
                        station.identifier,
                        station.name,
                    )
                )
    return tuple(result)


def _report(
    record: _EarthquakeRecord,
    source: Source,
) -> Earthquake:
    info = record.info
    intensities = _intensities(record)
    number = str(record.identifier)
    return Earthquake(
        None if number.endswith("000") else number,
        info.origin,
        source.issued_at,
        None if record.revision is None else str(record.revision),
        info.magnitude.value,
        info.magnitude.scale,
        info.depth,
        Coordinates(
            latitude=info.epicenter.latitude, longitude=info.epicenter.longitude
        ),
        info.epicenter.name,
        max(
            (item.level for item in intensities if item.level is not None), default=None
        ),
        intensities,
        source,
        record.url,
        record.kind,
    )


def recent_reports(
    datasets: Mapping[Dataset[EarthquakeDataset], Retrieved[EarthquakeDataset]],
    limit: int,
    products: tuple[Dataset[EarthquakeDataset], ...] = REPORTS,
) -> tuple[Earthquake, ...]:
    reports: dict[tuple[str | None, datetime | None], Earthquake] = {}
    for product in products:
        retrieved = datasets[product]
        response = retrieved.value.records
        for raw in response.reports:
            publication = raw.published or (
                response.published if len(response.reports) == 1 else None
            )
            report = _report(
                raw,
                Source(
                    product.id,
                    retrieved.retrieved_at,
                    publication,
                    observed_at=raw.info.origin,
                ),
            )
            key = (
                (report.report_url, None)
                if report.report_url
                else (report.number, report.occurred_at)
            )
            existing = reports.get(key)
            if existing is None or (
                report.published_at is not None
                and (
                    existing.published_at is None
                    or report.published_at > existing.published_at
                )
            ):
                reports[key] = report
    return tuple(
        sorted(
            reports.values(),
            key=lambda report: (
                -report.occurred_at.timestamp(),
                report.number or "",
                report.source.dataset_id,
            ),
        )[:limit]
    )
