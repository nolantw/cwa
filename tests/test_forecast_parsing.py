from datetime import datetime
from zoneinfo import ZoneInfo

import httpx2
import pytest

from cwa import (
    CWA,
    BatchResult,
    DataValidationError,
    Forecast,
    NotFoundError,
    Township,
    WeatherCondition,
)
from cwa.datasets import JsonValue

XINYI = Township.TAIPEI.XINYI
_START = datetime(2026, 11, 28, tzinfo=ZoneInfo("Asia/Taipei"))
SHORT_PRODUCT, LONG_PRODUCT = "F-D0047-061", "F-D0047-063"


def _interval(
    values: dict[str, JsonValue], start: str = "00", end: str = "12"
) -> JsonValue:
    return {
        "StartTime": f"2026-11-28T{start}:00:00",
        "EndTime": f"2026-11-28T{end}:00:00",
        "ElementValue": [values],
    }


def location_record(elements: list[JsonValue], code: str = XINYI.code) -> JsonValue:
    return {"LocationName": XINYI.name, "Geocode": code, "WeatherElement": elements}


def product_payload(
    locations: list[JsonValue], updated: str | None = None
) -> JsonValue:
    group: dict[str, JsonValue] = {
        "LocationsName": "臺北市",
        "Dataid": "D0047-061",
        "Location": locations,
    }
    if updated is not None:
        group["Update"] = updated
    return {"success": "true", "records": {"Locations": [group]}}


def collect_forecasts(
    monkeypatch: pytest.MonkeyPatch,
    products: dict[str, JsonValue],
    *,
    days: int = 1,
) -> BatchResult[Township, Forecast]:
    monkeypatch.setattr("cwa._time.now", lambda: _START)

    def respond(request: httpx2.Request) -> httpx2.Response:
        identifier = request.url.path.rsplit("/", 1)[1]
        # Tests that only exercise the short product get an empty long product.
        empty = product_payload([location_record([])])
        return httpx2.Response(200, json=products.get(identifier, empty))

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("key", http_client=http) as client,
    ):
        return client.forecast.get([XINYI], days=days, errors="collect")


def _element(name: str, values: dict[str, JsonValue]) -> list[JsonValue]:
    return [location_record([{"ElementName": name, "Time": [_interval(values)]}])]


@pytest.mark.parametrize(
    ("name", "values", "expected"),
    [
        (
            "天氣現象",
            {"Weather": "晴", "WeatherCode": "01"},
            WeatherCondition("晴", "01"),
        ),
        ("天氣現象", {"Weather": "多雲"}, WeatherCondition("多雲")),
        ("天氣現象", {"Weather": ""}, None),
        ("天氣預報綜合描述", {"WeatherDescription": "晴。"}, "晴。"),
        ("天氣預報綜合描述", {"WeatherDescription": ""}, None),
        ("風向", {"WindDirection": "偏北風"}, "偏北風"),
        ("風向", {}, None),
        ("溫度", {"Temperature": "-"}, None),
        ("溫度", {"Temperature": " "}, None),
        ("溫度", {"Temperature": "-3.5"}, -3.5),
        ("相對濕度", {"RelativeHumidity": "100"}, 100.0),
        ("相對溼度", {"RelativeHumidity": "0"}, 0.0),
        ("12小時降雨機率", {"ProbabilityOfPrecipitation": "30"}, 30),
        ("紫外線指數", {"UVIndex": 7}, 7.0),
        ("風速", {"WindSpeed": ">=11"}, None),
    ],
)
def test_published_values(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    values: dict[str, JsonValue],
    expected: object,
) -> None:
    result = collect_forecasts(
        monkeypatch, {SHORT_PRODUCT: product_payload(_element(name, values))}
    )
    (day,) = result.successes[XINYI]
    (period,) = day.periods
    assert period.element == name.replace("溼", "濕")
    if name == "風速":
        assert day.wind.max_speed == 11
        assert day.wind.max_speed_is_lower_bound
    else:
        assert period.sample.value == expected


@pytest.mark.parametrize(
    ("name", "values"),
    [
        ("12小時降雨機率", {"ProbabilityOfPrecipitation": "101"}),
        ("12小時降雨機率", {"ProbabilityOfPrecipitation": "12.5"}),
        ("相對濕度", {"RelativeHumidity": "120"}),
        ("風速", {"WindSpeed": "-1"}),
        ("風速", {"WindSpeed": "<= 3"}),
        ("溫度", {"Temperature": "nan"}),
        ("溫度", {"Temperature": "warm"}),
    ],
)
def test_invalid_values_fail_only_their_township(
    monkeypatch: pytest.MonkeyPatch, name: str, values: dict[str, JsonValue]
) -> None:
    result = collect_forecasts(
        monkeypatch, {SHORT_PRODUCT: product_payload(_element(name, values))}
    )
    assert not result.successes
    failure = result.failures[XINYI]
    assert failure.kind is DataValidationError
    assert failure.message == f"{SHORT_PRODUCT}: {XINYI.code} invalid {name} value."


