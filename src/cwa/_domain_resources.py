"""Resources for tsunamis, tides, sea, sun and moon, health and climate data.

Each method fetches one dataset and selects from it; the selection code in
_domain_select is shared by the synchronous and asynchronous classes.
"""

from collections.abc import Mapping, Sequence
from datetime import date
from typing import cast, overload

from . import _domain_select as select
from ._astronomy_data import MOON, SUN, MoonDay, SunDay
from ._climate_data import (
    CLIMATE_NORMALS,
    DAILY_CLIMATE,
    OZONE,
    RAINFALL_RECORDS,
    ClimateNormals,
    DailyClimate,
    OzoneSeries,
    RainfallRecord,
    StationHistory,
)
from ._county_forecast import COUNTY_36_HOURS, CountyForecast
from ._datasets import AsyncDatasetResource, DatasetResource
from ._domain_select import CountyInput, SeaPeriod, StationKind
from ._health_data import HEAT_INJURY, HealthForecast
from ._marine_data import TIDES, SeaStation, TideForecast
from ._observation_data import Observation
from ._rainfall_data import DAILY_UV, RAIN_GAUGES, DailyUV, RainfallObservation
from ._tsunami_data import TSUNAMIS, Tsunami
from .locations import County, Township, TownshipInput


class TsunamisResource:
    def __init__(self, datasets: DatasetResource) -> None:
        self._datasets = datasets

    def recent(self, *, limit: int = 20) -> tuple[Tsunami, ...]:
        """Return tsunami reports, newest first."""
        select.check_limit(limit)
        return select.recent_tsunamis(self._datasets.get(TSUNAMIS), limit)

    def latest(self) -> Tsunami | None:
        """Return the newest tsunami report."""
        result = self.recent(limit=1)
        return result[0] if result else None


class AsyncTsunamisResource:
    def __init__(self, datasets: AsyncDatasetResource) -> None:
        self._datasets = datasets

    async def recent(self, *, limit: int = 20) -> tuple[Tsunami, ...]:
        """Return tsunami reports, newest first."""
        select.check_limit(limit)
        return select.recent_tsunamis(await self._datasets.get(TSUNAMIS), limit)

    async def latest(self) -> Tsunami | None:
        """Return the newest tsunami report."""
        result = await self.recent(limit=1)
        return result[0] if result else None


class MarineResource:
    def __init__(self, datasets: DatasetResource) -> None:
        self._datasets = datasets

    @overload
    def tides(self, location: None = None) -> tuple[TideForecast, ...]: ...
    @overload
    def tides(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, location: TownshipInput
    ) -> TideForecast: ...
    @overload
    def tides(
        self, location: Sequence[TownshipInput]
    ) -> Mapping[str | Township, TideForecast]: ...
    def tides(
        self, location: TownshipInput | Sequence[TownshipInput] | None = None
    ) -> (
        TideForecast | Mapping[str | Township, TideForecast] | tuple[TideForecast, ...]
    ):
        """Return one-month tide forecasts for townships or coastal points."""
        wanted: object = location
        data = self._datasets.get(TIDES)
        return cast(
            TideForecast
            | Mapping[str | Township, TideForecast]
            | tuple[TideForecast, ...],
            select.by_tide_location(data.records.forecasts, wanted),
        )

    @overload
    def sea(
        self, station: None = None, *, days: SeaPeriod = 2
    ) -> tuple[SeaStation, ...]: ...
    @overload
    def sea(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str, *, days: SeaPeriod = 2
    ) -> SeaStation: ...
    @overload
    def sea(
        self, station: Sequence[str], *, days: SeaPeriod = 2
    ) -> Mapping[str, SeaStation]: ...
    def sea(
        self, station: str | Sequence[str] | None = None, *, days: SeaPeriod = 2
    ) -> SeaStation | Mapping[str, SeaStation] | tuple[SeaStation, ...]:
        """Return buoy and tide station observations from the past days."""
        wanted: object = station
        data = self._datasets.get(select.sea_product(days))
        return cast(
            SeaStation | Mapping[str, SeaStation] | tuple[SeaStation, ...],
            select.by_station(data.records.stations, wanted),
        )


