import os
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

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
        pytest.fail("Set CWA_API_KEY to run live tests.")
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
