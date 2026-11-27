"""Offline tests for tsunami, marine, astronomy, health, climate and extra feeds.

Fixtures are trimmed copies of live CWA responses from 2026-11-27.
"""

import json
from collections import Counter
from collections.abc import Callable, Generator
from contextlib import contextmanager
from datetime import date, datetime, time
from pathlib import Path
from typing import cast
from zoneinfo import ZoneInfo

import anyio
import httpx2
import pytest

from cwa import (
    CWA,
    AlertType,
    AsyncCWA,
    BatchError,
    County,
    DataValidationError,
    Match,
    NotFoundError,
    Township,
    UnknownLocationError,
    datasets,
)
from tests.test_validation import call

FIXTURES = Path(__file__).parent / "fixtures" / "datasets"
NOW = datetime(2026, 11, 27, 20, tzinfo=ZoneInfo("Asia/Taipei"))
DAXI = Township.parse("桃園市大溪區")

type Handler = Callable[[httpx2.Request], httpx2.Response]


def _fixture(identifier: str, xml: bool) -> httpx2.Response:
    path = FIXTURES / f"{identifier}.{'xml' if xml else 'json'}"
    if not path.exists():
        return httpx2.Response(404)
    return httpx2.Response(200, content=path.read_bytes())


def respond(request: httpx2.Request) -> httpx2.Response:
    identifier = request.url.path.rsplit("/", 1)[1]
    return _fixture(identifier, request.url.params.get("format") == "XML")


@contextmanager
def client(handler: Handler = respond) -> Generator[CWA]:
    with (
        httpx2.Client(transport=httpx2.MockTransport(handler)) as http,
        CWA("key", http_client=http) as cwa,
    ):
        yield cwa


@pytest.fixture(autouse=True)
def _now(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: NOW)


def test_tsunamis_are_newest_first() -> None:
    with client() as cwa:
        reports = cwa.tsunamis.recent()
        latest = cwa.tsunamis.latest()
        with pytest.raises(ValueError, match="positive"):
            cwa.tsunamis.recent(limit=0)
    assert latest == reports[0]
    assert reports[0].issued_at > reports[1].issued_at
    warning = next(item for item in reports if item.areas)
    assert warning.earthquake.magnitude is not None
    assert warning.areas[0].arrival_at is not None
    assert warning.expires_at is not None
    measured = next(item for item in reports if item.stations)
    assert measured.stations[0].wave_height
    assert measured.stations[0].status == "observe"


def test_tides_match_townships_ids_and_names() -> None:
    with client() as cwa:
        everything = cwa.marine.tides()
        town = cwa.marine.tides("花蓮縣吉安鄉")
        by_code = cwa.marine.tides(["10015050", town.township or ""])
        with pytest.raises(NotFoundError, match="Tide location"):
            cwa.marine.tides("臺北市信義區")
        coast = cwa.marine.tides("N00900")
        with pytest.raises(UnknownLocationError):
            cwa.marine.tides("Z99999")
    assert coast.township is None and coast.name
    assert town in everything
    assert town.township == Township.parse("花蓮縣吉安鄉")
    assert list(by_code.values()) == [town, town]
    tide = town.days[0].tides[0]
    assert tide.type in ("滿潮", "乾潮")
    assert isinstance(tide.height_local_msl, float)


def test_sea_observations_and_period_choice() -> None:
    with client() as cwa:
        stations = cwa.marine.sea()
        one = cwa.marine.sea(stations[0].id)
        with pytest.raises(ValueError, match="2 or 30"):
            call(cwa.marine.sea, days=7)
    sample = one.observations[0]
    assert sample.air_temperature is None  # published as the text "None"
    assert sample.tide_level == "退潮"
    current = next(
        obs for station in stations for obs in station.observations if obs.currents
    )
    assert current.currents[0].speed is not None


def test_sun_and_moon_for_counties() -> None:
    day = date(2025, 1, 1)
    with client() as cwa:
        sun = cwa.astronomy.sun("嘉義縣", date=day)
        moon = cwa.astronomy.moon([County.CHIAYI_COUNTY], date=day)
        with pytest.raises(NotFoundError, match="2025-01-03"):
            cwa.astronomy.sun("嘉義縣", date=date(2025, 1, 3))
        with pytest.raises(TypeError, match=r"datetime\.date"):
            call(cwa.astronomy.sun, "嘉義縣", date="2025-01-01")
    taipei = ZoneInfo("Asia/Taipei")
    assert sun.rise == datetime(2025, 1, 1, 6, 41, tzinfo=taipei)
    assert sun.civil_dawn is not None and sun.civil_dusk is not None
    assert sun.transit is not None and sun.set is not None
    assert sun.transit_altitude == (44.0, "S")
    assert moon[County.CHIAYI_COUNTY].rise_clock == time(7, 51)
    assert moon[County.CHIAYI_COUNTY].set is not None
    assert moon[County.CHIAYI_COUNTY].transit is not None