class AsyncMarineResource:
    def __init__(self, datasets: AsyncDatasetResource) -> None:
        self._datasets = datasets

    @overload
    async def tides(self, location: None = None) -> tuple[TideForecast, ...]: ...
    @overload
    async def tides(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, location: TownshipInput
    ) -> TideForecast: ...
    @overload
    async def tides(
        self, location: Sequence[TownshipInput]
    ) -> Mapping[str | Township, TideForecast]: ...
    async def tides(
        self, location: TownshipInput | Sequence[TownshipInput] | None = None
    ) -> (
        TideForecast | Mapping[str | Township, TideForecast] | tuple[TideForecast, ...]
    ):
        """Return one-month tide forecasts for townships or coastal points."""
        wanted: object = location
        data = await self._datasets.get(TIDES)
        return cast(
            TideForecast
            | Mapping[str | Township, TideForecast]
            | tuple[TideForecast, ...],
            select.by_tide_location(data.records.forecasts, wanted),
        )

    @overload
    async def sea(
        self, station: None = None, *, days: SeaPeriod = 2
    ) -> tuple[SeaStation, ...]: ...
    @overload
    async def sea(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str, *, days: SeaPeriod = 2
    ) -> SeaStation: ...
    @overload
    async def sea(
        self, station: Sequence[str], *, days: SeaPeriod = 2
    ) -> Mapping[str, SeaStation]: ...
    async def sea(
        self, station: str | Sequence[str] | None = None, *, days: SeaPeriod = 2
    ) -> SeaStation | Mapping[str, SeaStation] | tuple[SeaStation, ...]:
        """Return buoy and tide station observations from the past days."""
        wanted: object = station
        data = await self._datasets.get(select.sea_product(days))
        return cast(
            SeaStation | Mapping[str, SeaStation] | tuple[SeaStation, ...],
            select.by_station(data.records.stations, wanted),
        )


class AstronomyResource:
    def __init__(self, datasets: DatasetResource) -> None:
        self._datasets = datasets

    @overload
    def sun(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, county: CountyInput, *, date: date | None = None
    ) -> SunDay: ...
    @overload
    def sun(
        self, county: Sequence[CountyInput], *, date: date | None = None
    ) -> Mapping[County, SunDay]: ...
    def sun(
        self, county: CountyInput | Sequence[CountyInput], *, date: date | None = None
    ) -> SunDay | Mapping[County, SunDay]:
        """Return sunrise, transit and sunset for a county on a date."""
        wanted: object = county
        counties, day, query = select.sky_query(wanted, date)
        data = self._datasets.get(SUN, params=query)
        return cast(
            SunDay | Mapping[County, SunDay],
            select.sky_days(data.records.locations, counties, day),
        )

    @overload
    def moon(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, county: CountyInput, *, date: date | None = None
    ) -> MoonDay: ...
    @overload
    def moon(
        self, county: Sequence[CountyInput], *, date: date | None = None
    ) -> Mapping[County, MoonDay]: ...
    def moon(
        self, county: CountyInput | Sequence[CountyInput], *, date: date | None = None
    ) -> MoonDay | Mapping[County, MoonDay]:
        """Return moonrise, transit and moonset for a county on a date."""
        wanted: object = county
        counties, day, query = select.sky_query(wanted, date)
        data = self._datasets.get(MOON, params=query)
        return cast(
            MoonDay | Mapping[County, MoonDay],
            select.sky_days(data.records.locations, counties, day),
        )


