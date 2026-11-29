# Changelog

[繁體中文](CHANGELOG.md) | **English**

Notable changes to this project are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.3.2] - 2026-11-29

- Update the PyPI package summary to Traditional Chinese.

## [0.3.1] - 2026-11-28

- No code changes.

## [0.3.0] - 2026-11-27

### Added

- Cover all 82 datasets in the CWA API documentation. New `cwa.tsunamis`, `cwa.marine` (tides, sea conditions), `cwa.astronomy` (sun and moon times), `cwa.health` (heat injury, cold injury, temperature difference) and `cwa.climate` (daily climate, rainfall records, normals, station history, ozone), on both sync and async clients.
- `forecast.county()` for 36-hour county forecasts; `observations.rainfall()`, `uv()` and `staffed()`.
- `alerts.hazards()` reads township-level rain, cold, heat, wind and fog warnings.
- `earthquakes.latest()` and `recent()` accept `language="en"` for English reports.
- `cwa.datasets` has a typed descriptor for every dataset, plus `WARNING_IDS`.

### Changed

- `Forecast.at()` and `Forecast.between()` accept naive datetimes and treat them as Taiwan time (Asia/Taipei) instead of raising `ValueError`. Timezone-aware datetimes work as before.

### Fixed

- Instrument fault codes such as `-990` and `-998` in observations are treated as missing instead of as values.
- Daily forecast `temperature.min`, `temperature.max` and `condition` were always `None`. The CWA publishes lows, highs and the weather condition for 12-hour periods, 06:00–18:00 and 18:00–06:00, but the SDK accepted only periods covering exactly midnight to midnight. `min` and `max` now combine every period covering the date, and `condition` uses the daytime period. Forecast queries therefore always read both the three-day and one-week forecast for each county, so `days` of 3 or less now makes two requests instead of one.
- `complete` on active warnings was always `False`. The county warning dataset, `W-C0033-001`, never carries an issue time, and that no longer marks it incomplete.

## [0.2.0] - 2026-11-27

### Changed

- **Breaking:** Polars is now optional; `to_polars()` needs `cwa[polars]`. All three exports are built with Narwhals, which comes with `cwa[polars]`, `cwa[pandas]` and `cwa[arrow]`; each installs independently. String and list columns from `to_arrow()` and `to_pandas()` now use the Arrow `string` and `list` types instead of `large_string` and `large_list`; values are unchanged.
- Distances are computed with GeographicLib; PyProj is an optional accelerator, `cwa[fast]`, used automatically when installed. The two agree to within nanometres.
- **Breaking:** Shapely, and the NumPy it depends on, moved to the optional `cwa[geo]`. Warning queries by coordinates, `Alert.contains()` and `Alert.geometry` need it and raise `MissingDependencyError` without it; filtering by county or township is unaffected. The new `Alert.polygons` keeps the published polygons as WGS84 coordinates and replaces the `geometry` constructor argument of `Alert`; `Alert.geometry` is now a property derived from it.

## [0.1.1] - 2026-11-27

### Changed

- Expanded PyPI package description, keywords, classifiers and project URLs.

## [0.1.0] - 2026-11-27

### Added

- `CWA` and `AsyncCWA` clients, and module functions that need no client.
- Locations given by name, `County`, `Township` or coordinates.
- One- to seven-day township forecasts, exportable to Polars, Pandas or Arrow.
- Nearby station observations, the station catalog and nearest-station lookup.
- Active weather warnings filtered by county, township or coordinates.
- Felt earthquake reports with reported intensities, and tropical cyclone bulletins.
- Weather snapshots combining forecasts, observations and warnings.
- Batch queries for several locations, optionally keeping partial results.
- Dataset access by ID as JSON or raw bytes, and typed forecast dataset descriptors.
- An in-memory cache per client, with gzip-compressed transfers.

[Unreleased]: https://github.com/nolantw/cwa/compare/v0.3.2...main
[0.3.2]: https://github.com/nolantw/cwa/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/nolantw/cwa/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/nolantw/cwa/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/nolantw/cwa/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/nolantw/cwa/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/nolantw/cwa/releases/tag/v0.1.0
