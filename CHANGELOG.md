# 變更紀錄

**繁體中文** | [English](CHANGELOG.en.md)

本專案的重要變更記錄於此。格式依循 [Keep a Changelog](https://keepachangelog.com/zh-TW/1.1.0/)，版本號依循[語意化版本](https://semver.org/lang/zh-TW/)。

## [未發布]

## [0.3.2] - 2026-11-29

- 將 PyPI 套件短描述改為繁體中文。

## [0.3.1] - 2026-11-28

- 無程式碼變更。

## [0.3.0] - 2026-11-27

### 新增

- 涵蓋氣象署 API 文件列出的全部 82 個資料集。新增 `cwa.tsunamis`、`cwa.marine`（潮汐、海況）、`cwa.astronomy`（日月出沒）、`cwa.health`（熱傷害、冷傷害、溫差提醒）及 `cwa.climate`（每日氣候、雨量紀錄、氣候平均值、測站沿革、臭氧），同步與非同步用戶端皆可使用。
- `forecast.county()` 縣市 36 小時預報；`observations.rainfall()`、`uv()` 及 `staffed()`。
- `alerts.hazards()` 讀取鄉鎮層級豪大雨、低溫、高溫、強風及濃霧特報。
- `earthquakes.latest()` 及 `recent()` 新增 `language="en"`，讀取英文報告。
- `cwa.datasets` 為每個資料集提供有型別的描述物件，並新增 `WARNING_IDS`。

### 變更

- `Forecast.at()` 及 `Forecast.between()` 接受不帶時區的時間，視為臺灣時間（Asia/Taipei），不再引發 `ValueError`。帶時區的時間照常使用。

### 修正

- 觀測值 `-990`、`-998` 等儀器故障代碼視為缺測，不再當成數值。
- 每日預報的 `temperature.min`、`temperature.max` 及 `condition` 一直為 `None`。氣象署以 06:00–18:00 及 18:00–翌日 06:00 兩個 12 小時時段發布最低溫、最高溫及天氣現象，SDK 原本只接受剛好涵蓋午夜到午夜的時段。現在 `min`、`max` 取涵蓋當天的所有時段，`condition` 取白天時段。預報查詢因此一律同時讀取各縣市的三日及一週預報，`days` 在 3 以下時請求數由一個變為兩個。
- 生效中警特報的 `complete` 一直為 `False`。縣市警特報資料集 `W-C0033-001` 本來就不提供發布時間，不再因此判定為不完整。

## [0.2.0] - 2026-11-27

### 變更

- **不相容**：Polars 改為選用套件，`to_polars()` 需安裝 `cwa[polars]`。三種匯出改以 Narwhals 建立，`cwa[polars]`、`cwa[pandas]` 及 `cwa[arrow]` 可分別安裝，Narwhals 隨這些套件安裝。`to_arrow()` 及 `to_pandas()` 的字串及清單欄位改用 Arrow `string` 及 `list` 型別，原為 `large_string` 及 `large_list`，欄位值不變。
- 距離改以 GeographicLib 計算，PyProj 改為選用的加速套件 `cwa[fast]`，安裝後自動使用。兩者結果差距在奈米以內。
- **不相容**：Shapely 及其相依的 NumPy 改為選用套件 `cwa[geo]`。依座標查詢警特報、`Alert.contains()` 及 `Alert.geometry` 需安裝 `cwa[geo]`，未安裝時引發 `MissingDependencyError`；依縣市或鄉鎮篩選不受影響。新增 `Alert.polygons`，以 WGS84 座標保留發布的多邊形，取代 `Alert` 建構參數 `geometry`；`Alert.geometry` 改為由此產生的屬性。

## [0.1.1] - 2026-11-27

### 變更

- 擴充 PyPI 套件描述、關鍵字、分類及專案連結。

## [0.1.0] - 2026-11-27

### 新增

- 同步用戶端 `CWA` 與非同步用戶端 `AsyncCWA`，以及不需建立用戶端的模組函式。
- 以名稱、`County`、`Township` 或座標指定地點。
- 一至七日鄉鎮天氣預報，可匯出為 Polars、Pandas 或 Arrow 表格。
- 鄰近測站觀測值、測站清單及鄰近測站查詢。
- 依縣市、鄉鎮或座標篩選生效中的天氣警特報。
- 有感地震報告、各地震度及熱帶氣旋動態。
- 結合預報、觀測及警特報的綜合天氣查詢。
- 多個地點的批次查詢，可選擇保留部分失敗的結果。
- 以資料集編號讀取 JSON 或原始回應，以及預報資料集的型別化描述物件。
- 用戶端內的記憶體快取，以 gzip 壓縮傳輸回應。

[未發布]: https://github.com/nolantw/cwa/compare/v0.3.2...main
[0.3.2]: https://github.com/nolantw/cwa/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/nolantw/cwa/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/nolantw/cwa/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/nolantw/cwa/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/nolantw/cwa/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/nolantw/cwa/releases/tag/v0.1.0