class AsyncAstronomyResource:
    def __init__(self, datasets: AsyncDatasetResource) -> None:
        self._datasets = datasets

    @overload
    async def sun(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, county: CountyInput, *, date: date | None = None
    ) -> SunDay: ...
    @overload
    async def sun(
        self, county: Sequence[CountyInput], *, date: date | None = None
    ) -> Mapping[County, SunDay]: ...
    async def sun(
        self, county: CountyInput | Sequence[CountyInput], *, date: date | None = None
    ) -> SunDay | Mapping[County, SunDay]:
        """Return sunrise, transit and sunset for a county on a date."""
        wanted: object = county
        counties, day, query = select.sky_query(wanted, date)
        data = await self._datasets.get(SUN, params=query)
        return cast(
            SunDay | Mapping[County, SunDay],
            select.sky_days(data.records.locations, counties, day),
        )

    @overload
    async def moon(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, county: CountyInput, *, date: date | None = None
    ) -> MoonDay: ...
    @overload
    async def moon(
        self, county: Sequence[CountyInput], *, date: date | None = None
    ) -> Mapping[County, MoonDay]: ...
    async def moon(
        self, county: CountyInput | Sequence[CountyInput], *, date: date | None = None
    ) -> MoonDay | Mapping[County, MoonDay]:
        """Return moonrise, transit and moonset for a county on a date."""
        wanted: object = county
        counties, day, query = select.sky_query(wanted, date)
        data = await self._datasets.get(MOON, params=query)
        return cast(
            MoonDay | Mapping[County, MoonDay],
            select.sky_days(data.records.locations, counties, day),
        )


class HealthResource:
    def __init__(self, datasets: DatasetResource) -> None:
        self._datasets = datasets

    @overload
    def heat_injury(self, location: None = None) -> tuple[HealthForecast, ...]: ...
    @overload
    def heat_injury(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, location: TownshipInput
    ) -> HealthForecast: ...
    @overload
    def heat_injury(
        self, location: Sequence[TownshipInput]
    ) -> Mapping[Township, HealthForecast]: ...
    def heat_injury(
        self, location: TownshipInput | Sequence[TownshipInput] | None = None
    ) -> (
        HealthForecast | Mapping[Township, HealthForecast] | tuple[HealthForecast, ...]
    ):
        """Return five-day, three-hourly heat injury forecasts."""
        wanted: object = location
        data = self._datasets.get(HEAT_INJURY)
        return cast(
            HealthForecast
            | Mapping[Township, HealthForecast]
            | tuple[HealthForecast, ...],
            select.by_township(data, wanted),
        )

    @overload
    def cold_injury(
        self, location: None = None, *, hourly: bool = False
    ) -> tuple[HealthForecast, ...]: ...
    @overload
    def cold_injury(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, location: TownshipInput, *, hourly: bool = False
    ) -> HealthForecast: ...
    @overload
    def cold_injury(
        self, location: Sequence[TownshipInput], *, hourly: bool = False
    ) -> Mapping[Township, HealthForecast]: ...
    def cold_injury(
        self,
        location: TownshipInput | Sequence[TownshipInput] | None = None,
        *,
        hourly: bool = False,
    ) -> (
        HealthForecast | Mapping[Township, HealthForecast] | tuple[HealthForecast, ...]
    ):
        """Return cold injury forecasts, daily or three-hourly."""
        wanted: object = location
        data = self._datasets.get(select.health_product("cold", hourly))
        return cast(
            HealthForecast
            | Mapping[Township, HealthForecast]
            | tuple[HealthForecast, ...],
            select.by_township(data, wanted),
        )

    @overload
    def temperature_difference(
        self, location: None = None, *, hourly: bool = False
    ) -> tuple[HealthForecast, ...]: ...
    @overload
    def temperature_difference(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, location: TownshipInput, *, hourly: bool = False
    ) -> HealthForecast: ...
    @overload
    def temperature_difference(
        self, location: Sequence[TownshipInput], *, hourly: bool = False
    ) -> Mapping[Township, HealthForecast]: ...
    def temperature_difference(
        self,
        location: TownshipInput | Sequence[TownshipInput] | None = None,
        *,
        hourly: bool = False,
    ) -> (
        HealthForecast | Mapping[Township, HealthForecast] | tuple[HealthForecast, ...]
    ):
        """Return temperature difference forecasts, daily or three-hourly."""
        wanted: object = location
        data = self._datasets.get(select.health_product("difference", hourly))
        return cast(
            HealthForecast
            | Mapping[Township, HealthForecast]
            | tuple[HealthForecast, ...],
            select.by_township(data, wanted),
        )


