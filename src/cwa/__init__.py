"""Python SDK for the Central Weather Administration Open Data API."""

from . import (
    datasets,
    forecast,
)
from ._batch import BatchResult, Failure
from ._client import CWA, AsyncCWA
from ._source import Source
from .exceptions import (
    AmbiguousLocationError,
    AuthenticationError,
    BatchError,
    ClientClosedError,
    ConfigurationError,
    CWAError,
    DataValidationError,
    MissingDependencyError,
    NotFoundError,
    RateLimitError,
    RequestTimeoutError,
    TransportError,
    UnknownLocationError,
    UpstreamError,
)
from .forecast import (
    DayForecast,
    Forecast,
    ForecastAtTime,
    ForecastCollection,
    ForecastPeriod,
    ForecastSample,
    LowerBound,
    NumericSeries,
    PrecipitationForecast,
    TemperatureRange,
    WeatherCondition,
    WindForecast,
)
from .locations import Coordinates, County, Township

__all__ = [
    "CWA",
    "AmbiguousLocationError",
    "AsyncCWA",
    "AuthenticationError",
    "BatchError",
    "BatchResult",
    "CWAError",
    "ClientClosedError",
    "ConfigurationError",
    "Coordinates",
    "County",
    "DataValidationError",
    "DayForecast",
    "Failure",
    "Forecast",
    "ForecastAtTime",
    "ForecastCollection",
    "ForecastPeriod",
    "ForecastSample",
    "LowerBound",
    "MissingDependencyError",
    "NotFoundError",
    "NumericSeries",
    "PrecipitationForecast",
    "RateLimitError",
    "RequestTimeoutError",
    "Source",
    "TemperatureRange",
    "Township",
    "TransportError",
    "UnknownLocationError",
    "UpstreamError",
    "WeatherCondition",
    "WindForecast",
    "datasets",
    "forecast",
]
