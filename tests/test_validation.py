from collections.abc import Callable, Generator
from contextlib import contextmanager

import anyio
import httpx2
import pytest

from cwa import (
    CWA,
    AsyncCWA,
    AuthenticationError,
    BatchError,
    Coordinates,
    County,
    DataValidationError,
    NotFoundError,
    Township,
    UnknownLocationError,
    datasets,
)
from tests.test_forecast import forecast_payload
from tests.test_forecast_parsing import location_record, product_payload
from tests.test_observations import observation_response

type Handler = Callable[[httpx2.Request], httpx2.Response]

XINYI = Township.TAIPEI.XINYI
ZUOYING = Township.KAOHSIUNG.ZUOYING
_TAIPEI, _TAIPEI_WEEK = (p.id for p in datasets.COUNTY_FORECASTS[County.TAIPEI])


@contextmanager
def _client(handler: Handler) -> Generator[CWA]:
    with (
        httpx2.Client(transport=httpx2.MockTransport(handler)) as http,
        CWA("key", http_client=http) as client,
    ):
        yield client


def call(function: Callable[..., object], *args: object, **kwargs: object) -> object:
    """Call a public function with arguments its annotations reject."""
    return function(*args, **kwargs)


def _forecasts(request: httpx2.Request) -> httpx2.Response:
    identifier = request.url.path.rsplit("/", 1)[1]
    if identifier == _TAIPEI:
        return httpx2.Response(200, json=forecast_payload(County.TAIPEI, identifier))
    return httpx2.Response(401)


@pytest.mark.parametrize("value", [{XINYI}, (item for item in [XINYI]), {XINYI: 1}])
def test_batches_require_ordered_sequences(value: object) -> None:
    with _client(_forecasts) as client:
        with pytest.raises(TypeError, match="ordered sequence"):
            call(client.forecast.get, value)
        with pytest.raises(TypeError, match="ordered sequence"):
            call(client.datasets.get, value)
        with pytest.raises(TypeError, match="ordered sequence"):
            call(client.alerts.active, value)


@pytest.mark.parametrize(
    ("days", "errors"), [(0, "raise"), (8, "raise"), (True, "raise"), (1, "ignore")]
)
def test_forecast_arguments_are_validated_before_requests(
    days: int, errors: str
) -> None:
    def fail(_: httpx2.Request) -> httpx2.Response:
        raise AssertionError("no request expected")

    with _client(fail) as client:
        with pytest.raises(ValueError):
            call(client.forecast.get, [XINYI], days=days, errors=errors)


def test_rejected_credentials_stop_the_whole_batch() -> None:
    with _client(_forecasts) as client:
        with pytest.raises(AuthenticationError):
            client.forecast.get([XINYI, ZUOYING], days=1, errors="collect")
        with pytest.raises(AuthenticationError):
            client.forecast.get(ZUOYING, days=1)

    async def run() -> None:
        async with httpx2.AsyncClient(
            transport=httpx2.MockTransport(_forecasts)
        ) as http:
            async with AsyncCWA("key", http_client=http) as client:
                with pytest.raises(AuthenticationError):
                    await client.forecast.get([ZUOYING, XINYI], days=1)

    anyio.run(run)


def test_scalar_and_batch_failures() -> None:
    def respond(request: httpx2.Request) -> httpx2.Response:
        identifier = request.url.path.rsplit("/", 1)[1]
        if identifier in (_TAIPEI, _TAIPEI_WEEK):
            return httpx2.Response(
                200, json=forecast_payload(County.TAIPEI, identifier)
            )
        return httpx2.Response(404)

    with _client(respond) as client:
        with pytest.raises(NotFoundError):
            client.forecast.get(ZUOYING, days=1)
        with pytest.raises(BatchError) as raised:
            client.forecast.get([XINYI, ZUOYING], days=1)
    assert tuple(raised.value.failures) == (ZUOYING,)
    assert raised.value.completed == (XINYI,)


def test_locations_need_reference_points_and_valid_limits() -> None:
    unplaced = Township(XINYI.code, XINYI.name, XINYI.county)
    with _client(observation_response) as client:
        with pytest.raises(UnknownLocationError, match="reference point"):
            client.stations.nearest(unplaced)
        for distance in (-1.0, float("nan"), float("inf")):
            with pytest.raises(ValueError, match="max_distance_km"):
                client.stations.nearest(XINYI, max_distance_km=distance)
        with pytest.raises(ValueError, match="limit"):
            client.stations.nearest(XINYI, limit=0)
    with pytest.raises(ValueError):
        Coordinates(latitude=91, longitude=0)


def _forecast_record(time: dict[str, datasets.JsonValue]) -> datasets.JsonValue:
    element: datasets.JsonValue = {
        "ElementName": "溫度",
        "Time": [{**time, "ElementValue": [{"Temperature": "1"}]}],
    }
    return product_payload([location_record([element])])


@pytest.mark.parametrize(
    "time",
    [
        {"DataTime": "2026-11-28T00:00:00", "StartTime": "2026-11-28T00:00:00"},
        {"StartTime": "2026-11-28T00:00:00"},
        {"StartTime": "2026-11-28T06:00:00", "EndTime": "2026-11-28T06:00:00"},
        {"DataTime": "tomorrow"},
        {"DataTime": 20261128},
    ],
)
def test_typed_forecast_records_reject_invalid_times(
    time: dict[str, datasets.JsonValue],
) -> None:
    descriptor = datasets.COUNTY_FORECASTS[County.TAIPEI][0]
    body = _forecast_record(time)
    with _client(lambda _: httpx2.Response(200, json=body)) as client:
        with pytest.raises(DataValidationError, match="schema validation"):
            client.datasets.get(descriptor)
        with pytest.raises(BatchError) as raised:
            client.datasets.get([descriptor])
    assert isinstance(raised.value.failures[descriptor], DataValidationError)


def test_raw_returns_bodies_that_only_resemble_json() -> None:
    body = b"{not json"
    with _client(lambda _: httpx2.Response(200, content=body)) as client:
        assert client.datasets.raw(_TAIPEI) == body