class AsyncHealthResource:
    def __init__(self, datasets: AsyncDatasetResource) -> None:
        self._datasets = datasets

    @overload
    async def heat_injury(
        self, location: None = None
    ) -> tuple[HealthForecast, ...]: ...
    @overload
    async def heat_injury(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, location: TownshipInput
    ) -> HealthForecast: ...
    @overload
    async def heat_injury(
        self, location: Sequence[TownshipInput]
    ) -> Mapping[Township, HealthForecast]: ...
    async def heat_injury(
        self, location: TownshipInput | Sequence[TownshipInput] | None = None
    ) -> (
        HealthForecast | Mapping[Township, HealthForecast] | tuple[HealthForecast, ...]
    ):
        """Return five-day, three-hourly heat injury forecasts."""
        wanted: object = location
        data = await self._datasets.get(HEAT_INJURY)
        return cast(
            HealthForecast
            | Mapping[Township, HealthForecast]
            | tuple[HealthForecast, ...],
            select.by_township(data, wanted),
        )

    @overload
    async def cold_injury(
        self, location: None = None, *, hourly: bool = False
    ) -> tuple[HealthForecast, ...]: ...
    @overload
    async def cold_injury(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, location: TownshipInput, *, hourly: bool = False
    ) -> HealthForecast: ...
    @overload
    async def cold_injury(
        self, location: Sequence[TownshipInput], *, hourly: bool = False
    ) -> Mapping[Township, HealthForecast]: ...
    async def cold_injury(
        self,
        location: TownshipInput | Sequence[TownshipInput] | None = None,
        *,
        hourly: bool = False,
    ) -> (
        HealthForecast | Mapping[Township, HealthForecast] | tuple[HealthForecast, ...]
    ):
        """Return cold injury forecasts, daily or three-hourly."""
        wanted: object = location
        data = await self._datasets.get(select.health_product("cold", hourly))
        return cast(
            HealthForecast
            | Mapping[Township, HealthForecast]
            | tuple[HealthForecast, ...],
            select.by_township(data, wanted),
        )

    @overload
    async def temperature_difference(
        self, location: None = None, *, hourly: bool = False
    ) -> tuple[HealthForecast, ...]: ...
    @overload
    async def temperature_difference(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, location: TownshipInput, *, hourly: bool = False
    ) -> HealthForecast: ...
    @overload
    async def temperature_difference(
        self, location: Sequence[TownshipInput], *, hourly: bool = False
    ) -> Mapping[Township, HealthForecast]: ...
    async def temperature_difference(
        self,
        location: TownshipInput | Sequence[TownshipInput] | None = None,
        *,
        hourly: bool = False,
    ) -> (
        HealthForecast | Mapping[Township, HealthForecast] | tuple[HealthForecast, ...]
    ):
        """Return temperature difference forecasts, daily or three-hourly."""
        wanted: object = location
        data = await self._datasets.get(select.health_product("difference", hourly))
        return cast(
            HealthForecast
            | Mapping[Township, HealthForecast]
            | tuple[HealthForecast, ...],
            select.by_township(data, wanted),
        )


