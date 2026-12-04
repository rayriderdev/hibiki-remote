<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI 響 Logo">
</p>

<h1 align="center">HiBiKi AI — 響（Hibiki-Remote）</h1>

<p align="center">
  <strong>把藍牙電視遙控器變成 Windows 的單手 AI 語音輸入、即時翻譯、電視大字字幕與快捷控制器（v0.1.3）</strong>
</p>

<p align="center">
  <strong>繁體中文</strong> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <a href="./README.en.md">English</a> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E7%B7%9A%E4%B8%8A%E8%AA%AA%E6%98%8E%E6%9B%B8-GitHub%20Pages-A855F7?style=flat-square" alt="線上說明書"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.3-6D28D9?style=flat-square" alt="Version v0.1.3"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="四語介面">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI（響 / Hibiki-Remote）** 是一款專為 Windows 10 / 11 設計的藍牙遙控器操控與 AI 語音打字桌面工具，基於開源專案 [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) 深度改造並針對台灣繁體中文與多語環境最佳化。只要一支支援 ATVV 藍牙語音的電視遙控器（如 Google TV **G9N9N**、小米藍牙遙控器 2 / 2 Pro），就能單手完成跨語言 AI 語音打字、無游標電視大字字幕、口說改錯字、方向鍵選字與多步驟鍵盤巨集。

> 📖 **完整圖文使用說明書**：可直接於線上瀏覽 [GitHub Pages 說明書](https://rayriderdev.github.io/hibiki-remote/)，或下載離線單檔 [響－使用說明書.html](./響－使用說明書.html)（支援深淺色切換與列印／匯出 PDF）。
> 💬 **問題回報與建議**：歡迎到 [Issues](https://github.com/rayriderdev/hibiki-remote/issues) 留言回饋。

---

## v0.1.3 焦點更新與核心特色

- **全新高可讀性介面（WD-XL Lubrifont + 133% 放大 + 懸停氣泡說明）**
  - 內建打包 **WD-XL Lubrifont TC** 字體，預設以 **133%** 比例呈現、所有設定選項全面放大且採非加粗清晰筆畫。
  - 非必要靜態說明預設收納於選項旁的 **`?` 懸停／觸摸氣泡** 中，滑鼠停靠或觸控點擊即顯示完整提示，介面更乾淨好讀。
  - **裝置頁橫放遙控器主卡**，並將遙控器**已連線狀態與電量圓環整合顯示於視窗左下角**，在每個分頁都能一目了然。
- **「首次啟動」5 步驟引導頁（內建 Gemini / Groq 免費 API 教學）**
  - 側欄新增「首次啟動」引導清單，逐項確認介面語言、藍牙配對、背景服務、雲端 AI 金鑰與語音鍵綁定。
  - 內建 **Google Gemini（AI Studio）** 與 **Groq Console** 免費 API Key 圖文步驟教學與一鍵開啟連結，新手 3 分鐘即可上手。
- **電視風格浮動語音字幕（無游標自動顯示）**
  - 開啟「打開字幕」後，當前景視窗沒有可輸入的文字游標（例如看簡報、看影片或遠端討論）時，說出或翻譯後的語音會自動以**電視大字字幕**顯示於螢幕底部／置中／頂部（亦可選擇「總是顯示字幕」）。
  - 完整自訂字幕位置、邊距、字級（20–80px）、字型、半透明圓角黑底框與透明度、立體陰影、圓形外框描邊與顏色、自動隱藏秒數，並提供一鍵即時預覽與遙控器按鍵「**開啟／關閉字幕**」快速切換。
- **直出 AI 語音打字、跨語言即時翻譯與「語種輸出切換」**
  - 按住遙控器語音鍵說話、放開即直接打字；輸出語言支援 **繁體中文（台灣）／简体中文／English／日本語／原文**，說中文可輸出英文／日文，說日文可輸出中文／英文。
  - 新增「**語種輸出切換**」遙控器按鍵動作：每按一次即可依序輪換輸出語種（預設 `繁中 → 簡中 → English → 日本語`），並可在語音頁自由調整**輪換順序與啟用語種**。
  - 錄音浮動波形氣泡左側同步顯示目前輸出語種徽章（`繁中` / `简中` / `EN` / `日本語` / `原文`），不再怕切錯語言。
- **精簡版一鍵外掛升級為完整版（Lite → Full）＆ GitHub 最新版自動檢查**
  - 不再需要重複下載整包完整版！從輕量的 **Lite 精簡版**出發，若需要離線辨識，只要打開「語音 → 離線語音引擎外掛」開關，即自動從 GitHub Release 下載外掛並啟用 **MediaTek Breeze-ASR-26** 本機離線國台語模型。
  - 內建連結 GitHub `releases/latest` 的版本更新檢查與 SHA-256 驗證。
- **Chromecast 遙控器喚醒自動重連語音通道**
  - 即使啟動程式時遙控器處於休眠狀態，後續只要喚醒遙控器或按下任一按鍵，系統即自動重試並立刻接通語音通道；休眠狀態下關閉程式也更迅速乾淨。
- **語音修改上一句、單手選字模式、鍵盤巨集與常用字字典**
  - 支援口說改錯字（自動退格替換）、單手 Shift 鎖定選字、多步驟鍵盤巨集、專有名詞字典、完整設定備份（可選含 API Key）與開機自動匯入。
- **四語介面即時切換 & 嚴格本機隱私**
  - 完整支援 **繁體中文、简体中文、English、日本語** 四語即時切換（免重啟）。
  - **絕不背景偷聽電腦麥克風**；所有設定與加密後的 API Key 僅存於本機 `%LOCALAPPDATA%\Hibiki\`（可攜版位於 `data\`），零遙測。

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
| **純雲端精簡版（Lite，推薦）** | `Hibiki-Remote-0.1.3-TW-Lite-Portable.zip` | 使用 **Gemini / Groq / OpenAI 雲端 AI 語音** 或 Windows `Win+H`，體積最精簡；日後需要離線辨識可直接在程式內開啟「離線語音引擎外掛」一鍵升級 |
| **離線語音引擎外掛（Addon）** | `Hibiki-Offline-ASR-Addon-0.1.3.zip` | 供 Lite 版程式內自動下載合併使用，升級後即可免連網執行 **Breeze-ASR-26** |
| **離線完整版（Full）** | `Hibiki-Remote-0.1.3-TW-Full-Portable.zip` | 直接內含離線語音引擎執行期，適合完全離線環境部署 |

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
