"""Tsunami reports from E-A0014-001."""

from pydantic import AliasPath, Field

from ._datasets import Dataset
from ._records import Number, OptionalTime, Record, Text, Time


class TsunamiEarthquake(Record):
    """The earthquake that triggered the report."""

    occurred_at: Time = Field(validation_alias="OriginTime")
    source: Text = Field(None, validation_alias="Source")
    depth_km: Number = Field(None, validation_alias="FocalDepth")
    location: Text = Field(None, validation_alias=AliasPath("Epicenter", "Location"))
    latitude: Number = Field(
        None, validation_alias=AliasPath("Epicenter", "EpicenterLatitude")
    )
    longitude: Number = Field(
        None, validation_alias=AliasPath("Epicenter", "EpicenterLongitude")
    )
    magnitude: Number = Field(
        None, validation_alias=AliasPath("EarthquakeMagnitude", "MagnitudeValue")
    )


class TsunamiArea(Record):
    """A coastal area and its predicted or observed arrival."""

    name: str = Field(validation_alias="AreaName")
    description: Text = Field(None, validation_alias="AreaDesc")
    color: Text = Field(None, validation_alias="AreaColor")
    arrival_at: OptionalTime = Field(None, validation_alias="ArrivalTime")
    wave_height: Text = Field(None, validation_alias="WaveHeight")
    status: Text = Field(None, validation_alias="InfoStatus")


class TsunamiStation(Record):
    """A tide station and its predicted or observed tsunami wave."""

    id: str = Field(validation_alias="StationID")
    name: str = Field(validation_alias="StationName")
    latitude: Number = Field(None, validation_alias="StationLatitude")
    longitude: Number = Field(None, validation_alias="StationLongitude")
    arrival_at: OptionalTime = Field(None, validation_alias="ArrivalTime")
    wave_height: Text = Field(None, validation_alias="WaveHeight")
    status: Text = Field(None, validation_alias="InfoStatus")


class Tsunami(Record):
    """A CWA tsunami report, warning or cancellation.

    status is "observe" for measurements and "predict" for forecasts.
    wave_height keeps the published text, such as "小於0.3公尺" or "7公分".
    """

    number: int = Field(validation_alias="TsunamiNo")
    report: Text = Field(None, validation_alias="ReportNo")
    type: str = Field(validation_alias="ReportType")
    color: Text = Field(None, validation_alias="ReportColor")
    text: Text = Field(None, validation_alias="ReportContent")
    issued_at: Time = Field(validation_alias="IssueTime")
    expires_at: OptionalTime = Field(
        None, validation_alias=AliasPath("ValidTime", "EndTime")
    )
    web: Text = Field(None, validation_alias="Web")
    earthquake: TsunamiEarthquake = Field(validation_alias="EarthquakeInfo")
    areas: tuple[TsunamiArea, ...] = Field(
        (), validation_alias=AliasPath("TsunamiWave", "WarningArea")
    )
    stations: tuple[TsunamiStation, ...] = Field(
        (), validation_alias=AliasPath("TsunamiWave", "TsuStation")
    )


class TsunamiRecords(Record):
    tsunamis: tuple[Tsunami, ...] = Field(validation_alias="Tsunami")


class TsunamiDataset(Record):
    """Decoded E-A0014-001 response."""

    records: TsunamiRecords


TSUNAMIS = Dataset("E-A0014-001", TsunamiDataset.model_validate)
