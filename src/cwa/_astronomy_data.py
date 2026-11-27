"""Sun (A-B0062-001) and moon (A-B0063-001) rise, transit and set times."""

import re
from datetime import date, datetime, time
from typing import Annotated, Any, cast

from pydantic import AliasPath, BeforeValidator, Field, model_validator

from ._datasets import Dataset
from ._records import CountyName, Day, Number, Record, ordered
from ._time import TAIPEI

_ALTITUDE = re.compile(r"([0-9]+(?:\.[0-9]+)?)([NS])")


def _clock(value: object) -> time | None:
    if value in (None, ""):
        return None
    if not isinstance(value, str):
        raise ValueError("Expected an HH:MM time.")
    return time.fromisoformat(value.strip())


def _altitude(value: object) -> tuple[float, str] | None:
    if value in (None, ""):
        return None
    match = _ALTITUDE.fullmatch(str(value).strip())
    if match is None:
        raise ValueError("Expected an altitude such as 44S.")
    return float(match.group(1)), match.group(2)


type _Clock = Annotated[time | None, BeforeValidator(_clock)]
type _Altitude = Annotated[tuple[float, str] | None, BeforeValidator(_altitude)]


def _at(day: date, clock: time | None) -> datetime | None:
    return None if clock is None else datetime.combine(day, clock, TAIPEI)


class _Day(Record):
    date: Day = Field(validation_alias="Date")

    @model_validator(mode="before")
    @classmethod
    def _rename(cls, value: Any) -> Any:
        # Sun and moon fields differ only by their prefix.
        if not isinstance(value, dict):
            return value
        fields = cast(dict[str, Any], value)
        return {
            key.removeprefix("Sun").removeprefix("Moon"): item
            for key, item in fields.items()
        }


class SunDay(_Day):
    """Sun times in Taiwan time. Azimuths and altitudes are in degrees.

    transit_altitude is the altitude at transit and the side of the zenith,
    "N" or "S", where the sun passes.
    """

    civil_dawn_clock: _Clock = Field(None, validation_alias="BeginCivilTwilightTime")
    rise_clock: _Clock = Field(None, validation_alias="RiseTime")
    rise_azimuth: Number = Field(None, validation_alias="RiseAZ")
    transit_clock: _Clock = Field(None, validation_alias="TransitTime")
    transit_altitude: _Altitude = Field(None, validation_alias="TransitAlt")
    set_clock: _Clock = Field(None, validation_alias="SetTime")
    set_azimuth: Number = Field(None, validation_alias="SetAZ")
    civil_dusk_clock: _Clock = Field(None, validation_alias="EndCivilTwilightTime")

    @property
    def civil_dawn(self) -> datetime | None:
        """Start of civil twilight."""
        return _at(self.date, self.civil_dawn_clock)

    @property
    def rise(self) -> datetime | None:
        """Sunrise."""
        return _at(self.date, self.rise_clock)

    @property
    def transit(self) -> datetime | None:
        """Solar transit."""
        return _at(self.date, self.transit_clock)

    @property
    def set(self) -> datetime | None:
        """Sunset."""
        return _at(self.date, self.set_clock)

    @property
    def civil_dusk(self) -> datetime | None:
        """End of civil twilight."""
        return _at(self.date, self.civil_dusk_clock)


class MoonDay(_Day):
    """Moon times in Taiwan time. A time is None when the event does not occur."""

    rise_clock: _Clock = Field(None, validation_alias="RiseTime")
    rise_azimuth: Number = Field(None, validation_alias="RiseAZ")
    transit_clock: _Clock = Field(None, validation_alias="TransitTime")
    transit_altitude: _Altitude = Field(None, validation_alias="TransitAlt")
    set_clock: _Clock = Field(None, validation_alias="SetTime")
    set_azimuth: Number = Field(None, validation_alias="SetAZ")

    @property
    def rise(self) -> datetime | None:
        """Moonrise."""
        return _at(self.date, self.rise_clock)

    @property
    def transit(self) -> datetime | None:
        """Lunar transit."""
        return _at(self.date, self.transit_clock)

    @property
    def set(self) -> datetime | None:
        """Moonset."""
        return _at(self.date, self.set_clock)


class SunLocation(Record):
    """Sun times for one county."""

    county: CountyName = Field(validation_alias="CountyName")
    days: Annotated[tuple[SunDay, ...], ordered("date")] = Field(
        validation_alias="time"
    )


class MoonLocation(Record):
    """Moon times for one county."""

    county: CountyName = Field(validation_alias="CountyName")
    days: Annotated[tuple[MoonDay, ...], ordered("date")] = Field(
        validation_alias="time"
    )


class _SunRecords(Record):
    locations: tuple[SunLocation, ...] = Field(
        validation_alias=AliasPath("locations", "location")
    )


class _MoonRecords(Record):
    locations: tuple[MoonLocation, ...] = Field(
        validation_alias=AliasPath("locations", "location")
    )


class SunDataset(Record):
    """Decoded A-B0062-001 response."""

    records: _SunRecords


class MoonDataset(Record):
    """Decoded A-B0063-001 response."""

    records: _MoonRecords


SUN = Dataset("A-B0062-001", SunDataset.model_validate)
MOON = Dataset("A-B0063-001", MoonDataset.model_validate)