def test_unsupported_elements_are_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    result = collect_forecasts(
        monkeypatch,
        {SHORT_PRODUCT: product_payload(_element("能見度", {"Value": "10"}))},
    )
    forecast = result.successes[XINYI]
    assert len(forecast) == 0
    source = forecast.sources[0]
    assert not source.partial


def test_feed_without_samples_is_partial(monkeypatch: pytest.MonkeyPatch) -> None:
    result = collect_forecasts(
        monkeypatch, {SHORT_PRODUCT: product_payload([location_record([])])}
    )
    source = result.successes[XINYI].sources[0]
    assert source.partial
    assert not source.stale


def test_feed_with_only_past_samples_is_stale(monkeypatch: pytest.MonkeyPatch) -> None:
    past: JsonValue = {
        "ElementName": "溫度",
        "Time": [
            {"DataTime": "2026-11-27T21:00:00", "ElementValue": [{"Temperature": "18"}]}
        ],
    }
    expired: JsonValue = {
        "ElementName": "12小時降雨機率",
        "Time": [
            {
                "StartTime": "2026-11-27T12:00:00",
                "EndTime": "2026-11-28T00:00:00",
                "ElementValue": [{"ProbabilityOfPrecipitation": "10"}],
            }
        ],
    }
    result = collect_forecasts(
        monkeypatch,
        {SHORT_PRODUCT: product_payload([location_record([past, expired])])},
    )
    forecast = result.successes[XINYI]
    source = forecast.sources[0]
    assert source.stale
    assert len(forecast) == 0


def test_missing_or_ambiguous_township_records(monkeypatch: pytest.MonkeyPatch) -> None:
    other = Township.TAIPEI.DA_AN.code
    missing = collect_forecasts(
        monkeypatch, {SHORT_PRODUCT: product_payload([location_record([], other)])}
    )
    assert missing.failures[XINYI].kind is NotFoundError
    assert missing.failures[XINYI].message == (
        f"{SHORT_PRODUCT}: forecast missing for {XINYI.full_name}."
    )

    first = location_record(
        [{"ElementName": "溫度", "Time": [_interval({"Temperature": "18"})]}]
    )
    second = location_record([])
    ambiguous = collect_forecasts(
        monkeypatch, {SHORT_PRODUCT: product_payload([first, second])}
    )
    assert ambiguous.failures[XINYI].kind is NotFoundError
    duplicate = collect_forecasts(
        monkeypatch, {SHORT_PRODUCT: product_payload([second, second])}
    )
    assert duplicate.complete


def _temperature(value: str) -> list[JsonValue]:
    return [
        location_record(
            [
                {
                    "ElementName": "溫度",
                    "Time": [
                        {
                            "DataTime": "2026-11-28T06:00:00",
                            "ElementValue": [{"Temperature": value}],
                        }
                    ],
                }
            ]
        )
    ]


def test_overlapping_products_prefer_the_newest_update(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = collect_forecasts(
        monkeypatch,
        {
            SHORT_PRODUCT: product_payload(
                _temperature("18"), updated="2026-11-28T05:00:00+08:00"
            ),
            LONG_PRODUCT: product_payload(
                _temperature("19"), updated="2026-11-27T23:00:00+08:00"
            ),
        },
        days=7,
    )
    forecast = result.successes[XINYI]
    (period,) = forecast.days[0].periods
    assert period.sample.value == 18
    assert period.sample.source.dataset_id == SHORT_PRODUCT
    assert {source.dataset_id for source in forecast.sources} == {
        SHORT_PRODUCT,
        LONG_PRODUCT,
    }


def test_overlapping_products_with_the_same_update_must_agree(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    updated = "2026-11-28T05:00:00+08:00"
    agreeing = collect_forecasts(
        monkeypatch,
        {
            SHORT_PRODUCT: product_payload(_temperature("18"), updated=updated),
            LONG_PRODUCT: product_payload(_temperature("18"), updated=updated),
        },
        days=7,
    )
    assert len(agreeing.successes[XINYI].days[0].periods) == 1
    conflicting = collect_forecasts(
        monkeypatch,
        {
            SHORT_PRODUCT: product_payload(_temperature("18"), updated=updated),
            LONG_PRODUCT: product_payload(_temperature("19"), updated=updated),
        },
        days=7,
    )
    failure = conflicting.failures[XINYI]
    assert failure.kind is DataValidationError
    assert failure.message == f"{LONG_PRODUCT}: conflicting 溫度 samples."
