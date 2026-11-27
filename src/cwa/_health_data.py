"""Health weather forecasts: F-A0085-002 to F-A0085-005 and M-A0085-001."""

from typing import Annotated

from pydantic import AliasChoices, AliasPath, Field

from ._datasets import Dataset
from ._records import (
    CountyName,
    Number,
    OptionalTime,
    Record,
    Text,
    TownshipCode,
    ordered,
)


def _element(*names: str) -> AliasChoices:
    return AliasChoices(*(AliasPath("WeatherElements", name) for name in names))


class HealthPeriod(Record):
    """One forecast period.

    Five-day products have start and end. Three-hourly products publish one
    time, stored as start, with end None. The index is None for the five-day
    temperature-difference product, which publishes only temperatures.
    """

    start: OptionalTime = Field(
        None, validation_alias=AliasChoices("StartTime", "IssueTime")
    )
    end: OptionalTime = Field(None, validation_alias="EndTime")
    index: Number = Field(
        None,
        validation_alias=_element(
            "HeatInjuryIndex", "ColdInjuryIndex", "TemperatureDifferenceIndex"
        ),
    )
    warning: Text = Field(
        None,
        validation_alias=_element(
            "HeatInjuryWarning", "ColdInjuryWarning", "TemperatureDifferenceWarning"
        ),
    )
    max_temperature: Number = Field(None, validation_alias=_element("MaxTemperature"))
    min_temperature: Number = Field(None, validation_alias=_element("MinTemperature"))


class HealthForecast(Record):
    """A township and its health weather periods in time order."""

    name: str = Field(validation_alias="TownName")
    township: TownshipCode = Field(None, validation_alias="Geocode")
    geocode: str = Field(validation_alias="Geocode")
    latitude: Number = Field(None, validation_alias="Latitude")
    longitude: Number = Field(None, validation_alias="Longitude")
    periods: Annotated[tuple[HealthPeriod, ...], ordered("start")] = Field(
        (), validation_alias="Time"
    )


class HealthCounty(Record):
    county: CountyName = Field(validation_alias="CountyName")
    locations: tuple[HealthForecast, ...] = Field(validation_alias="Location")


class HealthRecords(Record):
    counties: tuple[HealthCounty, ...] = Field(validation_alias="Locations")


class HealthDataset(Record):
    """Decoded health weather response."""

    records: HealthRecords

    @property
    def forecasts(self) -> tuple[HealthForecast, ...]:
        """All township forecasts."""
        return tuple(
            item for county in self.records.counties for item in county.locations
        )


def _descriptor(identifier: str) -> Dataset[HealthDataset]:
    return Dataset(identifier, HealthDataset.model_validate)


HEAT_INJURY = _descriptor("M-A0085-001")
COLD_INJURY_DAILY = _descriptor("F-A0085-002")
COLD_INJURY_3_HOURLY = _descriptor("F-A0085-003")
TEMPERATURE_DIFFERENCE_DAILY = _descriptor("F-A0085-004")
TEMPERATURE_DIFFERENCE_3_HOURLY = _descriptor("F-A0085-005")
