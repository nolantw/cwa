# 貢獻

**繁體中文** | [English](CONTRIBUTING.en.md)

## 檢查

```shell
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked pyright
uv run --locked mypy src/cwa
uv run --locked pyrefly check
uv run --locked ty check
uv run --locked pytest
bun run --cwd docs check
bun run --cwd docs build
```
