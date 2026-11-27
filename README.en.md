<h1 align="center">cwa</h1>

<p align="center">Python SDK for Taiwan's Central Weather Administration Open Data API.</p>

<p align="center">
<a href="https://github.com/nolantw/cwa/actions/workflows/ci.yml"><img src="https://github.com/nolantw/cwa/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
<a href="https://pypi.org/project/cwa/"><img src="https://img.shields.io/pypi/v/cwa.svg" alt="Package version"></a>
<a href="https://pypi.org/project/cwa/"><img src="https://img.shields.io/pypi/pyversions/cwa.svg" alt="Python versions"></a>
</p>

<p align="center"><a href="https://github.com/nolantw/cwa/blob/main/README.md">繁體中文</a> | <strong>English</strong></p>

## Installation

```shell
pip install cwa
```

Or with uv:

```shell
uv add cwa
```

Requires Python 3.13 or later. For Polars, Pandas and Arrow export, install `cwa[polars]`, `cwa[pandas]`, `cwa[arrow]` or `cwa[all]`.

## Usage

[Apply for an API key](https://opendata.cwa.gov.tw/user/authkey) on the CWA Open Data platform and set it as an environment variable:

```shell
export CWA_API_KEY="api-key"
```

```python
import cwa

r = cwa.weather.get("臺北市信義區")
print(r.location.full_name)  # 臺北市信義區
print(r.current.station.name)  # 信義
print(r.current.temperature)  # 22.5
print(r.tomorrow.precipitation.max_probability)  # 20
print(r.alerts.alerts)  # ()
```

## Features

* Locations by name, by constant such as `cwa.Township.TAIPEI.XINYI`, or by coordinates
* One- to seven-day township forecasts
* Nearby station observations and the station list
* Active warnings by county, township or coordinates
* Felt earthquake reports and local intensities
* Typhoon positions and forecast tracks
* Batch queries for several locations, with synchronous and asynchronous APIs
* Export to Polars, Pandas or Arrow tables
* Direct access to raw datasets

## Documentation

[Guides and API reference](https://nolantw.github.io/cwa/en/)

## Contribute

See the [contributing guide](https://github.com/nolantw/cwa/blob/main/CONTRIBUTING.en.md) and the [changelog](https://github.com/nolantw/cwa/blob/main/CHANGELOG.en.md). Report issues on [GitHub Issues](https://github.com/nolantw/cwa/issues).

Weather data comes from the [CWA Open Data platform](https://opendata.cwa.gov.tw/). cwa is an unofficial SDK and is not affiliated with the Central Weather Administration.

---

<p align="center"><i>cwa is <a href="https://github.com/nolantw/cwa/blob/main/LICENSE">MIT licensed</a> code.</i></p>
