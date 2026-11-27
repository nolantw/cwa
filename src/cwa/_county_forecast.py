"""County 36-hour forecasts from F-C0032-001."""

from typing import Annotated, Any, cast

from pydantic import Field, model_validator

from ._datasets import Dataset
from ._records import CountyName, Number, Record, Text, Time, ordered

# F-C0032-001 element names and the period fields they fill.
_ELEMENTS = {
    "Wx": ("condition", "condition_code"),
    "PoP": ("precipitation_probability", None),
    "MinT": ("min_temperature", None),
    "MaxT": ("max_temperature", None),
    "CI": ("comfort", None),
}


class CountyPeriod(Record):
    """One 12-hour period. Temperatures are in °C, probability in %."""

    start: Time
    end: Time
    condition: Text = None
    condition_code: Text = None
    precipitation_probability: Number = None
    min_temperature: Number = None
    max_temperature: Number = None
    comfort: Text = None


class CountyForecast(Record):
    """The 36-hour forecast for one county, in three 12-hour periods."""

    county: CountyName = Field(validation_alias="locationName")
    periods: Annotated[tuple[CountyPeriod, ...], ordered("start")]

    @model_validator(mode="before")
    @classmethod
    def _pivot(cls, value: Any) -> Any:
        # CWA lists each element separately; merge them by period.
        if not isinstance(value, dict):
            return value
        fields = cast(dict[str, Any], value)
        if "periods" in fields:
            return fields
        # Malformed nesting surfaces as a validation error, not a crash.
        try:
            return cls._merge(fields)
        except (AttributeError, TypeError) as error:
            raise ValueError("Unexpected F-C0032-001 structure.") from error

    @staticmethod
    def _merge(value: dict[str, Any]) -> dict[str, Any]:
        periods: dict[tuple[str, str], dict[str, object]] = {}
        for element in value.get("weatherElement") or ():
            fields = _ELEMENTS.get(element.get("elementName"), None)
            if fields is None:
                continue
            name, code = fields
            for item in element.get("time") or ():
                start, end = item.get("startTime"), item.get("endTime")
                period = periods.setdefault(
                    (str(start), str(end)), {"start": start, "end": end}
                )
                parameter: dict[str, Any] = item.get("parameter") or {}
                period[name] = parameter.get("parameterName")
                if code is not None:
                    period[code] = parameter.get("parameterValue")
        return {
            "locationName": value.get("locationName"),
            "periods": [periods[key] for key in sorted(periods)],
        }


class CountyForecastRecords(Record):
    description: Text = Field(None, validation_alias="datasetDescription")
    locations: tuple[CountyForecast, ...] = Field(validation_alias="location")


class CountyForecastDataset(Record):
    """Decoded F-C0032-001 response."""

    records: CountyForecastRecords


COUNTY_36_HOURS = Dataset("F-C0032-001", CountyForecastDataset.model_validate)
