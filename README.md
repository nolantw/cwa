<h1 align="center">cwa</h1>

<p align="center">中央氣象署開放資料 API 的 Python SDK。</p>

<p align="center">
<a href="https://github.com/nolantw/cwa/actions/workflows/ci.yml"><img src="https://github.com/nolantw/cwa/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
<a href="https://pypi.org/project/cwa/"><img src="https://img.shields.io/pypi/v/cwa.svg" alt="套件版本"></a>
<a href="https://pypi.org/project/cwa/"><img src="https://img.shields.io/pypi/pyversions/cwa.svg" alt="Python 版本"></a>
</p>

<p align="center"><strong>繁體中文</strong> | <a href="https://github.com/nolantw/cwa/blob/main/README.en.md">English</a></p>

## 安裝

```shell
pip install cwa
```

或使用 uv：

```shell
uv add cwa
```

需要 Python 3.13 以上版本。Polars、Pandas 及 Arrow 匯出請安裝 `cwa[polars]`、`cwa[pandas]`、`cwa[arrow]` 或 `cwa[all]`。

## 使用

至中央氣象署開放資料平臺[申請授權碼](https://opendata.cwa.gov.tw/user/authkey)，並設定為環境變數：

```shell
export CWA_API_KEY="授權碼"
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

## 功能

* 依地名、`cwa.Township.TAIPEI.XINYI` 或經緯度指定地點
* 一至七日鄉鎮天氣預報
* 鄰近測站觀測值、測站清單
* 依縣市、鄉鎮或座標篩選生效中的警特報
* 有感地震報告及各地震度
* 颱風動態及預測路徑
* 多個地點批次查詢，提供同步與非同步 API
* 匯出為 Polars、Pandas 或 Arrow 表格
* 原始資料集讀取

## 文件

[使用說明及 API 參考](https://nolantw.github.io/cwa/)

## 貢獻

請見[貢獻指南](https://github.com/nolantw/cwa/blob/main/CONTRIBUTING.md)及[變更紀錄](https://github.com/nolantw/cwa/blob/main/CHANGELOG.md)。問題回報請至 [GitHub Issues](https://github.com/nolantw/cwa/issues)。

氣象資料來自[中央氣象署開放資料平臺](https://opendata.cwa.gov.tw/)。cwa 為非官方套件，與中央氣象署無關。

---

<p align="center"><i>cwa 以 <a href="https://github.com/nolantw/cwa/blob/main/LICENSE">MIT 授權</a>釋出。</i></p>
