<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI 響 Logo">
</p>

<h1 align="center">HiBiKi AI — 響（Hibiki-Remote）</h1>

<p align="center">
  <strong>把藍牙電視遙控器變成 Windows 的單手 AI 語音輸入、即時翻譯、電視大字字幕與快捷控制器（v0.1.4）</strong>
</p>

<p align="center">
  <strong>繁體中文</strong> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <a href="./README.en.md">English</a> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E7%B7%9A%E4%B8%8A%E8%AA%AA%E6%98%8E%E6%9B%B8-GitHub%20Pages-A855F7?style=flat-square" alt="線上說明書"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.4-6D28D9?style=flat-square" alt="Version v0.1.4"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="四語介面">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI（響 / Hibiki-Remote）** 是一款專為 Windows 10 / 11 設計的藍牙遙控器操控與 AI 語音打字桌面工具，基於開源專案 [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) 深度改造並針對台灣繁體中文與多語環境最佳化。只要一支支援 ATVV 藍牙語音的電視遙控器（如 Google TV **G9N9N**、小米藍牙遙控器 2 / 2 Pro），就能單手完成跨語言 AI 語音打字、無游標電視大字字幕、口說改錯字、方向鍵選字與多步驟鍵盤巨集。

> 📖 **完整圖文使用說明書**：可直接於線上瀏覽 [GitHub Pages 說明書](https://rayriderdev.github.io/hibiki-remote/)，或下載離線單檔 [響－使用說明書.html](./響－使用說明書.html)（支援深淺色切換與列印／匯出 PDF）。
> 💬 **問題回報與建議**：歡迎到 [Issues](https://github.com/rayriderdev/hibiki-remote/issues) 留言回饋。

---

## v0.1.4 焦點更新與核心特色

- **三段節能模式 ＋ 系統匣紅叉離線圖示＆省電檔位即時提示（v0.1.4 新增）**
  - 「裝置頁 → 通用設定」新增**節電模式**（**不節能 / 普通 / 積極**）：不節能可防止系統閒置休眠中斷服務並加速重連；普通兼顧續航；積極省電則於遙控器休眠後待按實體鍵再喚醒。
  - **系統匣圖示一眼辨識**：只要服務停止或遙控器斷線／休眠，工作列圖示立即切換為灰階＋右下角**鮮紅白 `×` 標章**；懸停提示、右鍵選單頂端與主視窗左下角同步顯示目前連線狀態與省電檔位（不節能／普通／積極）。
- **雲端 AI 專用轉錄模型整合、逐供應商隔離與方言支援提示（v0.1.4 新增）**
  - 各供應商（Gemini / Groq / OpenAI / 自訂）**獨立加密儲存 API Key 與模型記憶**，未填金鑰不再誤顯示「已就緒」；提供**預設模型下拉選單＋自由填入自訂模型**，語音設定彈窗支援流暢捲動不再截斷。
  - 全面對接專用轉錄模型：**Google Gemini 預設 `gemini-3.5-transcribe`**（兼支援 `gemini-3.5-flash-lite` / `gemini-2.5-flash-lite`）、**Groq 預設 `whisper-large-v3-turbo` / `whisper-large-v3`**。
  - 內建引擎**方言說明**：Google Gemini 中文以標準國語為主；若需講**廣東話**建議改用 Groq Whisper；若常講**台語（閩南語）**建議搭配本機離線 **Breeze-ASR-26**。
- **精簡按鍵對應頁卡片（v0.1.4 新增）**
  - 取消卡片最左側鍵名格（已有導引線指向實體按鈕），改為 3 欄等寬手勢格；以線條圖示取代文字（單擊 `⊙`／雙擊 `⊙⊙`／長按膠囊條）、未設定改以短橫線 `—`、停用改以禁止通行標誌 `⊘`。
- **電視風格浮動語音字幕（最大 144px、0%–100% 高度比例、原文/輸出雙語對照）**
  - 開啟「打開字幕」後，當前景視窗沒有文字游標（看影片、簡報、討論）時自動以電視大字字幕顯示於螢幕（亦可選「總是顯示」），支援 `20–144 px` 字級、螢幕高度比例 `0%–100%`（`5%` 刻度）、黑框／陰影／描邊、原文與輸出上下對照及語音頁即時對照表。
- **高可讀性介面（WD-XL Lubrifont + 133% 放大 + 懸停氣泡）＆「首次啟動」5 步驟引導**
  - 內建 **WD-XL Lubrifont TC**（133% 非加粗字級）、`?` 氣泡說明、橫放遙控器裝置卡、Gemini / Groq 免費 API Key 教學與四語（繁中／簡中／EN／日本語）免重啟即時切換。
- **Lite 一鍵外掛升級為 Full（Breeze-ASR-26）＆ GitHub 最新版自動檢查**
  - 從輕量 **Lite 可攜版**出發，需要離線辨識時開啟「離線語音引擎外掛」即自動自 GitHub Release 下載 `Hibiki-Offline-ASR-Addon-0.1.4-win64.zip` 升級。
- **語音修改上一句、單手選字模式、鍵盤巨集、常用字字典與嚴格本機隱私**
  - **絕不背景偷聽電腦麥克風**；所有設定與加密金鑰僅存本機（可攜版位於 `data\`），零遙測。

---

## 系統架構與運作流程

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="HiBiKi AI 響（Hibiki-Remote）系統架構與運作流程圖">
</p>

---

## 支援的遙控器

- **Google TV 遙控器（Chromecast G9N9N 等相容型號）**
- **小米藍牙遙控器 2 Pro（RC003）**
- **小米藍牙遙控器 2（RC001）**

> 💡 注意：若以「系統管理員身分」啟動應用程式，可能會因 Windows UIPI／權限隔離影響藍牙遙控器連線，請直接以一般使用者權限啟動即可。

---

## 快速開始

### 方式一：下載免安裝可攜版（推薦）

預設採用 **CPU 純軟體渲染（不喚醒 NVIDIA 獨立顯卡、0 MB VRAM）**：

| 版本 | 檔案名稱 | 適用對象 |
| :--- | :--- | :--- |
| **純雲端精簡版（Lite，推薦）** | `Hibiki-Remote-0.1.4-TW-Lite-Portable.zip` | 使用 **Gemini / Groq / OpenAI 雲端 AI 語音** 或 Windows `Win+H`，體積最精簡；日後需要離線辨識可直接在程式內開啟「離線語音引擎外掛」一鍵升級 |
| **離線語音引擎外掛（Addon）** | `Hibiki-Offline-ASR-Addon-0.1.4-win64.zip` | 供 Lite 版程式內自動下載合併使用，升級後即可免連網執行 **Breeze-ASR-26** |

1. 前往 [Releases（最新版）](https://github.com/rayriderdev/hibiki-remote/releases/latest) 下載對應版本的 `.zip` 壓縮檔並完整解壓縮。
2. 雙擊資料夾內的 **`Hibiki-Remote.exe`**，系統匣會出現 **「響」** 圖示。
3. 點擊左側欄 **「首次啟動」**，照著 5 個步驟即可完成藍牙配對、服務啟動與免費 AI API 金鑰設定。

> 💡 進階選項：若希望改用 Direct3D 11 硬體加速繪製介面，啟動前設定環境變數 `HIBIKI_GPU_RENDER=1` 即可。

### 方式二：從原始碼啟動（開發者）

需求：**Windows 10 / 11 x64**、**Python 3.12+**

```powershell
# 1. 取得原始碼並建立虛擬環境
git clone https://github.com/rayriderdev/hibiki-remote.git
cd hibiki-remote\apps\windows\hibiki
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. 安裝相依套件
pip install -r requirements.txt

# 3. 啟動 HiBiKi AI（或直接雙擊根目錄的 啟動 響（台灣版）.bat）
$env:PYTHONPATH = "src"
python -m hibiki
```

### 執行自動化測試

```powershell
cd apps\windows\hibiki
$env:PYTHONPATH = "src"
$env:QT_QPA_PLATFORM = "offscreen"
$env:QT_QUICK_BACKEND = "software"
$env:MOTEDECK_DISABLE_LIVE_INPUT = "1"
.\.venv\Scripts\python.exe -m unittest tests.test_taiwan_localization tests.test_chromecast_voice tests.test_privacy_contract -v
```

---

## 本機設定檔位置

一般模式執行期設定檔保存於 `%LOCALAPPDATA%\Hibiki\`（可攜版保存於同層 `data\`；既有設定會自動移轉）：

| 檔案 | 用途 |
| :--- | :--- |
| `config.json` | 裝置連線、介面語言、輸出語種輪換、字幕樣式、主題與語音設定 |
| `key_bindings.json` | 各按鍵單擊／雙擊／長按對應表 |
| `macros.json` | 自訂鍵盤巨集 |
| `voice_dictionary.json` | 常用字字典 |
| `cloud_asr_secret.json` | 雲端語音 API Key（僅存本機，請勿上傳） |
| `logs\app.log` | 診斷記錄檔 |

---

## 開源授權與上游致謝

本專案以 **GNU General Public License v3.0 only (`GPL-3.0-only`)** 授權釋出，完整條文請見 [`LICENSE.md`](./LICENSE.md)。

**HiBiKi AI（響）** 基於下列開源專案改造並完整保留上游著作權聲明：

- 上游專案：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- 原始 Windows RC003／ATVV 上游：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)（歷史倉庫 [`ZSTDJan/windows-remote-mic-app`](https://github.com/ZSTDJan/windows-remote-mic-app)）
- 內建字型：[WD-XL Lubrifont TC](https://fonts.google.com/)（SIL Open Font License 1.1）
- 詳細上游歸屬、第三方元件清單與 GPL-3.0 §5(a) 修改聲明請參閱：
  - [`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md)
  - [`COPYRIGHT.md`](./COPYRIGHT.md)
  - [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
