# Contributing

[繁體中文](CONTRIBUTING.md) | **English**

Report bugs, ask questions and suggest features in [GitHub Issues](https://github.com/nolantw/cwa/issues). Propose changes with a [pull request](https://github.com/nolantw/cwa/pulls). A focused fix can go straight to a pull request without an issue first.

> [!WARNING]
> Never include an API key or other private data in an issue, a pull request or test data.

## Reporting bugs

Include:

- The cwa version, Python version and operating system
- The shortest code that reproduces the problem
- What happened, what you expected, and the full error message

If the problem involves a specific dataset, include its ID (for example `F-D0047-061`) and the time of the query.

## Development setup

Requirements:

- [uv](https://docs.astral.sh/uv/)
- [Bun](https://bun.sh/) 1.4
- Node.js 24, for building the documentation site

```shell
git clone https://github.com/nolantw/cwa.git
cd cwa
uv sync --locked --all-extras
bun install --frozen-lockfile
```

`bun install` installs the Git hooks. Before each commit they run Ruff, the type checkers and the tests, and commitlint checks the commit message.

## Checks

These are the commands CI runs:

```shell
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked pyright
uv run --locked mypy src/cwa
uv run --locked pyrefly check
uv run --locked ty check
uv run --locked python scripts/check_consumer_types.py
uv run --locked python scripts/check_install_size.py base --platform x86_64-manylinux_2_28 --max-base-mib 25
uv run --locked pytest
uv build
```

To format code, run `uv run ruff format .` and review the changes before committing.

### Tests

Regular CI tests every supported Python version on Linux and Python 3.13 on Windows. Releases test every supported Python version on Linux, macOS, and Windows.

`pytest` runs only the offline tests by default, and they cannot reach external networks. CI requires at least 95% line coverage and 90% branch coverage from the offline tests:

```shell
uv run --locked pytest --cov --cov-report=json:coverage.json
uv run --locked python scripts/check_coverage.py coverage.json --lines 95 --branches 90
```

Tests that call the CWA API are marked `live`. They need an API key and do not run in CI:

```shell
CWA_API_KEY="your_api_key" uv run --locked pytest -m live
```

Add tests with new features and bug fixes, using a fixed clock and fixtures so offline results stay deterministic.

## Documentation

The documentation site lives in `docs/`. Traditional Chinese is the primary language and English the secondary one. Every page has two separate editions: `*.mdx` in Traditional Chinese and `*.en.mdx` in English. When you change one, update the other.

The API reference is generated from the English docstrings in the source. Its Traditional Chinese descriptions are kept in `docs/reference-translations.json`; update them when you add or change a public API.

```shell
bun run --cwd docs check
bun run --cwd docs build
bun run --cwd docs dev
```

## Commits and pull requests

- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/), for example `fix: keep forecasts with lower-bound wind speeds`.
- Each commit contains one complete change with its tests and documentation, and all checks pass when it is applied on its own.
- Pull requests must pass CI and are merged after review by a maintainer. Describe the change, how you verified it, and any effect on documentation or compatibility.
