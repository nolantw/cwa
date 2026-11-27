# Changelog

[繁體中文](CHANGELOG.md) | **English**

Notable changes to this project are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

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

[Unreleased]: https://github.com/nolantw/cwa/compare/v0.1.1...main
[0.1.1]: https://github.com/nolantw/cwa/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/nolantw/cwa/releases/tag/v0.1.0
