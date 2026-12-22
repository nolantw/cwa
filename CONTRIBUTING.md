# 參與貢獻

**繁體中文** | [English](CONTRIBUTING.en.md)

問題回報、提問及功能建議請至 [GitHub Issues](https://github.com/nolantw/cwa/issues)，修改提案請開 [Pull Request](https://github.com/nolantw/cwa/pulls)。範圍明確的修正可直接送 pull request，不必先開 issue。

> [!WARNING]
> 請勿在 issue、pull request 或測試資料中放入 API 授權碼或其他私密資料。

## 回報問題

請提供：

- cwa 版本、Python 版本及作業系統
- 可重現問題的最短程式碼
- 實際結果與預期結果，以及完整的錯誤訊息

如問題與特定資料集有關，請附上資料集編號（例如 `F-D0047-061`）及查詢時間。

## 開發環境

需要：

- [uv](https://docs.astral.sh/uv/)
- [Bun](https://bun.sh/) 1.4
- Node.js 24（建置文件網站時使用）

```shell
git clone https://github.com/nolantw/cwa.git
cd cwa
uv sync --locked --all-extras
bun install --frozen-lockfile
```

`bun install` 會安裝 Git hooks：提交前執行 Ruff、型別檢查及測試，並以 commitlint 檢查 commit 訊息。

## 檢查

以下指令與 CI 相同：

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

格式化請執行 `uv run ruff format .`，檢查修改後再提交。

### 測試

一般 CI 會在 Linux 上測試所有支援的 Python 版本，並在 Windows 上測試 Python 3.13。發布版本時，Linux、macOS 及 Windows 都會驗證所有支援的 Python 版本。

`pytest` 預設只執行離線測試，測試期間無法連線至外部網路。CI 要求離線測試的行覆蓋率至少 95%、分支覆蓋率至少 90%：

```shell
uv run --locked pytest --cov --cov-report=json:coverage.json
uv run --locked python scripts/check_coverage.py coverage.json --lines 95 --branches 90
```

連線至中央氣象署 API 的測試標記為 `live`，需要授權碼，不在 CI 中執行：

```shell
CWA_API_KEY="授權碼" uv run --locked pytest -m live
```

新功能及錯誤修正請附上測試，並以固定的時間及資料夾具確保離線測試結果一致。

## 文件

文件網站位於 `docs/`，以繁體中文為主要語言、英文為次要語言。每個頁面都有兩個獨立版本：`*.mdx` 為繁體中文，`*.en.mdx` 為英文。修改其中一個語言時，請同步更新另一個語言。

API 參考由原始碼中的英文 docstring 產生，繁體中文說明記錄於 `docs/reference-translations.json`。新增或修改公開 API 時，請同時更新對應的中文說明。

```shell
bun run --cwd docs check
bun run --cwd docs build
bun run --cwd docs dev
```

## Commit 與 Pull Request

- Commit 訊息遵循 [Conventional Commits](https://www.conventionalcommits.org/)，例如 `fix: keep forecasts with lower-bound wind speeds`。
- 每個 commit 只包含一項完整的修改，連同所需的測試及文件，且單獨套用時所有檢查都能通過。
- Pull request 須通過 CI，並經維護者審查後合併。說明中請寫明修改內容、驗證方式，以及對文件或相容性的影響。
