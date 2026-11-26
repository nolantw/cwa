from dataclasses import dataclass
from datetime import datetime

from ._alert_data import AlertSet
from ._batch import ResultMapping
from ._forecast_models import DayForecast, Forecast
from ._observation_data import LocatedObservation
from .locations import Township


@dataclass(frozen=True, slots=True)
class Weather:
    """Forecast, nearest eligible station observation, and active warnings."""

    location: Township
    as_of: datetime
    current: LocatedObservation | None
    forecast: Forecast
    alerts: AlertSet

    @property
    def today(self) -> DayForecast | None:
        """Forecast for the current Taiwan calendar date, if available."""
        return self.forecast.today

    @property
    def tomorrow(self) -> DayForecast | None:
        """Forecast for the next Taiwan calendar date, if available."""
        return self.forecast.tomorrow


@dataclass(frozen=True, slots=True, eq=False)
class WeatherCollection(ResultMapping[Township, Weather]):
    """Weather snapshots indexed by township."""
