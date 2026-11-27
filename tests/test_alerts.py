import sys
from datetime import datetime
from typing import assert_type

import anyio
import httpx2
import pytest

from cwa import (
    CWA,
    AlertSet,
    AlertType,
    AsyncCWA,
    Coordinates,
    County,
    DataValidationError,
    Match,
    MissingDependencyError,
    Township,
)

ALERT_AS_OF = datetime.fromisoformat("2026-11-28T04:00:00+08:00")
CWA_NAMESPACE = "urn:cwa:gov:tw:cwacommon:0.1"
CAP_NAMESPACE = "urn:oasis:names:tc:emergency:cap:1.2"
META = """
<identifier>example</identifier><status>Actual</status>
<sent>2026-11-28T03:00:00+08:00</sent><msgType>Update</msgType>
"""
VALID = """
<validTime><startTime>2026-11-28T03:00:00+08:00</startTime>
<endTime>2026-11-28T05:00:00+08:00</endTime></validTime>
"""


def regional_alert() -> str:
    return (
        f'<cwaopendata xmlns="{CWA_NAMESPACE}">{META}<dataset>'
        + "".join(
            f"<location><locationName>{county.label}</locationName><geocode>{county.code}</geocode></location>"
            for county in County
        )
        + "</dataset></cwaopendata>"
    )


def event_alert() -> str:
    return f"""
    <cwaopendata xmlns="{CWA_NAMESPACE}">{META}<dataset>
      <datasetInfo><datasetDescription>豪雨特報</datasetDescription>
      <issueTime>2026-11-28T03:00:00+08:00</issueTime>{VALID}</datasetInfo>
      <contents><content><contentText>沿海可能有短延時強降雨。</contentText></content></contents>
      <hazardConditions><hazards><hazard><info>
        <phenomena>豪雨</phenomena><significance>特報</significance>
        <affectedAreas><location><locationName>臺北市</locationName></location></affectedAreas>
      </info></hazard></hazards></hazardConditions>
    </dataset></cwaopendata>
    """


def cap_alert(*, polygon: str = "25,121 25,122 26,122 26,121 25,121") -> str:
    return f"""
    <alert xmlns="{CAP_NAMESPACE}">{META}
    <info><language>zh-TW</language><event>颱風</event><severity>Severe</severity>
    <onset>2026-11-28T03:00:00+08:00</onset><expires>2026-11-28T05:00:00+08:00</expires>
    <area><areaDesc>臺北市</areaDesc><polygon>{polygon}</polygon></area></info>
    </alert>
    """


def alert_response(request: httpx2.Request) -> httpx2.Response:
    body = {
        "W-C0033-001": regional_alert(),
        "W-C0033-002": event_alert(),
        "W-C0034-001": cap_alert(),
    }[request.url.path.rsplit("/", 1)[1]]
    assert request.url.params["format"] == "XML"
    return httpx2.Response(200, content=body.encode())


def test_active_warnings_spatial_certainty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)
    with (
        httpx2.Client(transport=httpx2.MockTransport(alert_response)) as http,
        CWA("example", http_client=http) as client,
    ):
        result = assert_type(client.alerts.active(), AlertSet)
        assert result.complete
        rain, cyclone = result
        assert rain.type is AlertType.RAIN
        assert rain.text == "沿海可能有短延時強降雨。"
        assert rain.affects(County.TAIPEI) is Match.YES
        assert rain.affects(Township.TAIPEI.XINYI) is Match.UNKNOWN
        assert rain.affects(County.KAOHSIUNG) is Match.NO
        assert cyclone.polygons[0][0] == Coordinates(latitude=25, longitude=121)
        batch = client.alerts.active([County.KAOHSIUNG, "臺北市信義區", "臺北市信義區"])
        assert tuple(batch) == (County.KAOHSIUNG, Township.TAIPEI.XINYI)
        assert not batch[County.KAOHSIUNG]
        assert len(batch[Township.TAIPEI.XINYI]) == 2