def test_sky_query_names_counties_and_date() -> None:
    seen: list[httpx2.QueryParams] = []

    def record(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.url.params)
        return respond(request)

    with client(record) as cwa, pytest.raises(NotFoundError):
        cwa.astronomy.moon(["臺北市", "高雄市"])
    assert seen[0]["CountyName"] == "臺北市,高雄市"
    assert seen[0]["Date"] == "2026-11-27"


def test_health_products() -> None:
    with client() as cwa:
        heat = cwa.health.heat_injury()
        cold = cwa.health.cold_injury(DAXI)
        cold_hourly = cwa.health.cold_injury(hourly=True)
        difference = cwa.health.temperature_difference(["嘉義縣新港鄉"])
        difference_hourly = cwa.health.temperature_difference(hourly=True)
        with pytest.raises(TypeError, match="bool"):
            call(cwa.health.cold_injury, DAXI, hourly=1)
        with pytest.raises(NotFoundError, match="Township"):
            cwa.health.heat_injury(DAXI)
    assert heat[0].periods[0].end is None
    assert cold.periods[0].end is not None and cold.periods[0].index is not None
    assert cold.periods[0].warning is None
    assert cold_hourly[0].periods[0].index is not None
    daily = next(iter(difference.values())).periods[0]
    assert daily.index is None and daily.max_temperature is not None
    assert difference_hourly[0].periods[0].index is not None


def test_county_forecast_merges_elements_by_period() -> None:
    with client() as cwa:
        chiayi = cwa.forecast.county(County.CHIAYI_COUNTY)
        both = cwa.forecast.county(["嘉義縣"])
        assert cwa.forecast.county()[0] == chiayi
    first = chiayi.periods[0]
    assert len(chiayi.periods) == 3
    assert first.condition and first.condition_code
    assert first.min_temperature is not None and first.max_temperature is not None
    assert first.precipitation_probability is not None and first.comfort
    assert both[County.CHIAYI_COUNTY] == chiayi


def test_climate_products() -> None:
    with client() as cwa:
        daily = cwa.climate.daily("466881")
        rainfall = cwa.climate.rainfall(["466881"])
        normals = cwa.climate.normals()
        stations = cwa.climate.stations()
        ozone = cwa.climate.ozone()
        with pytest.raises(ValueError, match="staffed"):
            call(cwa.climate.stations, kind="all")
        with pytest.raises(NotFoundError):
            cwa.climate.stations(kind="automatic")
    assert daily.station.name_en == "New Taipei"
    assert daily.temperatures[0].maximum is not None
    assert daily.hours[0].wind_direction == "X,X"
    assert rainfall["466881"].months[0].total is not None
    first = normals[0]
    assert (first.first_year, first.last_year) == (2002, 2020)
    assert [month.month for month in first.months] == list(range(1, 13))
    assert first.months[0].days_min_at_most_10 == 3.5
    assert stations[0].ended is not None and stations[0].county is County.TAIPEI
    assert ozone[0].values[0].value is None  # "**": the annual mean is incomplete


def test_observation_feeds() -> None:
    with client() as cwa:
        gauges = cwa.observations.rainfall()
        gauge = cwa.observations.rainfall(gauges[0].id)
        uv = cwa.observations.uv(["467420"])
        staffed = cwa.observations.staffed()
        hsinchu = cwa.observations.staffed("467571")
    assert gauge.coordinates is not None and gauge.township is not None
    assert gauge.past_3_days is not None
    assert uv["467420"].date == date(2026, 11, 27)
    assert len(staffed) == 2
    assert hsinchu.precipitation.millimetres is None  # published as -990.0
    assert hsinchu.source.dataset_id == "O-A0003-001"


