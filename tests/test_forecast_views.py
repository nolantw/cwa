import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from cwa import DataValidationError, Forecast, WeatherCondition
from cwa.datasets import JsonValue
from tests.test_forecast_parsing import (
    LONG_PRODUCT,
    SHORT_PRODUCT,
    XINYI,
    collect_forecasts,
    location_record,
    product_payload,
)


def _span(name: str, field: str, *spans: tuple[str, str, str]) -> JsonValue:
    return {
        "ElementName": name,
        "Time": [
            {"StartTime": start, "EndTime": end, "ElementValue": [{field: value}]}
            for start, end, value in spans
        ],
    }


def _forecast(
    monkeypatch: pytest.MonkeyPatch, *elements: JsonValue, days: int = 1
) -> Forecast:
    result = collect_forecasts(
        monkeypatch,
        {SHORT_PRODUCT: product_payload([location_record(list(elements))])},
        days=days,
    )
    return result.successes[XINYI]


def test_daily_extremes_require_full_published_coverage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    covered = _forecast(
        monkeypatch,
        _span(
            "最低溫度",
            "MinTemperature",
            ("2026-11-28T00:00:00", "2026-11-28T12:00:00", "14"),
            ("2026-11-28T12:00:00", "2026-11-29T00:00:00", "16"),
        ),
        _span(
            "最高溫度",
            "MaxTemperature",
            ("2026-11-28T00:00:00", "2026-11-29T00:00:00", "25"),
        ),
    )
    assert covered.today is not None
    assert (covered.today.temperature.min, covered.today.temperature.max) == (14, 25)

    gap = _forecast(
        monkeypatch,
        _span(
            "最低溫度",
            "MinTemperature",
            ("2026-11-28T00:00:00", "2026-11-28T06:00:00", "14"),
            ("2026-11-28T12:00:00", "2026-11-29T00:00:00", "16"),
        ),
        _span(
            "最高溫度",
            "MaxTemperature",
            ("2026-11-28T00:00:00", "2026-11-28T18:00:00", "25"),
        ),
    )
    assert gap.today is not None
    assert (gap.today.temperature.min, gap.today.temperature.max) == (None, None)


