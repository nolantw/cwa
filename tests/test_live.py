import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from cwa import (
    CWA,
    Coordinates,
    County,
    Township,
    datasets,
)

pytestmark = pytest.mark.live

TAIPEI_101 = Coordinates(latitude=25.0340, longitude=121.5645)
HUALIEN_CITY = Township.parse("花蓮縣花蓮市")
TOWNSHIPS = (Township.TAIPEI.XINYI, Township.KAOHSIUNG.ZUOYING, HUALIEN_CITY)


@pytest.fixture(scope="module")
def client() -> Iterator[CWA]:
    key = os.environ.get("CWA_API_KEY", "").strip()
    if not key:
        pytest.skip("CWA_API_KEY is required for live tests.")
    with CWA(key, timeout=30, retries=1) as client:
        yield client


def test_forecast_dataset_formats(client: CWA) -> None:
    descriptor = datasets.NATIONWIDE_TOWNSHIP_3_DAY
    assert client.datasets.get(descriptor).records.locations
    raw = client.datasets.raw(descriptor.id, params={"format": "XML"})
    assert raw.lstrip(b"\xef\xbb\xbf \n\r\t").startswith(b"<")
    assert client.datasets.raw(descriptor.id).lstrip().startswith(b"{")


def test_township_forecasts(client: CWA) -> None:
    forecasts = client.forecast.get(list(TOWNSHIPS), days=7)
    assert tuple(forecasts) == TOWNSHIPS
    for township, forecast in forecasts.items():
        assert forecast.location is township
        assert 1 <= len(forecast) <= 7
        dates = [day.date for day in forecast]
        assert dates == sorted(set(dates))
        products = {
            product.id for product in datasets.COUNTY_FORECASTS[township.county]
        }
        assert {source.dataset_id for source in forecast.sources} <= products
    pl = pytest.importorskip("polars")
    frame = forecasts.to_polars()
    assert frame["township_code"].unique(maintain_order=True).to_list() == [
        township.code for township in TOWNSHIPS
    ]
    assert frame.schema["date"] == pl.Date()


def test_county_forecast_covers_every_township(client: CWA) -> None:
    forecasts = client.forecast.get(County.HUALIEN, days=1)
    assert tuple(forecasts) == County.HUALIEN.townships


def test_weather_snapshot(client: CWA) -> None:
    weather = client.weather.get(Township.TAIPEI.XINYI, days=3)
    assert weather.location is Township.TAIPEI.XINYI
    assert weather.as_of == weather.forecast.as_of == weather.alerts.as_of
    assert {source.dataset_id for source in weather.alerts.sources} == {
        "W-C0033-001",
        "W-C0033-002",
        "W-C0034-001",
    }
    if weather.current is not None:
        assert weather.current.distance_km <= 10
        assert weather.as_of - weather.current.observation.observed_at <= timedelta(
            hours=2
        )


def test_stations_and_observations_near_taipei_101(client: CWA) -> None:
    nearby = client.stations.nearest(TAIPEI_101, limit=3)
    assert len(nearby) == 3
    distances = [item.distance_km for item in nearby]
    assert distances == sorted(distances)
    station = client.stations.get(nearby[0].station.id)
    assert (station.id, station.name, station.coordinates) == (
        nearby[0].station.id,
        nearby[0].station.name,
        nearby[0].station.coordinates,
    )
    observation = client.observations.latest(station)
    if observation is not None:
        assert observation.station.id == station.id
    current = client.observations.nearest(TAIPEI_101)
    if current is not None:
        assert current.distance_km <= 10


def test_alerts_for_several_scopes(client: CWA) -> None:
    pytest.importorskip("shapely")
    alerts = client.alerts.active([*TOWNSHIPS, TAIPEI_101])
    assert tuple(alerts) == (*TOWNSHIPS, TAIPEI_101)
    for alert_set in alerts.values():
        for alert in alert_set:
            if alert.issued_at is not None:
                assert alert.issued_at <= alert_set.as_of


def test_felt_earthquakes(client: CWA) -> None:
    reports = client.earthquakes.recent()
    observed = [report.occurred_at for report in reports]
    assert observed == sorted(observed, reverse=True)
    assert len({report.report_url for report in reports}) == len(reports)
    numbered = [report.number for report in reports if report.number is not None]
    assert len(set(numbered)) == len(numbered)
    if reports:
        assert reports[0].distance_to(TAIPEI_101) >= 0


def test_cyclone_analysis(client: CWA) -> None:
    for cyclone in client.typhoons.active():
        if cyclone.analyzed_at is not None:
            assert datetime.now(UTC) - cyclone.analyzed_at <= timedelta(hours=12)
        forecast_times = [point.valid_at for point in cyclone.forecast_track]
        assert forecast_times == sorted(set(forecast_times))


def test_every_typed_dataset_decodes(client: CWA) -> None:
    descriptors: list[datasets.Dataset[Any]] = [
        datasets.COUNTY_36_HOURS,
        datasets.TIDES,
        datasets.SEA_48_HOURS,
        datasets.HEAT_INJURY,
        datasets.COLD_INJURY_DAILY,
        datasets.COLD_INJURY_3_HOURLY,
        datasets.TEMPERATURE_DIFFERENCE_DAILY,
        datasets.TEMPERATURE_DIFFERENCE_3_HOURLY,
        datasets.RAIN_GAUGES,
        datasets.STAFFED_OBSERVATIONS,
        datasets.DAILY_UV,
        datasets.OZONE,
        datasets.TSUNAMIS,
        *datasets.ENGLISH_REPORTS,
        datasets.DAILY_CLIMATE,
        datasets.RAINFALL_RECORDS,
        datasets.CLIMATE_NORMALS,
        datasets.STAFFED_STATION_HISTORY,
        datasets.AUTOMATIC_STATION_HISTORY,
        datasets.SUN,
        datasets.MOON,
    ]
    decoded = client.datasets.get(descriptors)
    assert list(decoded) == descriptors
    merged = client.datasets.get(
        datasets.TOWNSHIP_FORECAST_QUERY,
        params={"locationId": "F-D0047-061,F-D0047-063"},
    )
    assert len(merged.records.locations) == 2


def test_tides_sea_sky_and_health(client: CWA) -> None:
    tides = client.marine.tides("花蓮縣吉安鄉")
    assert tides.days and tides.days[0].tides
    assert client.marine.sea()
    sun = client.astronomy.sun([County.TAIPEI, County.KAOHSIUNG])
    assert all(day.rise is not None for day in sun.values())
    taipei_today = datetime.now(UTC).astimezone(ZoneInfo("Asia/Taipei")).date()
    assert client.astronomy.moon("臺北市").date == taipei_today
    heat = client.health.heat_injury(Township.TAIPEI.XINYI)
    assert heat.periods and heat.township is Township.TAIPEI.XINYI
    assert client.health.cold_injury(Township.TAIPEI.XINYI, hourly=True).periods
    assert client.health.temperature_difference(Township.TAIPEI.XINYI).periods


def test_climate_observations_and_reports(client: CWA) -> None:
    assert client.climate.daily("466920").temperatures
    assert client.climate.normals("466920").months
    assert client.climate.stations("466920").status
    assert client.climate.ozone()
    assert client.forecast.county(County.TAIPEI).periods
    assert client.observations.rainfall()
    assert client.observations.uv()
    assert client.observations.staffed("466920").station.id == "466920"
    assert client.alerts.hazards().complete
    assert client.tsunamis.recent(limit=1)
    english = client.earthquakes.recent(limit=3, language="en")
    assert all(report.source.dataset_id.endswith("-002") for report in english)
