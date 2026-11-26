from collections.abc import Callable
from datetime import datetime

import httpx2
import pytest

import cwa
from cwa import CWA, BatchResult, Coordinates, County, Township, datasets
from tests.test_alerts import ALERT_AS_OF, alert_response
from tests.test_earthquakes import earthquake_response
from tests.test_forecast import forecast_payload
from tests.test_observations import observation_response
from tests.test_typhoons import CYCLONE_ISSUED, cyclone_response
from tests.test_validation import call

TAIPEI_101 = Coordinates(latitude=25.034, longitude=121.5645)
_PRODUCT_COUNTIES = {
    product.id: county
    for county, products in datasets.COUNTY_FORECASTS.items()
    for product in products
}


def _respond(request: httpx2.Request) -> httpx2.Response:
    identifier = request.url.path.rsplit("/", 1)[1]
    if identifier in _PRODUCT_COUNTIES:
        payload = forecast_payload(_PRODUCT_COUNTIES[identifier], identifier)
        return httpx2.Response(200, json=payload)
    if identifier == "O-A0001-001":
        return observation_response(request)
    if identifier.startswith("E-"):
        return earthquake_response(request)
    if identifier == "W-C0034-005":
        return cyclone_response(request)
    if identifier.startswith("W-"):
        return alert_response(request)
    return httpx2.Response(404)


