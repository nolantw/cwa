<h1 align="center">cwa</h1>

<p align="center">A Python SDK for Taiwan's Central Weather Administration Open Data API.</p>

<p align="center">
<a href="https://github.com/nolantw/cwa/actions/workflows/ci.yml"><img src="https://github.com/nolantw/cwa/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
<a href="https://pypi.org/project/cwa/"><img src="https://img.shields.io/pypi/v/cwa.svg" alt="Package version"></a>
<a href="https://pypi.org/project/cwa/"><img src="https://img.shields.io/pypi/pyversions/cwa.svg" alt="Python versions"></a>
</p>

<p align="center"><a href="https://github.com/nolantw/cwa/blob/main/README.md">繁體中文</a> | <strong>English</strong></p>

Give it a place name and get the township forecast, the latest reading from a nearby station and the active weather warnings. cwa calls the CWA API, validates the responses and returns typed Python objects, so you never parse the JSON or XML yourself.

## Installation

Requires Python 3.13 or later.

```shell
pip install cwa
```

With uv, run `uv add cwa`. Table export, coordinate matching and other optional features need extra packages; see [Optional features](https://nolantw.github.io/cwa/en/#optional-features).

## API key

[Apply for an API key](https://opendata.cwa.gov.tw/user/authkey) on the CWA Open Data platform and set it as the `CWA_API_KEY` environment variable:

```shell
# macOS, Linux
export CWA_API_KEY="api-key"
```

```powershell
# Windows PowerShell
$env:CWA_API_KEY = "api-key"
```

## Example

```python
import cwa

weather = cwa.weather.get("臺北市信義區")

if weather.current:  # None when no nearby station qualifies
    print(weather.current.station.name, weather.current.temperature)  # 信義 22.5
if weather.tomorrow:
    print(weather.tomorrow.precipitation.max_probability)  # 20
for alert in weather.alerts:
    print(alert.title)
```

## Features

| Feature | What it does |
| --- | --- |
| [Weather](https://nolantw.github.io/cwa/en/guides/weather) | Forecast, current conditions and warnings in one call |
| [Forecasts](https://nolantw.github.io/cwa/en/guides/forecast) | One- to seven-day township forecasts, by date or by time |
| [Observations and stations](https://nolantw.github.io/cwa/en/guides/observations) | Latest readings from nearby stations, and the station list |
| [Warnings](https://nolantw.github.io/cwa/en/guides/alerts) | Active warnings by county, township or coordinates |
| [Earthquakes](https://nolantw.github.io/cwa/en/guides/earthquakes) | Felt earthquake reports, local intensities and epicentral distances |
| [Typhoons](https://nolantw.github.io/cwa/en/guides/typhoons) | Typhoon positions and forecast tracks |
| [Tsunamis](https://nolantw.github.io/cwa/en/guides/tsunamis) | Tsunami reports, warnings and cancellations |
| [Marine](https://nolantw.github.io/cwa/en/guides/marine) | One-month tide forecasts, buoy and tide station observations |
| [Astronomy](https://nolantw.github.io/cwa/en/guides/astronomy) | Sunrise, sunset, moonrise and moonset |
| [Health weather](https://nolantw.github.io/cwa/en/guides/health) | Heat injury, cold injury and temperature difference indices |
| [Climate](https://nolantw.github.io/cwa/en/guides/climate) | Daily climate, rainfall records, normals, station history, ozone |
| [Batch queries and export](https://nolantw.github.io/cwa/en/advanced/batch) | Many locations in one call, exported to Polars, Pandas or Arrow |
| [Clients and caching](https://nolantw.github.io/cwa/en/advanced/clients) | Connection reuse, async queries and in-memory caching |
| [Raw datasets](https://nolantw.github.io/cwa/en/advanced/datasets) | Any dataset by ID, including ones the SDK does not wrap yet |

See the [documentation](https://nolantw.github.io/cwa/en/) for details.

## Contributing

See the [contributing guide](https://github.com/nolantw/cwa/blob/main/CONTRIBUTING.en.md) and the [changelog](https://github.com/nolantw/cwa/blob/main/CHANGELOG.en.md). Report problems on [GitHub Issues](https://github.com/nolantw/cwa/issues).

Weather data comes from the [CWA Open Data platform](https://opendata.cwa.gov.tw/). cwa is unofficial and not affiliated with the CWA.

---

<p align="center"><i>cwa is released under the <a href="https://github.com/nolantw/cwa/blob/main/LICENSE">MIT License</a>.</i></p>
