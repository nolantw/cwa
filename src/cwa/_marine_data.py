"""Tide forecasts (F-A0021-001) and sea observations (O-B0075-001, O-B0075-002)."""

from typing import Annotated

from pydantic import AliasPath, Field

from ._datasets import Dataset
from ._records import Day, Number, Record, Text, Time, TownshipCode, ordered


class Tide(Record):
    """A high or low tide. Heights are in centimetres."""

    time: Time = Field(validation_alias="DateTime")
    type: str = Field(validation_alias="Tide")
    height_twvd: Number = Field(
        None, validation_alias=AliasPath("TideHeights", "AboveTWVD")
    )
    height_local_msl: Number = Field(
        None, validation_alias=AliasPath("TideHeights", "AboveLocalMSL")
    )
    height_chart_datum: Number = Field(
        None, validation_alias=AliasPath("TideHeights", "AboveChartDatum")
    )


class TideDay(Record):
    """One day of tides. tide_range is 大, 中 or 小."""

    date: Day = Field(validation_alias="Date")
    lunar_date: Text = Field(None, validation_alias="LunarDate")
    tide_range: Text = Field(None, validation_alias="TideRange")
    tides: Annotated[tuple[Tide, ...], ordered("time")] = Field(
        (), validation_alias="Time"
    )


class TideForecast(Record):
    """The one-month tide forecast for a township or coastal point.

    township is set when location_id is a township code.
    """

    location_id: str = Field(validation_alias=AliasPath("Location", "LocationId"))
    name: str = Field(validation_alias=AliasPath("Location", "LocationName"))
    township: TownshipCode = Field(
        None, validation_alias=AliasPath("Location", "LocationId")
    )
    latitude: Number = Field(None, validation_alias=AliasPath("Location", "Latitude"))
    longitude: Number = Field(None, validation_alias=AliasPath("Location", "Longitude"))
    days: Annotated[tuple[TideDay, ...], ordered("date")] = Field(
        (), validation_alias=AliasPath("Location", "TimePeriods", "Daily")
    )


class TideRecords(Record):
    forecasts: tuple[TideForecast, ...] = Field(validation_alias="TideForecasts")


class TideDataset(Record):
    """Decoded F-A0021-001 response."""

    records: TideRecords


class SeaCurrent(Record):
    """Current at one depth layer. Speed is in m/s, direction in degrees."""

    layer: int = Field(validation_alias="LayerNumber")
    direction: Number = Field(None, validation_alias="CurrentDirection")
    direction_text: Text = Field(None, validation_alias="CurrentDirectionDescription")
    speed: Number = Field(None, validation_alias="CurrentSpeed")


class SeaObservation(Record):
    """Sea conditions at one time.

    Tide height is in metres, wave height in metres, wave period in seconds,
    temperatures in °C, pressure in hPa and wind speed in m/s.
    """

    time: Time = Field(validation_alias="DateTime")
    tide_height: Number = Field(
        None, validation_alias=AliasPath("WeatherElements", "TideHeight")
    )
    tide_level: Text = Field(
        None, validation_alias=AliasPath("WeatherElements", "TideLevel")
    )
    wave_height: Number = Field(
        None, validation_alias=AliasPath("WeatherElements", "WaveHeight")
    )
    wave_direction: Number = Field(
        None, validation_alias=AliasPath("WeatherElements", "WaveDirection")
    )
    wave_direction_text: Text = Field(
        None, validation_alias=AliasPath("WeatherElements", "WaveDirectionDescription")
    )
    wave_period: Number = Field(
        None, validation_alias=AliasPath("WeatherElements", "WavePeriod")
    )
    sea_temperature: Number = Field(
        None, validation_alias=AliasPath("WeatherElements", "SeaTemperature")
    )
    air_temperature: Number = Field(
        None, validation_alias=AliasPath("WeatherElements", "Temperature")
    )
    pressure: Number = Field(
        None, validation_alias=AliasPath("WeatherElements", "StationPressure")
    )
    wind_speed: Number = Field(
        None,
        validation_alias=AliasPath("WeatherElements", "PrimaryAnemometer", "WindSpeed"),
    )
    wind_scale: Number = Field(
        None,
        validation_alias=AliasPath("WeatherElements", "PrimaryAnemometer", "WindScale"),
    )
    wind_direction: Number = Field(
        None,
        validation_alias=AliasPath(
            "WeatherElements", "PrimaryAnemometer", "WindDirection"
        ),
    )
    gust_speed: Number = Field(
        None,
        validation_alias=AliasPath(
            "WeatherElements", "PrimaryAnemometer", "MaximumWindSpeed"
        ),
    )
    currents: tuple[SeaCurrent, ...] = Field(
        (), validation_alias=AliasPath("WeatherElements", "SeaCurrents", "Layer")
    )


class SeaStation(Record):
    """A buoy or tide station and its observations in time order."""

    id: str = Field(validation_alias=AliasPath("Station", "StationID"))
    observations: Annotated[tuple[SeaObservation, ...], ordered("time")] = Field(
        (), validation_alias=AliasPath("StationObsTimes", "StationObsTime")
    )


class SeaRecords(Record):
    stations: tuple[SeaStation, ...] = Field(
        validation_alias=AliasPath("SeaSurfaceObs", "Location")
    )


class SeaDataset(Record):
    """Decoded O-B0075-001 or O-B0075-002 response."""

    records: SeaRecords = Field(validation_alias="Records")


TIDES = Dataset("F-A0021-001", TideDataset.model_validate)
SEA_48_HOURS = Dataset("O-B0075-001", SeaDataset.model_validate)
SEA_30_DAYS = Dataset("O-B0075-002", SeaDataset.model_validate)
