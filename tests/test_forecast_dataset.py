from datetime import datetime
from pathlib import Path
from typing import assert_type
from zoneinfo import ZoneInfo

import httpx2
import pytest

from cwa import CWA, County, DataValidationError, datasets


def test_county_forecast_descriptor() -> None:
    body = Path(__file__).with_name("fixtures").joinpath("forecast.json").read_bytes()
    short, _ = datasets.COUNTY_FORECASTS[County.TAIPEI]

    def respond(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path.endswith("/F-D0047-061")
        return httpx2.Response(200, content=body)

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        dataset = assert_type(
            client.datasets.get(short), datasets.TownshipForecastDataset
        )
    (group,) = dataset.records.locations
    (location,) = group.locations
    assert location.geocode == "63000020"
    first, second = location.elements
    assert first.times[0].values[0].temperature == "19"
    taipei = ZoneInfo("Asia/Taipei")
    assert first.times[0].instant == datetime(2026, 11, 28, tzinfo=taipei)
    assert second.times[0].end == datetime(2026, 11, 28, 3, tzinfo=taipei)
    assert second.times[0].values[0].probability == "0"


def test_invalid_typed_payload() -> None:
    def respond(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json={"success": "true", "records": {}})

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
        pytest.raises(DataValidationError, match="F-D0047-089"),
    ):
        client.datasets.get(datasets.NATIONWIDE_TOWNSHIP_3_DAY)
