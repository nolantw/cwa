"""Direct access to CWA datastore datasets.

Each descriptor pairs a dataset ID with a typed decoder. Pass one to get()
for a validated model, or pass the ID as a string for plain JSON.
"""

from ._alert_data import EVENTS, HAZARD_PRODUCTS, REGIONAL, TYPHOON_CAP
from ._astronomy_data import MOON, SUN, MoonDataset, SunDataset
from ._climate_data import (
    AUTOMATIC_STATION_HISTORY,
    CLIMATE_NORMALS,
    DAILY_CLIMATE,
    OZONE,
    RAINFALL_RECORDS,
    STAFFED_STATION_HISTORY,
    DailyClimateDataset,
    NormalsDataset,
    OzoneDataset,
    RainfallDataset,
    StationHistoryDataset,
)
from ._county_forecast import COUNTY_36_HOURS, CountyForecastDataset
from ._cyclone_data import CYCLONE_DATASET
from ._datasets import Dataset, JsonValue, QueryParams, QueryValue, get, raw
from ._domain_select import STAFFED as STAFFED_OBSERVATIONS
from ._earthquake_data import ENGLISH_REPORTS, REPORTS, EarthquakeDataset
from ._forecast_dataset import (
    COUNTY_FORECASTS,
    NATIONWIDE_TOWNSHIP_3_DAY,
    NATIONWIDE_TOWNSHIP_7_DAY,
    TOWNSHIP_FORECAST_QUERY,
    ForecastElementRecord,
    ForecastLocationGroup,
    ForecastLocationRecord,
    ForecastRecords,
    ForecastRecordTime,
    ForecastValues,
    TownshipForecastDataset,
)
from ._health_data import (
    COLD_INJURY_3_HOURLY,
    COLD_INJURY_DAILY,
    HEAT_INJURY,
    TEMPERATURE_DIFFERENCE_3_HOURLY,
    TEMPERATURE_DIFFERENCE_DAILY,
    HealthDataset,
)
from ._marine_data import SEA_30_DAYS, SEA_48_HOURS, TIDES, SeaDataset, TideDataset
from ._observation_data import HOURLY_OBSERVATIONS, ObservationDataset
from ._rainfall_data import DAILY_UV, RAIN_GAUGES, RainGaugeDataset, UVDataset
from ._tsunami_data import TSUNAMIS, TsunamiDataset

# Warning and typhoon products are read as XML: IDs without a JSON decoder.
WARNING_IDS = (REGIONAL, EVENTS, TYPHOON_CAP, *HAZARD_PRODUCTS, CYCLONE_DATASET)

__all__ = [
    "AUTOMATIC_STATION_HISTORY",
    "CLIMATE_NORMALS",
    "COLD_INJURY_3_HOURLY",
    "COLD_INJURY_DAILY",
    "COUNTY_36_HOURS",
    "COUNTY_FORECASTS",
    "DAILY_CLIMATE",
    "DAILY_UV",
    "ENGLISH_REPORTS",
    "HEAT_INJURY",
    "HOURLY_OBSERVATIONS",
    "MOON",
    "NATIONWIDE_TOWNSHIP_3_DAY",
    "NATIONWIDE_TOWNSHIP_7_DAY",
    "OZONE",
    "RAINFALL_RECORDS",
    "RAIN_GAUGES",
    "REPORTS",
    "SEA_30_DAYS",
    "SEA_48_HOURS",
    "STAFFED_OBSERVATIONS",
    "STAFFED_STATION_HISTORY",
    "SUN",
    "TEMPERATURE_DIFFERENCE_3_HOURLY",
    "TEMPERATURE_DIFFERENCE_DAILY",
    "TIDES",
    "TOWNSHIP_FORECAST_QUERY",
    "TSUNAMIS",
    "WARNING_IDS",
    "CountyForecastDataset",
    "DailyClimateDataset",
    "Dataset",
    "EarthquakeDataset",
    "ForecastElementRecord",
    "ForecastLocationGroup",
    "ForecastLocationRecord",
    "ForecastRecordTime",
    "ForecastRecords",
    "ForecastValues",
    "HealthDataset",
    "JsonValue",
    "MoonDataset",
    "NormalsDataset",
    "ObservationDataset",
    "OzoneDataset",
    "QueryParams",
    "QueryValue",
    "RainGaugeDataset",
    "RainfallDataset",
    "SeaDataset",
    "StationHistoryDataset",
    "SunDataset",
    "TideDataset",
    "TownshipForecastDataset",
    "TsunamiDataset",
    "UVDataset",
    "get",
    "raw",
]
