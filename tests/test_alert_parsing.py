from collections.abc import Generator
from contextlib import contextmanager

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
    Township,
    UpstreamError,
)
from tests.test_alerts import (
    ALERT_AS_OF,
    CAP_NAMESPACE,
    CWA_NAMESPACE,
    META,
    VALID,
    cap_alert,
    event_alert,
    regional_alert,
)

XINYI = Township.TAIPEI.XINYI
_PAST = """
<validTime><startTime>2026-11-27T03:00:00+08:00</startTime>
<endTime>2026-11-27T05:00:00+08:00</endTime></validTime>
"""


def _hazard(phenomena: str, valid: str = VALID) -> str:
    return (
        "<hazardConditions><hazards><info>"
        f"<phenomena>{phenomena}</phenomena><significance>特報</significance>"
        f"</info>{valid}</hazards></hazardConditions>"
    )


def _regional_with(locations: str, meta: str = META) -> str:
    return f'<cwaopendata xmlns="{CWA_NAMESPACE}">{meta}<dataset>{locations}</dataset></cwaopendata>'


@contextmanager
def _client(monkeypatch: pytest.MonkeyPatch, **bodies: str | int) -> Generator[CWA]:
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)
    defaults: dict[str, str | int] = {
        "W-C0033-001": regional_alert(),
        "W-C0033-002": event_alert(),
        "W-C0034-001": cap_alert(),
    }
    defaults.update({key.replace("_", "-"): value for key, value in bodies.items()})

    def respond(request: httpx2.Request) -> httpx2.Response:
        body = defaults[request.url.path.rsplit("/", 1)[1]]
        if isinstance(body, int):
            return httpx2.Response(body)
        return httpx2.Response(200, content=body.encode())

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("key", http_client=http, retries=0) as client,
    ):
        yield client


