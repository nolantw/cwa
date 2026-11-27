"""Validated records from CWA's township forecast products."""

from datetime import datetime
from types import MappingProxyType
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictFloat,
    StrictInt,
    model_validator,
)

from ._datasets import Dataset
from ._time import source_time
from .locations import County


class _Record(BaseModel):
    model_config = ConfigDict(frozen=True, allow_inf_nan=False)


type _Number = str | StrictInt | StrictFloat | None
type _SourceTime = Annotated[datetime, BeforeValidator(source_time)]


class ForecastValues(_Record):
    """Published forecast values. Numeric strings retain their source spelling."""

    temperature: _Number = Field(None, alias="Temperature")
    minimum_temperature: _Number = Field(None, alias="MinTemperature")
    maximum_temperature: _Number = Field(None, alias="MaxTemperature")
    apparent_temperature: _Number = Field(None, alias="ApparentTemperature")
    minimum_apparent_temperature: _Number = Field(None, alias="MinApparentTemperature")
    maximum_apparent_temperature: _Number = Field(None, alias="MaxApparentTemperature")
    dew_point: _Number = Field(None, alias="DewPoint")
    humidity: _Number = Field(None, alias="RelativeHumidity")
    wind_speed: _Number = Field(None, alias="WindSpeed")
    wind_direction: str | None = Field(None, alias="WindDirection")
    beaufort_scale: _Number = Field(None, alias="BeaufortScale")
    probability: _Number = Field(None, alias="ProbabilityOfPrecipitation")
    weather: str | None = Field(None, alias="Weather")
    weather_code: _Number = Field(None, alias="WeatherCode")
    description: str | None = Field(None, alias="WeatherDescription")
    uv_index: _Number = Field(None, alias="UVIndex")
    uv_exposure: str | None = Field(None, alias="UVExposureLevel")
    comfort_index: _Number = Field(None, alias="ComfortIndex")
    comfort_description: str | None = Field(None, alias="ComfortIndexDescription")
    minimum_comfort_index: _Number = Field(None, alias="MinComfortIndex")
    minimum_comfort_description: str | None = Field(
        None, alias="MinComfortIndexDescription"
    )
    maximum_comfort_index: _Number = Field(None, alias="MaxComfortIndex")
    maximum_comfort_description: str | None = Field(
        None, alias="MaxComfortIndexDescription"
    )


class ForecastRecordTime(_Record):
    """A source instant or an ordered half-open validity interval."""

    instant: _SourceTime | None = Field(None, alias="DataTime")
    start: _SourceTime | None = Field(None, alias="StartTime")
    end: _SourceTime | None = Field(None, alias="EndTime")
    values: tuple[ForecastValues, ...] = Field(alias="ElementValue", min_length=1)

    @model_validator(mode="after")
    def _check_time(self) -> Self:
        if self.instant is not None:
            if self.start is not None or self.end is not None:
                raise ValueError("An instant cannot also specify an interval.")
        elif self.start is None or self.end is None:
            raise ValueError("Expected an instant or both interval boundaries.")
        elif self.start >= self.end:
            raise ValueError("Expected the interval start to precede its end.")
        return self


class ForecastElementRecord(_Record):
    """A named CWA forecast element and its original samples."""

    name: str = Field(alias="ElementName")
    times: tuple[ForecastRecordTime, ...] = Field(alias="Time")


class ForecastLocationRecord(_Record):
    """A forecast point identified by its published geographic code."""

    name: str = Field(alias="LocationName")
    geocode: str = Field(alias="Geocode", pattern=r"^[0-9]{5}(?:[0-9]{3})?$")
    latitude: float | None = Field(None, alias="Latitude", ge=-90, le=90)
    longitude: float | None = Field(None, alias="Longitude", ge=-180, le=180)
    elements: tuple[ForecastElementRecord, ...] = Field(alias="WeatherElement")