def test_coordinates_match_published_polygons(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("shapely")
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)
    point = Coordinates(latitude=25, longitude=121)
    with (
        httpx2.Client(transport=httpx2.MockTransport(alert_response)) as http,
        CWA("example", http_client=http) as client,
    ):
        rain, cyclone = client.alerts.active()
        assert rain.contains(point) is Match.UNKNOWN
        assert cyclone.contains(point) is Match.YES
        assert cyclone.contains(Coordinates(latitude=24, longitude=121)) is Match.NO
        assert len(cyclone.geometry) == 1
        assert len(client.alerts.active(point)) == 2


def test_self_intersecting_polygon_is_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("shapely")
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)
    bowtie = "25,121 26,122 25,122 26,121 25,121"

    def respond(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("W-C0034-001"):
            return httpx2.Response(200, content=cap_alert(polygon=bowtie).encode())
        return alert_response(request)

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        (cyclone,) = client.alerts.active(alert_type=AlertType.TYPHOON)
    assert len(cyclone.polygons) == 1
    assert cyclone.geometry == ()
    assert cyclone.contains(Coordinates(latitude=20, longitude=121)) is Match.UNKNOWN


def test_coordinates_need_shapely(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)
    monkeypatch.setitem(sys.modules, "shapely", None)
    with (
        httpx2.Client(transport=httpx2.MockTransport(alert_response)) as http,
        CWA("example", http_client=http) as client,
    ):
        (_, cyclone) = client.alerts.active(County.TAIPEI)
        assert cyclone.affects(County.TAIPEI) is Match.YES
        assert cyclone.polygons
        with pytest.raises(MissingDependencyError, match=r"cwa\[geo\]"):
            cyclone.geometry  # noqa: B018
        with pytest.raises(MissingDependencyError, match=r"cwa\[geo\]"):
            client.alerts.active(Coordinates(latitude=25, longitude=121))


def test_xml_with_doctype_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)

    def respond(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("W-C0033-002"):
            return httpx2.Response(
                200, content=b"<!DOCTYPE cwaopendata []><cwaopendata/>"
            )
        return alert_response(request)

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
        pytest.raises(DataValidationError, match="W-C0033-002"),
    ):
        client.alerts.active()


def test_async_invalid_geometry_is_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("shapely")
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)

    def respond(request: httpx2.Request) -> httpx2.Response:
        if request.url.path.endswith("W-C0034-001"):
            return httpx2.Response(200, content=cap_alert(polygon="bad").encode())
        return alert_response(request)

    async def run() -> None:
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(respond)) as http:
            async with AsyncCWA("example", http_client=http) as client:
                result = await client.alerts.active(alert_type=AlertType.TYPHOON)
        (warning,) = result
        assert warning.contains(Coordinates(latitude=0, longitude=0)) is Match.UNKNOWN

    anyio.run(run)


def test_stale_regional_coverage_cannot_confirm_absence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "cwa._time.now",
        lambda: datetime.fromisoformat("2026-11-30T04:00:00+08:00"),
    )
    with (
        httpx2.Client(transport=httpx2.MockTransport(alert_response)) as http,
        CWA("example", http_client=http) as client,
    ):
        result = client.alerts.active(County.KAOHSIUNG)
    assert not result
    assert not result.complete
    assert any(source.stale for source in result.sources)


def test_datastore_warning_responses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("cwa._time.now", lambda: ALERT_AS_OF)

    def respond(request: httpx2.Request) -> httpx2.Response:
        identifier = request.url.path.rsplit("/", 1)[1]
        if identifier == "W-C0033-001":
            records = regional_alert().split("<dataset>", 1)[1].split("</dataset>")[0]
        elif identifier == "W-C0033-002":
            event = event_alert().split("<dataset>", 1)[1].split("</dataset>")[0]
            records = f"<record>{event}</record>"
        else:
            records = cap_alert().split("<info>", 1)[1].split("</info>")[0]
            records = f"<info>{records}</info>"
        body = f"<dataset><success>true</success><records>{records}</records></dataset>"
        return httpx2.Response(200, content=body.encode())

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        warnings = client.alerts.active(County.TAIPEI)

    rain, typhoon = warnings
    assert not warnings.complete
    assert rain.text == "沿海可能有短延時強降雨。"
    assert rain.issued_at == ALERT_AS_OF.replace(hour=3)
    assert typhoon.identifier is None
    assert typhoon.status is None
    assert typhoon.issued_at is None
    assert typhoon.affects(County.TAIPEI) is Match.YES
