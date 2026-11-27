"""Climate statistics: C-B0024-001, C-B0025-001, C-B0027-001, C-B0074 and O-A0006-002."""

from typing import Annotated, Any, cast

from pydantic import AliasPath, Field, model_validator

from ._datasets import Dataset
from ._records import (
    CountyName,
    Day,
    Number,
    OptionalDay,
    Rainfall,
    Record,
    Text,
    Time,
    ordered,
)

_STATION = "station"


class ClimateStation(Record):
    """A climate station. attribute is, for example, 署屬有人氣象站."""

    id: str = Field(validation_alias="StationID")
    name: str = Field(validation_alias="StationName")
    name_en: Text = Field(None, validation_alias="StationNameEN")
    attribute: Text = Field(None, validation_alias="StationAttribute")


# --- C-B0024-001: hourly observations and daily temperature, last 24 hours.


class HourlyClimate(Record):
    """An hourly record. Precipitation is in mm; "T" (trace) is 0.0.

    wind_direction keeps CWA's text, such as "X,X" when not observed.
    """

    time: Time = Field(validation_alias="DateTime")
    pressure: Number = Field(
        None, validation_alias=AliasPath("weatherElements", "AirPressure")
    )
    temperature: Number = Field(
        None, validation_alias=AliasPath("weatherElements", "AirTemperature")
    )
    humidity: Number = Field(
        None, validation_alias=AliasPath("weatherElements", "RelativeHumidity")
    )
    wind_speed: Number = Field(
        None, validation_alias=AliasPath("weatherElements", "WindSpeed")
    )
    wind_direction: Text = Field(
        None, validation_alias=AliasPath("weatherElements", "WindDirection")
    )
    precipitation: Rainfall = Field(
        None, validation_alias=AliasPath("weatherElements", "Precipitation")
    )
    sunshine_hours: Number = Field(
        None, validation_alias=AliasPath("weatherElements", "SunshineDuration")
    )


class DailyTemperature(Record):
    """Daily maximum, minimum and mean air temperature in °C."""

    date: Day = Field(validation_alias="Date")
    maximum: Number = Field(None, validation_alias="Maximum")
    minimum: Number = Field(None, validation_alias="Minimum")
    mean: Number = Field(None, validation_alias="Mean")


class DailyClimate(Record):
    """A station's hourly records and daily temperature statistics."""

    station: ClimateStation = Field(validation_alias=_STATION)
    hours: Annotated[tuple[HourlyClimate, ...], ordered("time")] = Field(
        (), validation_alias=AliasPath("stationObsTimes", "stationObsTime")
    )
    temperatures: Annotated[tuple[DailyTemperature, ...], ordered("date")] = Field(
        (),
        validation_alias=AliasPath("stationObsStatistics", "AirTemperature", "daily"),
    )


class _DailyRecords(Record):
    locations: tuple[DailyClimate, ...] = Field(validation_alias="location")


class DailyClimateDataset(Record):
    """Decoded C-B0024-001 response."""

    records: _DailyRecords


# --- C-B0025-001: daily precipitation and monthly totals this year.


class DailyRainfall(Record):
    """Daily precipitation in mm; "T" (trace) is 0.0."""

    date: Day = Field(validation_alias="Date")
    precipitation: Rainfall = Field(
        None, validation_alias=AliasPath("weatherElements", "Precipitation")
    )


class MonthlyRainfall(Record):
    """Monthly precipitation total in mm. year_month is "YYYY-MM"."""

    year_month: str = Field(validation_alias="YearMonth")
    total: Rainfall = Field(None, validation_alias="Total")


class RainfallRecord(Record):
    """A station's daily and monthly precipitation."""

    station: ClimateStation = Field(validation_alias=_STATION)
    days: Annotated[tuple[DailyRainfall, ...], ordered("date")] = Field(
        (), validation_alias=AliasPath("stationObsTimes", "stationObsTime")
    )
    months: Annotated[tuple[MonthlyRainfall, ...], ordered("year_month")] = Field(
        (),
        validation_alias=AliasPath("stationObsStatistics", "Precipitation", "monthly"),
    )


class _RainfallRecords(Record):
    locations: tuple[RainfallRecord, ...] = Field(validation_alias="location")


class RainfallDataset(Record):
    """Decoded C-B0025-001 response."""

    records: _RainfallRecords


# --- C-B0027-001: monthly climate normals.

# Source element and statistic names, and the MonthlyNormal field each fills.
_NORMALS = {
    ("AirPressure", "Mean"): "pressure",
    ("AirTemperature", "Mean"): "temperature",
    ("AirTemperature", "Maximum"): "max_temperature",
    ("AirTemperature", "Minimum"): "min_temperature",
    ("AirTemperature", "maxGE30Days"): "days_max_at_least_30",
    ("AirTemperature", "meanGE25Days"): "days_mean_at_least_25",
    ("AirTemperature", "minLE10Days"): "days_min_at_most_10",
    ("RelativeHumidity", "Mean"): "humidity",
    ("CloudAmount", "Mean"): "cloud_amount",
    ("SunshineDuration", "Total"): "sunshine_hours",
    ("Precipitation", "Accumulation"): "precipitation",
    ("Precipitation", "GE01Days"): "days_precipitation_at_least_0_1",
    ("WindSpeed", "Mean"): "wind_speed",
}