class ForecastLocationGroup(_Record):
    """Locations covered by one upstream forecast product."""

    name: str = Field(alias="LocationsName")
    data_id: str = Field(alias="Dataid")
    description: str | None = Field(None, alias="DatasetDescription")
    issued_at: _SourceTime | None = Field(None, alias="IssueTime")
    updated_at: _SourceTime | None = Field(None, alias="Update")
    locations: tuple[ForecastLocationRecord, ...] = Field(alias="Location")


class ForecastRecords(_Record):
    """Forecast records grouped by their upstream product."""

    locations: tuple[ForecastLocationGroup, ...] = Field(alias="Locations")


class TownshipForecastDataset(_Record):
    """Immutable decoded CWA forecast response."""

    records: ForecastRecords


def _descriptor(identifier: str) -> Dataset[TownshipForecastDataset]:
    return Dataset(identifier, TownshipForecastDataset.model_validate)


NATIONWIDE_TOWNSHIP_3_DAY = _descriptor("F-D0047-089")
"""Nationwide short-range forecast product."""
NATIONWIDE_TOWNSHIP_7_DAY = _descriptor("F-D0047-091")
"""Nationwide week-long forecast product."""

# Open Data API v1. County products carry township-level geocodes.
COUNTY_FORECASTS = MappingProxyType(
    {
        County.YILAN: (_descriptor("F-D0047-001"), _descriptor("F-D0047-003")),
        County.TAOYUAN: (_descriptor("F-D0047-005"), _descriptor("F-D0047-007")),
        County.HSINCHU_COUNTY: (_descriptor("F-D0047-009"), _descriptor("F-D0047-011")),
        County.MIAOLI: (_descriptor("F-D0047-013"), _descriptor("F-D0047-015")),
        County.CHANGHUA: (_descriptor("F-D0047-017"), _descriptor("F-D0047-019")),
        County.NANTOU: (_descriptor("F-D0047-021"), _descriptor("F-D0047-023")),
        County.YUNLIN: (_descriptor("F-D0047-025"), _descriptor("F-D0047-027")),
        County.CHIAYI_COUNTY: (_descriptor("F-D0047-029"), _descriptor("F-D0047-031")),
        County.PINGTUNG: (_descriptor("F-D0047-033"), _descriptor("F-D0047-035")),
        County.TAITUNG: (_descriptor("F-D0047-037"), _descriptor("F-D0047-039")),
        County.HUALIEN: (_descriptor("F-D0047-041"), _descriptor("F-D0047-043")),
        County.PENGHU: (_descriptor("F-D0047-045"), _descriptor("F-D0047-047")),
        County.KEELUNG: (_descriptor("F-D0047-049"), _descriptor("F-D0047-051")),
        County.HSINCHU_CITY: (_descriptor("F-D0047-053"), _descriptor("F-D0047-055")),
        County.CHIAYI_CITY: (_descriptor("F-D0047-057"), _descriptor("F-D0047-059")),
        County.TAIPEI: (_descriptor("F-D0047-061"), _descriptor("F-D0047-063")),
        County.KAOHSIUNG: (_descriptor("F-D0047-065"), _descriptor("F-D0047-067")),
        County.NEW_TAIPEI: (_descriptor("F-D0047-069"), _descriptor("F-D0047-071")),
        County.TAICHUNG: (_descriptor("F-D0047-073"), _descriptor("F-D0047-075")),
        County.TAINAN: (_descriptor("F-D0047-077"), _descriptor("F-D0047-079")),
        County.LIENCHIANG: (_descriptor("F-D0047-081"), _descriptor("F-D0047-083")),
        County.KINMEN: (_descriptor("F-D0047-085"), _descriptor("F-D0047-087")),
    }
)
"""Short-range and week-long forecast products keyed by county."""

# F-D0047-093 merges up to five county products named by the locationId
# parameter, for example {"locationId": "F-D0047-061,F-D0047-063"}.
TOWNSHIP_FORECAST_QUERY = Dataset("F-D0047-093", TownshipForecastDataset.model_validate)
