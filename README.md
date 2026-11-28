<h1 align="center">cwa</h1>

<p align="center">中央氣象署開放資料 API 的 Python SDK。</p>

<p align="center">
<a href="https://github.com/nolantw/cwa/actions/workflows/ci.yml"><img src="https://github.com/nolantw/cwa/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
<a href="https://pypi.org/project/cwa/"><img src="https://img.shields.io/pypi/v/cwa.svg" alt="套件版本"></a>
<a href="https://pypi.org/project/cwa/"><img src="https://img.shields.io/pypi/pyversions/cwa.svg" alt="Python 版本"></a>
</p>

<p align="center"><strong>繁體中文</strong> | <a href="https://github.com/nolantw/cwa/blob/main/README.en.md">English</a></p>

cwa 是查詢中央氣象署開放資料的 Python 套件，提供同步與非同步 API。可依地名查詢鄉鎮天氣預報、鄰近測站觀測值及天氣警特報，另可查詢地震與颱風資料。

## 安裝

需要 Python 3.13 以上版本。

```shell
pip install cwa
```

安裝所有選用功能：`pip install "cwa[all]"`。

## 設定授權碼

至中央氣象署開放資料平臺[申請授權碼](https://opendata.cwa.gov.tw/user/authkey)，並設為環境變數 `CWA_API_KEY`：

```shell
# macOS、Linux
export CWA_API_KEY="授權碼"
```

```powershell
# Windows PowerShell
$env:CWA_API_KEY = "授權碼"
```

## 範例

```python
import cwa

w = cwa.weather.get("臺北市信義區")

if w.current is not None:
    print(w.current.station.name, w.current.temperature)  # 信義 22.5
if w.tomorrow is not None:
    print(w.tomorrow.temperature.min, w.tomorrow.temperature.max)
    if w.tomorrow.condition is not None:
        print(w.tomorrow.condition.description)
    print(w.tomorrow.precipitation.max_probability)  # 20
for alert in w.alerts:
    print(alert.title)
```

## 功能

| 功能 | 說明 |
| --- | --- |
| [綜合天氣](https://nolantw.github.io/cwa/guides/weather) | 一次取得預報、目前天氣及警特報 |
| [預報](https://nolantw.github.io/cwa/guides/forecast) | 一至七日鄉鎮預報，可依日期或時刻查詢 |
| [觀測值及測站](https://nolantw.github.io/cwa/guides/observations) | 鄰近測站的即時觀測值、測站清單 |
| [警特報](https://nolantw.github.io/cwa/guides/alerts) | 依縣市、鄉鎮或座標篩選生效中的警特報 |
| [地震](https://nolantw.github.io/cwa/guides/earthquakes) | 有感地震報告、各地震度、震央距離 |
| [颱風](https://nolantw.github.io/cwa/guides/typhoons) | 颱風位置及預測路徑 |
| [海嘯](https://nolantw.github.io/cwa/guides/tsunamis) | 海嘯報告、警報與解除通報 |
| [海象](https://nolantw.github.io/cwa/guides/marine) | 一個月潮汐預報、浮標與潮位站觀測 |
| [天文](https://nolantw.github.io/cwa/guides/astronomy) | 日出日沒、月出月沒 |
| [健康氣象](https://nolantw.github.io/cwa/guides/health) | 熱傷害、冷傷害與溫差提醒指數 |
| [氣候](https://nolantw.github.io/cwa/guides/climate) | 每日氣候、雨量紀錄、氣候平均值、測站沿革、臭氧 |
| [批次查詢與匯出](https://nolantw.github.io/cwa/advanced/batch) | 一次查詢多個地點，匯出為 Polars、Pandas 或 Arrow 表格 |
| [原始資料集](https://nolantw.github.io/cwa/advanced/datasets) | 以資料集編號讀取 SDK 尚未包裝的資料 |

## 文件

[文件網站](https://nolantw.github.io/cwa/)

## 貢獻

請見[貢獻指南](https://github.com/nolantw/cwa/blob/main/CONTRIBUTING.md)及[變更紀錄](https://github.com/nolantw/cwa/blob/main/CHANGELOG.md)。問題回報請至 [GitHub Issues](https://github.com/nolantw/cwa/issues)。

氣象資料來自[中央氣象署開放資料平臺](https://opendata.cwa.gov.tw/)。cwa 為非官方套件，與中央氣象署無關。

---

<p align="center"><i>cwa 以 <a href="https://github.com/nolantw/cwa/blob/main/LICENSE">MIT 授權</a>釋出。</i></p>