def test_regional_warnings_complement_event_records(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    locations = (
        "<location><locationName>臺北市</locationName><geocode>63000</geocode>"
        + _hazard("豪雨")
        + "</location>"
        "<location><locationName>高雄市左營區</locationName>"
        + _hazard("陸上強風")
        + "</location>"
        "<location><locationName>花蓮縣</locationName>"
        + _hazard("濃霧", _PAST)
        + "</location>"
        "<location><locationName>外海</locationName>" + _hazard("低溫") + "</location>"
        "<location><locationName>新北市</locationName>"
        "<hazardConditions><hazards></hazards></hazardConditions></location>"
    )
    with _client(monkeypatch, W_C0033_001=_regional_with(locations)) as client:
        alerts = client.alerts.active()
        zuoying = client.alerts.active("高雄市左營區")
        county = client.alerts.active("高雄市")
    by_type = {alert.type: alert for alert in alerts}
    assert [alert.phenomena for alert in alerts].count("豪雨") == 1
    assert set(by_type) == {
        AlertType.RAIN,
        AlertType.WIND,
        AlertType.COLD,
        AlertType.TYPHOON,
    }
    wind = by_type[AlertType.WIND]
    assert wind.affects(Township.KAOHSIUNG.ZUOYING) is Match.YES
    assert wind.affects(Township.KAOHSIUNG.GUSHAN) is Match.NO
    assert wind.affects(County.KAOHSIUNG) is Match.YES
    cold = by_type[AlertType.COLD]
    assert cold.areas[0].county is None
    assert cold.affects(XINYI) is Match.UNKNOWN
    assert [alert.type for alert in zuoying] == [AlertType.COLD, AlertType.WIND]
    assert [alert.type for alert in county] == [AlertType.COLD, AlertType.WIND]
    assert alerts[0] == next(iter(alerts))


@pytest.mark.parametrize(
    ("dataset", "body"),
    [
        ("W_C0033_001", "<cwaopendata"),
        ("W_C0033_002", f'<cwaopendata xmlns="{CWA_NAMESPACE}">{META}</cwaopendata>'),
        ("W_C0033_001", _regional_with("<location></location>")),
        (
            "W_C0033_001",
            _regional_with(
                "<location><locationName>臺北市</locationName>"
                + _hazard(
                    "豪雨",
                    "<validTime><startTime>2026-11-28T05:00:00+08:00</startTime>"
                    "<endTime>2026-11-28T03:00:00+08:00</endTime></validTime>",
                )
                + "</location>"
            ),
        ),
        (
            "W_C0034_001",
            cap_alert()
            .replace("<onset>2026-11-28T03:00:00+08:00</onset>", "")
            .replace("<sent>2026-11-28T03:00:00+08:00</sent>", ""),
        ),
        ("W_C0033_002", "<dataset><success>false</success><records/></dataset>"),
    ],
)
def test_invalid_warning_structures(
    monkeypatch: pytest.MonkeyPatch, dataset: str, body: str
) -> None:
    with _client(monkeypatch, **{dataset: body}) as client:
        with pytest.raises(DataValidationError, match=dataset.replace("_", "-")):
            client.alerts.active()


def test_cancelled_test_and_past_messages_publish_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    event_test = event_alert().replace(
        "<status>Actual</status>", "<status>Exercise</status>"
    )
    event_cancel = event_alert().replace(
        "<msgType>Update</msgType>", "<msgType>Cancel</msgType>"
    )
    event_past = event_alert().replace(VALID, _PAST)
    event_empty = (
        event_alert()
        .replace("<hazardConditions>", "<x>")
        .replace("</hazardConditions>", "</x>")
    )
    cap_cancel = cap_alert().replace(
        "<msgType>Update</msgType>", "<msgType>Cancel</msgType>"
    )
    cap_english = cap_alert().replace(
        "<language>zh-TW</language>", "<language>en-US</language>"
    )
    cap_past = cap_alert().replace("<severity>", "<urgency>Past</urgency><severity>")
    for event in (event_test, event_cancel, event_past, event_empty):
        with _client(monkeypatch, W_C0033_002=event) as client:
            alerts = client.alerts.active()
        assert [alert.type for alert in alerts] == [AlertType.TYPHOON]
    with _client(monkeypatch, W_C0033_002=event_test) as client:
        assert not client.alerts.active().complete
    for cap in (cap_cancel, cap_english, cap_past):
        with _client(monkeypatch, W_C0034_001=cap) as client:
            alerts = client.alerts.active()
        assert [alert.type for alert in alerts] == [AlertType.RAIN]


def test_feed_failures_are_not_reported_as_empty(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with _client(monkeypatch, W_C0033_002=500) as client:
        with pytest.raises(UpstreamError, match="W-C0033-002"):
            client.alerts.active(XINYI)
        with pytest.raises(BatchError) as raised:
            client.alerts.active([XINYI, County.HUALIEN])
        assert client.alerts.active([]) == {}
    assert tuple(raised.value.failures) == (XINYI, County.HUALIEN)

    async def run() -> None:
        monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)

        def respond(request: httpx2.Request) -> httpx2.Response:
            if request.url.path.endswith("W-C0034-001"):
                return httpx2.Response(503)
            return httpx2.Response(200, content=regional_alert().encode())

        async with httpx2.AsyncClient(transport=httpx2.MockTransport(respond)) as http:
            async with AsyncCWA("key", http_client=http, retries=0) as client:
                assert await client.alerts.active([]) == {}
                with pytest.raises(UpstreamError):
                    await client.alerts.active()
                with pytest.raises(BatchError):
                    await client.alerts.active([XINYI])

    anyio.run(run)


def test_cap_namespace_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    body = cap_alert().replace(CAP_NAMESPACE, "urn:example:other")
    with _client(monkeypatch, W_C0034_001=body) as client:
        with pytest.raises(DataValidationError, match="W-C0034-001"):
            client.alerts.active()
