# HiBiKi AI — 響（Hibiki-Remote）Windows 客戶端說明

本目錄包含 **HiBiKi AI（響 / Hibiki-Remote）** 的 Windows 10 / 11 x64 桌面應用程式原始碼、單元測試與打包腳本。

- **專案首頁與最新版本**：[github.com/rayriderdev/hibiki-remote](https://github.com/rayriderdev/hibiki-remote)
- **免安裝可攜版下載**：[Releases](https://github.com/rayriderdev/hibiki-remote/releases)
- **線上四語圖解說明書**：[rayriderdev.github.io/hibiki-remote](https://rayriderdev.github.io/hibiki-remote/)

## 從原始碼執行

需求：**Windows 10 / 11 x64**、**Python 3.12+**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH = "src"
python -m hibiki
```

> 備註：`requirements.txt` 已納入 `websockets` 以支援 Google Gemini Live（`gemini-transcribe-live-1`）WebSocket 即時串流轉錄。

## 執行核心自動化測試

```powershell
$env:PYTHONPATH = "src"
$env:QT_QPA_PLATFORM = "offscreen"
$env:QT_QUICK_BACKEND = "software"
$env:MOTEDECK_DISABLE_LIVE_INPUT = "1"
.\.venv\Scripts\python.exe -m unittest tests.test_gemini_live_asr tests.test_chromecast_voice_host tests.test_chromecast_g9n9n_protocol tests.test_product_identity tests.test_application_update tests.test_taiwan_localization tests.test_privacy_contract -v
```

## 授權與上游歸屬

本目錄程式碼依 **`GPL-3.0-only`** 授權釋出，上游來源與修改聲明請見 [`ATTRIBUTION.md`](./ATTRIBUTION.md) 與根目錄 [`LICENSE.md`](../../../LICENSE.md)。