class MonthlyNormal(Record):
    """Average conditions for one calendar month.

    Units: hPa, °C, %, tenths of sky (cloud), hours, mm and m/s. The days_
    fields are the mean number of days per month meeting the threshold.
    """

    month: int
    pressure: Number = None
    temperature: Number = None
    max_temperature: Number = None
    min_temperature: Number = None
    days_max_at_least_30: Number = None
    days_mean_at_least_25: Number = None
    days_min_at_most_10: Number = None
    humidity: Number = None
    cloud_amount: Number = None
    sunshine_hours: Number = None
    precipitation: Number = None
    days_precipitation_at_least_0_1: Number = None
    wind_speed: Number = None


class ClimateNormals(Record):
    """A station's monthly normals over first_year to last_year."""

    station: ClimateStation
    first_year: int | None = None
    last_year: int | None = None
    months: tuple[MonthlyNormal, ...]

    @model_validator(mode="before")
    @classmethod
    def _pivot(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        fields = cast(dict[str, Any], value)
        if "months" in fields:
            return fields
        try:
            return cls._merge(fields)
        except (AttributeError, TypeError) as error:
            raise ValueError("Unexpected C-B0027-001 structure.") from error

    @staticmethod
    def _merge(value: dict[str, Any]) -> dict[str, Any]:
        months: dict[str, dict[str, object]] = {}
        years: tuple[object, object] = (None, None)
        statistics: dict[str, Any] = value.get("stationObsStatistics") or {}
        for element, data in statistics.items():
            if element == "AirTemperature" or years == (None, None):
                years = (data.get("StationStartYear"), data.get("StationEndYear"))
            monthly: list[dict[str, Any]] = data.get("monthly") or []
            for item in monthly:
                month = months.setdefault(
                    str(item.get("Month")), {"month": item.get("Month")}
                )
                for statistic, number in item.items():
                    field = _NORMALS.get((element, statistic))
                    if field is not None:
                        month[field] = number
        return {
            "station": value.get(_STATION),
            "first_year": years[0],
            "last_year": years[1],
            "months": sorted(months.values(), key=lambda item: int(str(item["month"]))),
        }


class _NormalRecords(Record):
    locations: tuple[ClimateNormals, ...] = Field(
        validation_alias=AliasPath("data", "surfaceObs", "location")
    )


class NormalsDataset(Record):
    """Decoded C-B0027-001 response."""

    records: _NormalRecords


# --- C-B0074-001 and C-B0074-002: station history.


class StationHistory(Record):
    """A current or past station. status is 現存測站 or 已撤銷."""

    id: str = Field(validation_alias="StationID")
    name: str = Field(validation_alias="StationName")
    name_en: Text = Field(None, validation_alias="StationNameEN")
    status: Text = Field(None, validation_alias="status")
    altitude: Number = Field(None, validation_alias="StationAltitude")
    latitude: Number = Field(None, validation_alias="StationLatitude")
    longitude: Number = Field(None, validation_alias="StationLongitude")
    county: CountyName = Field(None, validation_alias="CountyName")
    address: Text = Field(None, validation_alias="Location")
    started: OptionalDay = Field(None, validation_alias="StationStartDate")
    ended: OptionalDay = Field(None, validation_alias="StationEndDate")
    notes: Text = Field(None, validation_alias="Notes")
    original_id: Text = Field(None, validation_alias="OriginalStationID")
    new_id: Text = Field(None, validation_alias="NewStationID")


class _HistoryRecords(Record):
    stations: tuple[StationHistory, ...] = Field(
        validation_alias=AliasPath("data", "stationStatus", "station")
    )


class StationHistoryDataset(Record):
    """Decoded C-B0074-001 or C-B0074-002 response."""

    records: _HistoryRecords


# --- O-A0006-002: total ozone at Taipei.


class OzoneValue(Record):
    """Total ozone in Dobson units. period is a year, "YYYY-MM" or a month "MM"."""

    period: str = Field(validation_alias="Date")
    value: Number = Field(None, validation_alias="Ozone")


class OzoneSeries(Record):
    """A named ozone series, such as 累年臭氧全量月平均值."""

    name: str = Field(validation_alias="elementName")
    values: tuple[OzoneValue, ...] = Field(validation_alias="time")


class _OzoneRecords(Record):
    station: Text = Field(None, validation_alias=AliasPath("location", "StationName"))
    series: tuple[OzoneSeries, ...] = Field(
        validation_alias=AliasPath("location", "weatherElement")
    )


class OzoneDataset(Record):
    """Decoded O-A0006-002 response."""

    records: _OzoneRecords


DAILY_CLIMATE = Dataset("C-B0024-001", DailyClimateDataset.model_validate)
RAINFALL_RECORDS = Dataset("C-B0025-001", RainfallDataset.model_validate)
CLIMATE_NORMALS = Dataset("C-B0027-001", NormalsDataset.model_validate)
STAFFED_STATION_HISTORY = Dataset("C-B0074-001", StationHistoryDataset.model_validate)
AUTOMATIC_STATION_HISTORY = Dataset("C-B0074-002", StationHistoryDataset.model_validate)
OZONE = Dataset("O-A0006-002", OzoneDataset.model_validate)