def test_hazard_warnings_include_upcoming_ones() -> None:
    with client() as cwa:
        hazards = cwa.alerts.hazards()
        wind = cwa.alerts.hazards("桃園市蘆竹區", alert_type=AlertType.WIND)
        batch = cwa.alerts.hazards(["臺北市", "桃園市"])
        assert cwa.alerts.hazards([]) == {}
    assert hazards.complete
    assert Counter(item.source.dataset_id for item in hazards)["W-C0033-006"] == 1
    assert {source.dataset_id for source in hazards.sources} == set(
        datasets.WARNING_IDS[3:8]
    )
    alert = wind[0]
    assert alert.effective_at > NOW  # issued now, starting the next morning
    assert alert.affects("桃園市蘆竹區") is Match.YES
    assert not batch[County.TAIPEI] and batch[County.TAOYUAN]


def test_hazard_feed_failures() -> None:
    def broken(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("W-C0033-004"):
            return httpx2.Response(200, content=b"<other/>")
        return respond(request)

    with client(broken) as cwa:
        with pytest.raises(DataValidationError, match="W-C0033-004"):
            cwa.alerts.hazards()
        with pytest.raises(BatchError):
            cwa.alerts.hazards(["臺北市"])


def test_english_earthquake_reports() -> None:
    with client() as cwa:
        report = cwa.earthquakes.latest(language="en")
        with pytest.raises(ValueError, match="language"):
            call(cwa.earthquakes.recent, language="fr")
    assert report is not None
    assert report.source.dataset_id in ("E-A0015-002", "E-A0016-002")
    counties = {item.county for item in report.intensities}
    assert counties - {None}


def test_schema_errors_become_validation_errors() -> None:
    def broken(request: httpx2.Request) -> httpx2.Response:
        body = {"success": "true", "records": {"location": [{"weatherElement": 1}]}}
        return httpx2.Response(200, json=body)

    with client(broken) as cwa:
        with pytest.raises(DataValidationError, match="F-C0032-001"):
            cwa.forecast.county()
        with pytest.raises(DataValidationError, match="C-B0027-001"):
            cwa.datasets.get(datasets.CLIMATE_NORMALS)


def test_every_swagger_dataset_has_a_descriptor() -> None:
    expected = json.loads((FIXTURES.parent / "swagger-ids.json").read_text("utf-8"))
    found: set[str] = set(datasets.WARNING_IDS)
    for name in datasets.__all__:
        value: object = getattr(datasets, name)
        items: tuple[object, ...] = (
            cast(tuple[object, ...], value) if isinstance(value, tuple) else (value,)
        )
        found |= {item.id for item in items if isinstance(item, datasets.Dataset)}
    found |= {item.id for pair in datasets.COUNTY_FORECASTS.values() for item in pair}
    assert sorted(found) == expected


def test_async_resources() -> None:
    async def run() -> None:
        async with (
            httpx2.AsyncClient(transport=httpx2.MockTransport(respond)) as http,
            AsyncCWA("key", http_client=http) as cwa,
        ):
            assert await cwa.tsunamis.latest() == (await cwa.tsunamis.recent())[0]
            assert (await cwa.marine.tides("花蓮縣吉安鄉")).name == "花蓮縣吉安鄉"
            assert await cwa.marine.sea()
            day = date(2025, 1, 1)
            assert (await cwa.astronomy.sun("嘉義縣", date=day)).rise_clock
            assert await cwa.astronomy.moon(["嘉義縣"], date=day)
            assert await cwa.health.heat_injury()
            assert await cwa.health.cold_injury()
            assert await cwa.health.temperature_difference()
            assert await cwa.forecast.county()
            assert await cwa.climate.daily()
            assert await cwa.climate.rainfall()
            assert await cwa.climate.normals()
            assert await cwa.climate.stations()
            assert await cwa.climate.ozone()
            assert await cwa.observations.rainfall()
            assert await cwa.observations.uv()
            assert await cwa.observations.staffed()
            assert await cwa.alerts.hazards()
            assert await cwa.alerts.hazards([]) == {}
            assert await cwa.earthquakes.recent(language="en")

    anyio.run(run)


@pytest.fixture
def owned(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve fixtures to the clients that module functions create."""

    def handle(_: httpx2.HTTPTransport, request: httpx2.Request) -> httpx2.Response:
        return respond(request)

    monkeypatch.setattr(httpx2.HTTPTransport, "handle_request", handle)
    monkeypatch.setenv("CWA_API_KEY", "environment")


@pytest.mark.usefixtures("owned")
def test_module_functions_match_the_client() -> None:
    from cwa import (
        alerts,
        astronomy,
        climate,
        earthquakes,
        forecast,
        health,
        marine,
        observations,
        tsunamis,
    )

    day = date(2025, 1, 1)
    with CWA() as cwa:
        assert tsunamis.recent(limit=2) == cwa.tsunamis.recent(limit=2)
        assert tsunamis.latest() == cwa.tsunamis.latest()
        assert marine.tides("N00900") == cwa.marine.tides("N00900")
        assert marine.sea(days=2) == cwa.marine.sea()
        assert astronomy.sun("嘉義縣", date=day) == cwa.astronomy.sun(
            "嘉義縣", date=day
        )
        assert astronomy.moon("嘉義縣", date=day) == cwa.astronomy.moon(
            "嘉義縣", date=day
        )
        assert health.heat_injury() == cwa.health.heat_injury()
        assert health.cold_injury(DAXI) == cwa.health.cold_injury(DAXI)
        assert health.temperature_difference(hourly=True) == (
            cwa.health.temperature_difference(hourly=True)
        )
        assert climate.daily() == cwa.climate.daily()
        assert climate.rainfall() == cwa.climate.rainfall()
        assert climate.normals() == cwa.climate.normals()
        assert climate.stations() == cwa.climate.stations()
        assert climate.ozone() == cwa.climate.ozone()
        assert forecast.county() == cwa.forecast.county()
        assert observations.rainfall() == cwa.observations.rainfall()
        assert observations.uv() == cwa.observations.uv()
        assert observations.staffed() == cwa.observations.staffed()
        assert alerts.hazards() == cwa.alerts.hazards()
        assert alerts.hazards(["臺北市"]) == cwa.alerts.hazards(["臺北市"])
        assert earthquakes.recent(language="en") == cwa.earthquakes.recent(
            language="en"
        )
        assert earthquakes.latest(language="en") == cwa.earthquakes.latest(
            language="en"
        )


@pytest.mark.parametrize(
    ("dataset", "record"),
    [
        (datasets.SUN, {"Date": "2025-01-01", "SunRiseTime": 641}),
        (datasets.SUN, {"Date": "2025-01-01", "SunTransitAlt": "high"}),
        (datasets.SUN, {"Date": 20250101}),
        (
            datasets.RAIN_GAUGES,
            {"GeoInfo": {"Coordinates": [{"CoordinateName": "WGS84"}]}},
        ),
        (datasets.DAILY_UV, {"UVIndex": True}),
        (datasets.DAILY_UV, {"UVIndex": "inf"}),
        (datasets.STAFFED_STATION_HISTORY, {"StationName": 5}),
        (datasets.STAFFED_STATION_HISTORY, {"CountyName": 5}),
    ],
)
def test_invalid_values_fail_validation(
    dataset: datasets.Dataset[object], record: dict[str, object]
) -> None:
    def broken(request: httpx2.Request) -> httpx2.Response:
        base: dict[str, object] = {"StationID": "1", "StationName": "測站"}
        wrapped = {
            "A-B0062-001": {
                "locations": {"location": [{"CountyName": "臺北市", "time": [record]}]}
            },
            "O-A0002-001": {
                "Station": [{"StationId": "1", "StationName": "站", **record}]
            },
            "O-A0005-001": {
                "weatherElement": {"Date": "2026-11-27", "location": [base | record]}
            },
            "C-B0074-001": {"data": {"stationStatus": {"station": [base | record]}}},
        }
        identifier = request.url.path.rsplit("/", 1)[1]
        return httpx2.Response(200, json={"records": wrapped[identifier]})

    with client(broken) as cwa, pytest.raises(DataValidationError):
        cwa.datasets.get(dataset)


def test_selection_inputs_are_checked() -> None:
    with client() as cwa:
        with pytest.raises(TypeError, match="station ID"):
            call(cwa.climate.daily, 5)
        with pytest.raises(TypeError, match="Township"):
            call(cwa.health.heat_injury, 5)
        with pytest.raises(TypeError, match="County"):
            call(cwa.forecast.county, 5)
        with pytest.raises(TypeError, match="ordered sequence"):
            call(cwa.climate.daily, {"466881"})
        with pytest.raises(TypeError, match="ordered sequence"):
            call(cwa.astronomy.sun, {"臺北市"})


def test_time_series_are_sorted() -> None:
    from types import SimpleNamespace

    from cwa._records import ordered

    items = (SimpleNamespace(at=2), SimpleNamespace(at=None), SimpleNamespace(at=1))
    result = cast(tuple[SimpleNamespace, ...], call(ordered("at").func, items))
    assert [item.at for item in result] == [1, 2, None]
