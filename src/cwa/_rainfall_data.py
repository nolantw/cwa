"""Rain gauge observations (O-A0002-001) and daily maximum UV (O-A0005-001)."""

from collections.abc import Sequence
from typing import Any, cast

from pydantic import AliasPath, Field, field_validator

from ._datasets import Dataset
from ._records import Day, Number, OptionalDay, OptionalTime, Record, Text, TownshipCode
from .locations import Coordinates


def _rain(name: str) -> AliasPath:
    return AliasPath("RainfallElement", name, "Precipitation")


class RainfallObservation(Record):
    """Accumulated rainfall in mm over the periods ending at observed_at.

    today is the accumulation since Taiwan midnight. coordinates are WGS84.
    """

    id: str = Field(validation_alias="StationId")
    name: str = Field(validation_alias="StationName")
    maintainer: Text = Field(None, validation_alias="Maintainer")
    observed_at: OptionalTime = Field(
        None, validation_alias=AliasPath("ObsTime", "DateTime")
    )
    coordinates: Coordinates | None = Field(
        None, validation_alias=AliasPath("GeoInfo", "Coordinates")
    )
    elevation_m: Number = Field(
        None, validation_alias=AliasPath("GeoInfo", "StationAltitude")
    )
    township: TownshipCode = Field(
        None, validation_alias=AliasPath("GeoInfo", "TownCode")
    )
    today: Number = Field(None, validation_alias=_rain("Now"))
    past_10_minutes: Number = Field(None, validation_alias=_rain("Past10Min"))
    past_hour: Number = Field(None, validation_alias=_rain("Past1hr"))
    past_3_hours: Number = Field(None, validation_alias=_rain("Past3hr"))
    past_6_hours: Number = Field(None, validation_alias=_rain("Past6Hr"))
    past_12_hours: Number = Field(None, validation_alias=_rain("Past12hr"))
    past_24_hours: Number = Field(None, validation_alias=_rain("Past24hr"))
    past_2_days: Number = Field(None, validation_alias=_rain("Past2days"))
    past_3_days: Number = Field(None, validation_alias=_rain("Past3days"))

    @field_validator("coordinates", mode="before")
    @classmethod
    def _wgs84(cls, value: Any) -> Any:
        if not isinstance(value, (list, tuple)):
            return value
        for entry in cast(Sequence[Any], value):
            item = cast(dict[str, Any], entry) if isinstance(entry, dict) else {}
            if item.get("CoordinateName") == "WGS84":
                try:
                    return Coordinates(
                        latitude=float(item["StationLatitude"]),
                        longitude=float(item["StationLongitude"]),
                    )
                except (KeyError, TypeError) as error:
                    raise ValueError("Invalid station coordinates.") from error
        return None


class _RainfallRecords(Record):
    stations: tuple[RainfallObservation, ...] = Field(validation_alias="Station")


class RainGaugeDataset(Record):
    """Decoded O-A0002-001 response."""

    records: _RainfallRecords


class DailyUV(Record):
    """A station's maximum UV index for the day."""

    station_id: str = Field(validation_alias="StationID")
    uv_index: Number = Field(None, validation_alias="UVIndex")
    date: OptionalDay = None


class _UVRecords(Record):
    date: Day = Field(validation_alias=AliasPath("weatherElement", "Date"))
    stations: tuple[DailyUV, ...] = Field(
        validation_alias=AliasPath("weatherElement", "location")
    )


class UVDataset(Record):
    """Decoded O-A0005-001 response."""

    records: _UVRecords


RAIN_GAUGES = Dataset("O-A0002-001", RainGaugeDataset.model_validate)
DAILY_UV = Dataset("O-A0005-001", UVDataset.model_validate)