def test_daily_condition_uses_a_whole_day_or_the_daytime_period(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    whole = _forecast(
        monkeypatch,
        _span(
            "天氣現象", "Weather", ("2026-11-28T00:00:00", "2026-11-29T00:00:00", "晴")
        ),
    )
    assert whole.today is not None
    assert whole.today.condition == WeatherCondition("晴")
    daytime = _forecast(
        monkeypatch,
        _span(
            "天氣現象", "Weather", ("2026-11-28T06:00:00", "2026-11-28T18:00:00", "晴")
        ),
    )
    assert daytime.today is not None
    assert daytime.today.condition == WeatherCondition("晴")
    night = _forecast(
        monkeypatch,
        _span(
            "天氣現象", "Weather", ("2026-11-28T18:00:00", "2026-11-29T06:00:00", "晴")
        ),
    )
    assert night.today is not None
    assert night.today.condition is None


def test_daily_extremes_span_published_twelve_hour_periods(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    week = _forecast(
        monkeypatch,
        _span(
            "最低溫度",
            "MinTemperature",
            ("2026-11-27T18:00:00", "2026-11-28T06:00:00", "15"),
            ("2026-11-28T06:00:00", "2026-11-28T18:00:00", "18"),
            ("2026-11-28T18:00:00", "2026-11-29T06:00:00", "16"),
        ),
        _span(
            "最高溫度",
            "MaxTemperature",
            ("2026-11-28T06:00:00", "2026-11-28T18:00:00", "24"),
        ),
    )
    assert week.today is not None
    assert (week.today.temperature.min, week.today.temperature.max) == (15, None)


def test_numeric_series_ignores_missing_samples(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    temperature: JsonValue = {
        "ElementName": "溫度",
        "Time": [
            {
                "DataTime": "2026-11-28T00:00:00",
                "ElementValue": [{"Temperature": "12"}],
            },
            {"DataTime": "2026-11-28T03:00:00", "ElementValue": [{"Temperature": "-"}]},
            {
                "DataTime": "2026-11-28T06:00:00",
                "ElementValue": [{"Temperature": "20"}],
            },
        ],
    }
    forecast = _forecast(monkeypatch, temperature)
    series = forecast.temperature
    assert [sample.value for sample in series] == [12, None, 20]
    assert (series.min(), series.max(), series.mean()) == (12, 20, 16)
    empty = _forecast(monkeypatch)
    assert (empty.temperature.min(), empty.temperature.max()) == (None, None)
    assert empty.temperature.mean() is None


def test_time_views_stay_within_the_forecast(monkeypatch: pytest.MonkeyPatch) -> None:
    forecast = _forecast(
        monkeypatch,
        _span(
            "12小時降雨機率",
            "ProbabilityOfPrecipitation",
            ("2026-11-28T00:00:00", "2026-11-28T12:00:00", "20"),
        ),
    )
    start = forecast.days[0].periods[0].sample.start
    assert forecast.on(date(2026, 11, 28)) == forecast.today
    assert forecast.on(date(2026, 11, 29)) is None
    assert forecast.at(start - timedelta(seconds=1)) is None
    assert forecast.at(start + timedelta(days=1)) is None
    assert forecast.at(start + timedelta(hours=13)) is None
    at = forecast.at(start + timedelta(hours=1))
    assert at is not None
    assert [period.sample.value for period in at.periods] == [20]
    later = forecast.between(start + timedelta(days=2), start + timedelta(days=3))
    assert later.days == ()
    assert len(later) == 0
    with pytest.raises(ValueError, match="precede"):
        forecast.between(start, start)
    assert forecast.at(datetime(2026, 11, 28, 1)) == at
    sample = forecast.days[0].periods[0].sample
    assert not sample.overlaps(start + timedelta(hours=1), start + timedelta(hours=1))
    assert sample.contains(start)
    assert not sample.contains(sample.end or start)


def _temperature(value: str, updated: str, *, span: bool) -> JsonValue:
    time: dict[str, JsonValue] = (
        {"StartTime": "2026-11-28T03:00:00", "EndTime": "2026-11-28T06:00:00"}
        if span
        else {"DataTime": "2026-11-28T03:00:00"}
    )
    time["ElementValue"] = [{"Temperature": value}]
    return product_payload(
        [location_record([{"ElementName": "溫度", "Time": [time]}])], updated=updated
    )


def test_values_at_an_instant_prefer_newer_and_narrower_samples(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    updated = "2026-11-28T05:00:00+08:00"
    older = "2026-11-27T23:00:00+08:00"
    result = collect_forecasts(
        monkeypatch,
        {
            SHORT_PRODUCT: _temperature("18", updated, span=False),
            LONG_PRODUCT: _temperature("17", older, span=True),
        },
        days=7,
    )
    forecast = result.successes[XINYI]
    instant = forecast.days[0].periods[0].sample.start
    at = forecast.at(instant)
    assert at is not None
    assert [period.sample.value for period in at.periods] == [18]

    same_rank = collect_forecasts(
        monkeypatch,
        {
            SHORT_PRODUCT: _temperature("18", updated, span=True),
            LONG_PRODUCT: _temperature("18", updated, span=False),
        },
        days=7,
    ).successes[XINYI]
    point = same_rank.at(instant)
    assert point is not None
    assert {period.sample.end for period in point.periods} == {None}


def test_conflicting_values_at_an_instant_are_reported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    updated = "2026-11-28T05:00:00+08:00"

    def product(start: str, end: str, value: str) -> JsonValue:
        element = _span("溫度", "Temperature", (start, end, value))
        return product_payload([location_record([element])], updated=updated)

    forecast = collect_forecasts(
        monkeypatch,
        {
            SHORT_PRODUCT: product("2026-11-28T03:00:00", "2026-11-28T06:00:00", "18"),
            LONG_PRODUCT: product("2026-11-28T04:00:00", "2026-11-28T07:00:00", "19"),
        },
        days=7,
    ).successes[XINYI]
    start = forecast.days[0].periods[0].sample.start
    assert forecast.at(start) is not None
    with pytest.raises(DataValidationError, match="Conflicting 溫度"):
        forecast.at(start + timedelta(hours=2))


def test_broken_optional_dependency_is_not_masked(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "pyarrow.py").write_text("import missing_native_extension\n")
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    monkeypatch.delitem(sys.modules, "pyarrow", raising=False)
    empty = _forecast(monkeypatch)
    with pytest.raises(ModuleNotFoundError, match="missing_native_extension"):
        empty.to_arrow()