class ClimateResource:
    def __init__(self, datasets: DatasetResource) -> None:
        self._datasets = datasets

    @overload
    def daily(self, station: None = None) -> tuple[DailyClimate, ...]: ...
    @overload
    def daily(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> DailyClimate: ...
    @overload
    def daily(self, station: Sequence[str]) -> Mapping[str, DailyClimate]: ...
    def daily(
        self, station: str | Sequence[str] | None = None
    ) -> DailyClimate | Mapping[str, DailyClimate] | tuple[DailyClimate, ...]:
        """Return hourly records and daily temperatures from the past day."""
        wanted: object = station
        data = self._datasets.get(DAILY_CLIMATE)
        return cast(
            DailyClimate | Mapping[str, DailyClimate] | tuple[DailyClimate, ...],
            select.by_station(data.records.locations, wanted, "station.id"),
        )

    @overload
    def rainfall(self, station: None = None) -> tuple[RainfallRecord, ...]: ...
    @overload
    def rainfall(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> RainfallRecord: ...
    @overload
    def rainfall(self, station: Sequence[str]) -> Mapping[str, RainfallRecord]: ...
    def rainfall(
        self, station: str | Sequence[str] | None = None
    ) -> RainfallRecord | Mapping[str, RainfallRecord] | tuple[RainfallRecord, ...]:
        """Return this year's daily and monthly precipitation."""
        wanted: object = station
        data = self._datasets.get(RAINFALL_RECORDS)
        return cast(
            RainfallRecord | Mapping[str, RainfallRecord] | tuple[RainfallRecord, ...],
            select.by_station(data.records.locations, wanted, "station.id"),
        )

    @overload
    def normals(self, station: None = None) -> tuple[ClimateNormals, ...]: ...
    @overload
    def normals(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> ClimateNormals: ...
    @overload
    def normals(self, station: Sequence[str]) -> Mapping[str, ClimateNormals]: ...
    def normals(
        self, station: str | Sequence[str] | None = None
    ) -> ClimateNormals | Mapping[str, ClimateNormals] | tuple[ClimateNormals, ...]:
        """Return monthly climate normals."""
        wanted: object = station
        data = self._datasets.get(CLIMATE_NORMALS)
        return cast(
            ClimateNormals | Mapping[str, ClimateNormals] | tuple[ClimateNormals, ...],
            select.by_station(data.records.locations, wanted, "station.id"),
        )

    @overload
    def stations(
        self, station: None = None, *, kind: StationKind = "staffed"
    ) -> tuple[StationHistory, ...]: ...
    @overload
    def stations(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str, *, kind: StationKind = "staffed"
    ) -> StationHistory: ...
    @overload
    def stations(
        self, station: Sequence[str], *, kind: StationKind = "staffed"
    ) -> Mapping[str, StationHistory]: ...
    def stations(
        self,
        station: str | Sequence[str] | None = None,
        *,
        kind: StationKind = "staffed",
    ) -> StationHistory | Mapping[str, StationHistory] | tuple[StationHistory, ...]:
        """Return current and past stations with their history."""
        wanted: object = station
        data = self._datasets.get(select.history_product(kind))
        return cast(
            StationHistory | Mapping[str, StationHistory] | tuple[StationHistory, ...],
            select.by_station(data.records.stations, wanted),
        )

    def ozone(self) -> tuple[OzoneSeries, ...]:
        """Return total ozone series measured at Taipei, in Dobson units."""
        return (self._datasets.get(OZONE)).records.series


class AsyncClimateResource:
    def __init__(self, datasets: AsyncDatasetResource) -> None:
        self._datasets = datasets

    @overload
    async def daily(self, station: None = None) -> tuple[DailyClimate, ...]: ...
    @overload
    async def daily(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> DailyClimate: ...
    @overload
    async def daily(self, station: Sequence[str]) -> Mapping[str, DailyClimate]: ...
    async def daily(
        self, station: str | Sequence[str] | None = None
    ) -> DailyClimate | Mapping[str, DailyClimate] | tuple[DailyClimate, ...]:
        """Return hourly records and daily temperatures from the past day."""
        wanted: object = station
        data = await self._datasets.get(DAILY_CLIMATE)
        return cast(
            DailyClimate | Mapping[str, DailyClimate] | tuple[DailyClimate, ...],
            select.by_station(data.records.locations, wanted, "station.id"),
        )

    @overload
    async def rainfall(self, station: None = None) -> tuple[RainfallRecord, ...]: ...
    @overload
    async def rainfall(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> RainfallRecord: ...
    @overload
    async def rainfall(
        self, station: Sequence[str]
    ) -> Mapping[str, RainfallRecord]: ...
    async def rainfall(
        self, station: str | Sequence[str] | None = None
    ) -> RainfallRecord | Mapping[str, RainfallRecord] | tuple[RainfallRecord, ...]:
        """Return this year's daily and monthly precipitation."""
        wanted: object = station
        data = await self._datasets.get(RAINFALL_RECORDS)
        return cast(
            RainfallRecord | Mapping[str, RainfallRecord] | tuple[RainfallRecord, ...],
            select.by_station(data.records.locations, wanted, "station.id"),
        )

    @overload
    async def normals(self, station: None = None) -> tuple[ClimateNormals, ...]: ...
    @overload
    async def normals(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> ClimateNormals: ...
    @overload
    async def normals(self, station: Sequence[str]) -> Mapping[str, ClimateNormals]: ...
    async def normals(
        self, station: str | Sequence[str] | None = None
    ) -> ClimateNormals | Mapping[str, ClimateNormals] | tuple[ClimateNormals, ...]:
        """Return monthly climate normals."""
        wanted: object = station
        data = await self._datasets.get(CLIMATE_NORMALS)
        return cast(
            ClimateNormals | Mapping[str, ClimateNormals] | tuple[ClimateNormals, ...],
            select.by_station(data.records.locations, wanted, "station.id"),
        )

    @overload
    async def stations(
        self, station: None = None, *, kind: StationKind = "staffed"
    ) -> tuple[StationHistory, ...]: ...
    @overload
    async def stations(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str, *, kind: StationKind = "staffed"
    ) -> StationHistory: ...
    @overload
    async def stations(
        self, station: Sequence[str], *, kind: StationKind = "staffed"
    ) -> Mapping[str, StationHistory]: ...
    async def stations(
        self,
        station: str | Sequence[str] | None = None,
        *,
        kind: StationKind = "staffed",
    ) -> StationHistory | Mapping[str, StationHistory] | tuple[StationHistory, ...]:
        """Return current and past stations with their history."""
        wanted: object = station
        data = await self._datasets.get(select.history_product(kind))
        return cast(
            StationHistory | Mapping[str, StationHistory] | tuple[StationHistory, ...],
            select.by_station(data.records.stations, wanted),
        )

    async def ozone(self) -> tuple[OzoneSeries, ...]:
        """Return total ozone series measured at Taipei, in Dobson units."""
        return (await self._datasets.get(OZONE)).records.series


class ForecastExtras:
    _datasets: DatasetResource

    @overload
    def county(self, county: None = None) -> tuple[CountyForecast, ...]: ...
    @overload
    def county(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, county: CountyInput
    ) -> CountyForecast: ...
    @overload
    def county(
        self, county: Sequence[CountyInput]
    ) -> Mapping[County, CountyForecast]: ...
    def county(
        self, county: CountyInput | Sequence[CountyInput] | None = None
    ) -> CountyForecast | Mapping[County, CountyForecast] | tuple[CountyForecast, ...]:
        """Return the 36-hour county forecast in 12-hour periods."""
        wanted: object = county
        data = self._datasets.get(COUNTY_36_HOURS)
        return cast(
            CountyForecast
            | Mapping[County, CountyForecast]
            | tuple[CountyForecast, ...],
            select.by_county(data.records.locations, wanted),
        )


class AsyncForecastExtras:
    _datasets: AsyncDatasetResource

    @overload
    async def county(self, county: None = None) -> tuple[CountyForecast, ...]: ...
    @overload
    async def county(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, county: CountyInput
    ) -> CountyForecast: ...
    @overload
    async def county(
        self, county: Sequence[CountyInput]
    ) -> Mapping[County, CountyForecast]: ...
    async def county(
        self, county: CountyInput | Sequence[CountyInput] | None = None
    ) -> CountyForecast | Mapping[County, CountyForecast] | tuple[CountyForecast, ...]:
        """Return the 36-hour county forecast in 12-hour periods."""
        wanted: object = county
        data = await self._datasets.get(COUNTY_36_HOURS)
        return cast(
            CountyForecast
            | Mapping[County, CountyForecast]
            | tuple[CountyForecast, ...],
            select.by_county(data.records.locations, wanted),
        )


class ObservationExtras:
    _datasets: DatasetResource

    @overload
    def rainfall(self, station: None = None) -> tuple[RainfallObservation, ...]: ...
    @overload
    def rainfall(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> RainfallObservation: ...
    @overload
    def rainfall(self, station: Sequence[str]) -> Mapping[str, RainfallObservation]: ...
    def rainfall(
        self, station: str | Sequence[str] | None = None
    ) -> (
        RainfallObservation
        | Mapping[str, RainfallObservation]
        | tuple[RainfallObservation, ...]
    ):
        """Return the latest rain gauge accumulations."""
        wanted: object = station
        data = self._datasets.get(RAIN_GAUGES)
        return cast(
            RainfallObservation
            | Mapping[str, RainfallObservation]
            | tuple[RainfallObservation, ...],
            select.by_station(data.records.stations, wanted),
        )

    @overload
    def uv(self, station: None = None) -> tuple[DailyUV, ...]: ...
    @overload
    def uv(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> DailyUV: ...
    @overload
    def uv(self, station: Sequence[str]) -> Mapping[str, DailyUV]: ...
    def uv(
        self, station: str | Sequence[str] | None = None
    ) -> DailyUV | Mapping[str, DailyUV] | tuple[DailyUV, ...]:
        """Return today's maximum UV index at each station."""
        wanted: object = station
        data = self._datasets.get(DAILY_UV)
        return cast(
            DailyUV | Mapping[str, DailyUV] | tuple[DailyUV, ...],
            select.uv(data, wanted),
        )

    @overload
    def staffed(self, station: None = None) -> tuple[Observation, ...]: ...
    @overload
    def staffed(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> Observation: ...
    @overload
    def staffed(self, station: Sequence[str]) -> Mapping[str, Observation]: ...
    def staffed(
        self, station: str | Sequence[str] | None = None
    ) -> Observation | Mapping[str, Observation] | tuple[Observation, ...]:
        """Return the latest observations from staffed stations."""
        wanted: object = station
        retrieved = self._datasets.retrieve(select.STAFFED)
        data, retrieved_at = retrieved.value, retrieved.retrieved_at
        return cast(
            Observation | Mapping[str, Observation] | tuple[Observation, ...],
            select.staffed(data, retrieved_at, wanted),
        )


class AsyncObservationExtras:
    _datasets: AsyncDatasetResource

    @overload
    async def rainfall(
        self, station: None = None
    ) -> tuple[RainfallObservation, ...]: ...
    @overload
    async def rainfall(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> RainfallObservation: ...
    @overload
    async def rainfall(
        self, station: Sequence[str]
    ) -> Mapping[str, RainfallObservation]: ...
    async def rainfall(
        self, station: str | Sequence[str] | None = None
    ) -> (
        RainfallObservation
        | Mapping[str, RainfallObservation]
        | tuple[RainfallObservation, ...]
    ):
        """Return the latest rain gauge accumulations."""
        wanted: object = station
        data = await self._datasets.get(RAIN_GAUGES)
        return cast(
            RainfallObservation
            | Mapping[str, RainfallObservation]
            | tuple[RainfallObservation, ...],
            select.by_station(data.records.stations, wanted),
        )

    @overload
    async def uv(self, station: None = None) -> tuple[DailyUV, ...]: ...
    @overload
    async def uv(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> DailyUV: ...
    @overload
    async def uv(self, station: Sequence[str]) -> Mapping[str, DailyUV]: ...
    async def uv(
        self, station: str | Sequence[str] | None = None
    ) -> DailyUV | Mapping[str, DailyUV] | tuple[DailyUV, ...]:
        """Return today's maximum UV index at each station."""
        wanted: object = station
        data = await self._datasets.get(DAILY_UV)
        return cast(
            DailyUV | Mapping[str, DailyUV] | tuple[DailyUV, ...],
            select.uv(data, wanted),
        )

    @overload
    async def staffed(self, station: None = None) -> tuple[Observation, ...]: ...
    @overload
    async def staffed(  # type: ignore[overload-overlap]  # pyright: ignore[reportOverlappingOverload]
        self, station: str
    ) -> Observation: ...
    @overload
    async def staffed(self, station: Sequence[str]) -> Mapping[str, Observation]: ...
    async def staffed(
        self, station: str | Sequence[str] | None = None
    ) -> Observation | Mapping[str, Observation] | tuple[Observation, ...]:
        """Return the latest observations from staffed stations."""
        wanted: object = station
        retrieved = await self._datasets.retrieve(select.STAFFED)
        data, retrieved_at = retrieved.value, retrieved.retrieved_at
        return cast(
            Observation | Mapping[str, Observation] | tuple[Observation, ...],
            select.staffed(data, retrieved_at, wanted),
        )