@pytest.fixture
def upstream(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Serve fixtures through the default network transport of owned clients."""
    calls: list[str] = []

    def handle(_: httpx2.HTTPTransport, request: httpx2.Request) -> httpx2.Response:
        assert request.headers["Authorization"] == "environment"
        calls.append(request.url.path.rsplit("/", 1)[1])
        return _respond(request)

    monkeypatch.setattr(httpx2.HTTPTransport, "handle_request", handle)
    monkeypatch.setenv("CWA_API_KEY", "environment")
    return calls


def _at(monkeypatch: pytest.MonkeyPatch, instant: datetime) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: instant)


def _same[T](module: Callable[[], T], client: Callable[[CWA], T]) -> T:
    result = module()
    with CWA() as session:
        assert client(session) == result
    return result


def test_module_functions_require_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(cwa.ConfigurationError, match="CWA_API_KEY"):
        cwa.forecast.get(Township.TAIPEI.XINYI)


def test_forecast_functions_match_the_client(
    monkeypatch: pytest.MonkeyPatch, upstream: list[str]
) -> None:
    _at(monkeypatch, ALERT_AS_OF)
    xinyi = Township.TAIPEI.XINYI
    single = _same(
        lambda: cwa.forecast.get("臺北市信義區", days=1),
        lambda client: client.forecast.get(xinyi, days=1),
    )
    assert single.location is xinyi
    batch = _same(
        lambda: cwa.forecast.get([xinyi, "高雄市左營區"], days=1),
        lambda client: client.forecast.get([xinyi, Township.KAOHSIUNG.ZUOYING], days=1),
    )
    assert batch[xinyi] == single
    collected = cwa.forecast.get(County.HUALIEN, days=1, errors="collect")
    assert isinstance(collected, BatchResult)
    assert collected.complete
    assert tuple(collected.successes) == County.HUALIEN.townships
    everything = cwa.forecast.get_all(days=1)
    assert len(everything) == sum(len(county.townships) for county in County)
    assert cwa.forecast.get_all(days=1, errors="collect").complete
    with pytest.raises(ValueError, match="sequence"):
        call(cwa.forecast.get, xinyi, errors="collect")


def test_weather_functions_match_the_client(
    monkeypatch: pytest.MonkeyPatch, upstream: list[str]
) -> None:
    _at(monkeypatch, ALERT_AS_OF)
    xinyi = Township.TAIPEI.XINYI
    single = _same(
        lambda: cwa.weather.get(xinyi, days=1),
        lambda client: client.weather.get("臺北市信義區", days=1),
    )
    assert single.current is not None
    assert single.current.observation.station.id == "FRESH"
    batch = cwa.weather.get([xinyi], days=1, errors="collect")
    assert batch.successes == {xinyi: single}
    assert cwa.weather.get([xinyi], days=1)[xinyi] == single
    assert len(cwa.weather.get_all(days=1)) == sum(
        len(county.townships) for county in County
    )
    assert cwa.weather.get_all(days=1, errors="collect").complete
    with pytest.raises(ValueError, match="sequence"):
        call(cwa.weather.get, xinyi, errors="collect")


def test_station_and_observation_functions_match_the_client(
    monkeypatch: pytest.MonkeyPatch, upstream: list[str]
) -> None:
    _at(monkeypatch, ALERT_AS_OF)
    station = _same(
        lambda: cwa.stations.get("FRESH"), lambda client: client.stations.get("FRESH")
    )
    assert _same(
        lambda: cwa.stations.get(["FRESH", "OLD"]),
        lambda client: client.stations.get(["FRESH", "OLD"]),
    ) == {"FRESH": station, "OLD": cwa.stations.get("OLD")}
    catalog = _same(
        lambda: cwa.stations.list(county=County.TAIPEI),
        lambda client: client.stations.list(county=County.TAIPEI),
    )
    assert [item.id for item in catalog] == ["FRESH", "MISSING", "OLD"]
    nearest = _same(
        lambda: cwa.stations.nearest(TAIPEI_101, limit=2),
        lambda client: client.stations.nearest(TAIPEI_101, limit=2),
    )
    assert [item.station.id for item in nearest] == ["OLD", "FRESH"]
    latest = _same(
        lambda: cwa.observations.latest(station),
        lambda client: client.observations.latest("FRESH"),
    )
    assert latest is not None
    assert latest.station.id == "FRESH"
    assert cwa.observations.latest(["FRESH", "MISSING"]) == {
        "FRESH": latest,
        "MISSING": None,
    }
    current = _same(
        lambda: cwa.observations.nearest(TAIPEI_101),
        lambda client: client.observations.nearest(TAIPEI_101),
    )
    assert current is not None
    assert current.observation.station.id == "FRESH"
    assert cwa.observations.nearest([TAIPEI_101]) == {TAIPEI_101: current}


def test_alert_functions_match_the_client(
    monkeypatch: pytest.MonkeyPatch, upstream: list[str]
) -> None:
    _at(monkeypatch, ALERT_AS_OF)
    every = _same(lambda: cwa.alerts.active(), lambda client: client.alerts.active())
    regional = _same(
        lambda: cwa.alerts.active(Township.TAIPEI.XINYI),
        lambda client: client.alerts.active("臺北市信義區"),
    )
    assert set(regional) <= set(every)
    assert cwa.alerts.active([Township.TAIPEI.XINYI]) == {
        Township.TAIPEI.XINYI: regional
    }


def test_earthquake_functions_match_the_client(
    monkeypatch: pytest.MonkeyPatch, upstream: list[str]
) -> None:
    _at(monkeypatch, datetime.fromisoformat("2026-11-27T08:00:00+08:00"))
    reports = _same(
        lambda: cwa.earthquakes.recent(limit=5),
        lambda client: client.earthquakes.recent(limit=5),
    )
    assert (
        _same(cwa.earthquakes.latest, lambda client: client.earthquakes.latest())
        == (reports[0])
    )


def test_cyclone_and_dataset_functions_match_the_client(
    monkeypatch: pytest.MonkeyPatch, upstream: list[str]
) -> None:
    _at(monkeypatch, CYCLONE_ISSUED)
    cyclones = _same(cwa.typhoons.active, lambda client: client.typhoons.active())
    assert len(cyclones) == 2
    forecast_id = datasets.COUNTY_FORECASTS[County.TAIPEI][0].id
    raw_json = _same(
        lambda: cwa.datasets.get(forecast_id),
        lambda client: client.datasets.get(forecast_id),
    )
    assert isinstance(raw_json, dict)
    assert raw_json["success"] == "true"
    typed = cwa.datasets.get(datasets.COUNTY_FORECASTS[County.TAIPEI][0])
    assert typed.records.locations[0].name == "臺北市"
    assert cwa.datasets.get([forecast_id]) == {forecast_id: raw_json}
    assert cwa.datasets.raw("W-C0034-005", params={"format": "XML"}).startswith(b"<")
