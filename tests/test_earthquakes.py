from datetime import datetime

import anyio
import httpx2
import pytest

from cwa import CWA, AsyncCWA, Coordinates, County, IntensityLevel, Township, datasets


def _report(
    identifier: int, origin: str, *, published: str | None = None
) -> dict[str, datasets.JsonValue]:
    return {
        "EarthquakeNo": identifier,
        "ReportType": "地震報告",
        "IssueTime": published,
        "EarthquakeInfo": {
            "OriginTime": origin,
            "FocalDepth": 15.2,
            "Epicenter": {
                "Location": "臺北市政府東北方",
                "EpicenterLatitude": 25.034,
                "EpicenterLongitude": 121.5645,
            },
            "EarthquakeMagnitude": {"MagnitudeType": "ML", "MagnitudeValue": 4.5},
        },
        "Intensity": {
            "ShakingArea": [
                {
                    "AreaDesc": "臺北市地區",
                    "CountyName": "臺北市",
                    "AreaIntensity": "5 弱",
                    "EqStation": [
                        {
                            "StationID": "X01",
                            "StationName": "臺北",
                            "SeismicIntensity": "5強",
                        }
                    ],
                }
            ]
        },
    }


def earthquake_response(request: httpx2.Request) -> httpx2.Response:
    if request.url.path.endswith("E-A0015-001"):
        return httpx2.Response(
            200,
            json={
                "success": "true",
                "records": {
                    "Earthquake": [
                        _report(115071, "2026-11-27T06:00:00+08:00"),
                    ]
                },
            },
        )
    assert request.url.path.endswith("E-A0016-001")
    return httpx2.Response(
        200,
        json={
            "success": "true",
            "records": {
                "Earthquake": [
                    _report(115000, "2026-11-27T07:21:00+08:00"),
                    _report(115000, "2026-11-27T07:22:00+08:00"),
                    _report(
                        115000,
                        "2026-11-27T07:22:00+08:00",
                        published="2026-11-27T07:25:00+08:00",
                    ),
                ]
            },
        },
    )


def test_recent_reports_use_occurrence_and_keep_exact_intensity_scope() -> None:
    with (
        httpx2.Client(transport=httpx2.MockTransport(earthquake_response)) as http,
        CWA("example", http_client=http) as client,
    ):
        reports = client.earthquakes.recent()
        assert [report.number for report in reports] == [None, None, "115071"]
        recent = reports[0]
        assert recent.published_at == datetime.fromisoformat(
            "2026-11-27T07:25:00+08:00"
        )
        assert recent.magnitude == 4.5
        assert recent.magnitude_scale == "ML"
        assert recent.depth_km == 15.2
        assert recent.maximum_intensity == IntensityLevel.FIVE_STRONG
        assert recent.intensity_at("台北市") == IntensityLevel.FIVE_WEAK
        town = Township.TAIPEI.XINYI
        assert dict(recent.intensity_at([County.TAIPEI, town])) == {
            County.TAIPEI: IntensityLevel.FIVE_WEAK,
            town: None,
        }
        center = Coordinates(latitude=25.034, longitude=121.5645)
        assert recent.distance_to(center) == 0
        distances = recent.distance_to([center, town, "臺北市信義區"])
        assert tuple(distances) == (center, town)
        assert distances[town] > 0
        with pytest.raises(ValueError, match="positive integer"):
            client.earthquakes.recent(limit=0)


def test_async_latest_on_empty_feeds() -> None:
    async def call() -> None:
        async with httpx2.AsyncClient(
            transport=httpx2.MockTransport(
                lambda _: httpx2.Response(
                    200, json={"success": "true", "records": {"Earthquake": []}}
                )
            )
        ) as http:
            async with AsyncCWA("example", http_client=http) as client:
                assert await client.earthquakes.latest() is None

    anyio.run(call)


def test_township_intensities_and_unresolved_areas() -> None:
    report = _report(115072, "2026-11-27T06:30:00+08:00")
    report["Intensity"] = {
        "ShakingArea": [
            {
                "AreaDesc": "高雄市",
                "CountyName": "高雄市",
                "TownName": "左營區",
                "AreaIntensity": "4級",
            },
            {
                "AreaDesc": "高雄市",
                "CountyName": "高雄市",
                "TownName": "不存在區",
                "AreaIntensity": "3級",
            },
            {"AreaDesc": "外海", "CountyName": "外海", "AreaIntensity": "2級"},
            {"AreaDesc": "不明", "AreaIntensity": "1級"},
        ]
    }
    quiet = _report(115073, "2026-11-27T06:20:00+08:00")
    del quiet["Intensity"]
    body: datasets.JsonValue = {
        "success": "true",
        "records": {"Earthquake": [report, quiet]},
    }
    empty: datasets.JsonValue = {"success": "true", "records": {"Earthquake": []}}

    def respond(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            200, json=body if request.url.path.endswith("E-A0015-001") else empty
        )

    with (
        httpx2.Client(transport=httpx2.MockTransport(respond)) as http,
        CWA("example", http_client=http) as client,
    ):
        latest, earlier = client.earthquakes.recent()
    assert latest.intensity_at(Township.KAOHSIUNG.ZUOYING) == IntensityLevel.FOUR
    assert latest.intensity_at(County.KAOHSIUNG) is None
    assert latest.intensity_at("高雄市左營區") == IntensityLevel.FOUR
    unresolved = [item for item in latest.intensities if item.county is None]
    assert [item.label for item in unresolved] == ["3級", "2級", "1級"]
    assert all(item.township is None for item in unresolved)
    assert latest.maximum_intensity == IntensityLevel.FOUR
    assert earlier.intensities == ()
    assert earlier.maximum_intensity is None
