<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI 響 Logo">
</p>

<h1 align="center">HiBiKi AI — 響（Hibiki-Remote）</h1>

<p align="center">
  <strong>把藍牙電視遙控器變成 Windows 的單手 AI 即時串流語音輸入、跨語翻譯、電視大字字幕與快捷控制器</strong>
</p>

<p align="center">
  <strong>繁體中文</strong> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <a href="./README.en.md">English</a> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E7%B7%9A%E4%B8%8A%E8%AA%AA%E6%98%8E%E6%9B%B8-GitHub%20Pages-A855F7?style=flat-square" alt="線上說明書"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.5-6D28D9?style=flat-square" alt="Version v0.1.5"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="四語介面">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI（響 / Hibiki-Remote）** 是一款專為 Windows 10 / 11 設計的藍牙遙控器操控與 AI 語音打字桌面工具，基於開源專案 [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) 深度改造並針對台灣繁體中文與多語環境最佳化。只要一支支援 ATVV 藍牙語音的電視遙控器（如 Google TV **G9N9N** 原廠／副廠相容版、小米藍牙遙控器 2 / 2 Pro），就能單手完成 **Gemini Live 即時串流語音打字**、雙軌備援不掉字、跨語言翻譯、無游標電視大字字幕、口說改錯字、方向鍵選字與多步驟鍵盤巨集。

> 📖 **完整圖文使用說明書**：
> - 線上四語互動版：[GitHub Pages 完整圖解手冊](https://rayriderdev.github.io/hibiki-remote/)
> - 離線單檔完整技術手冊：[響－使用說明書.html](./響－使用說明書.html)（支援四語與深淺色切換、列印／存 PDF）
> - 遙控器廠牌韌體與長語音攻略：[HiBiKi_AI_遙控器韌體與長語音設定指南.html](./HiBiKi_AI_遙控器韌體與長語音設定指南.html)
>
> 💬 **問題回報與建議**：歡迎到 [Issues](https://github.com/rayriderdev/hibiki-remote/issues) 留言回饋。

---

## 核心特色與最新功能

- **Gemini Live 即時串流轉錄（`gemini-transcribe-live-1`）＋ 雙軌全程完整錄音備援**
  - 按下語音鍵即建立 WebSocket 串流，將 16 kHz PCM 即時送出；開啟「Live 即時字幕預覽」即可邊講邊在電視字幕看到暫定文字，**游標位置僅送最終定稿**，完全不閃爍退格。
  - 支援 **Live 專屬設定**：轉錄模式（`SMART` 智慧標點潤飾／`VERBATIM` 逐字原樣）、語言提示（`languageCodes`）、自動注入「常用字字典」（上限 1,000 詞）。
  - **雙軌緩衝・絕不掉字**：串流同時於本機記憶體完整保留整段原始音訊；無論啟動握手失敗、網路異常或中途斷線／逾時，都不會中斷錄音，放開後自動改由**備份引擎**（Gemini REST、Groq、OpenAI／自訂、或本機離線 Breeze-ASR-26）以完整音訊接手轉錄並彈出氣泡提示。
- **G9N9N 多韌體相容、「長語音開關」與廠牌韌體指南**
  - 完整相容不同韌體批次的 G9N9N（含原廠 Google Inc. FW 26.5 單次 15 秒硬體上限版，與副廠無秒數上限版如 `zhuhai_jieli`），支援 1B / 3B BLE HID Report、ATVV `AUDIO_STOP` 安全收尾與連按防死鎖保護。
  - 新增可指派動作 **「長語音開關」**（按一下開始、再按一下結束）；裝置頁遙控器正下方直接顯示目前連線遙控器的**製造商、韌體版本**與一鍵開啟《遙控器韌體與長語音設定指南》。
- **螢幕角落圓環倒數計時器 ＋ 氣泡與字幕零閃爍智慧避讓**
  - 針對有錄音秒數上限的原廠遙控器或長語音上限模式，在螢幕右下角最上層顯示**逆時針縮短的讀秒圓環**（5 秒轉琥珀色、3 秒轉紅色）；無秒數限制的副廠遙控器、小米遙控器或本機麥克風在短語音時自動隱藏圓環。
  - 語音狀態氣泡永遠保持在電視字幕之上，字幕同時出現時氣泡自動上下閃避不重疊、不閃動，並自動過濾純符號雜訊與提供操作提示。
- **通用 BLE GATT／韌體探測工具與自訂按鍵映射**
  - 內建「遙控器測試與探測」對話框，可讀取任意藍牙遙控器的 DIS 裝置資訊（製造商、型號、FW/HW/SW 版本、PnP `VID:PID:REV`）、電量、BLE HID (`0x1812`) 與 ATVV／通用 GATT 語音封包，並支援自訂 Hex 測試指令與按鍵映射。
- **雲端 AI 專用轉錄模型、逐供應商隔離與方言攻略**
  - 各供應商（Gemini / Groq / OpenAI / 自訂）**獨立加密儲存 API Key 與模型記憶**，未填金鑰不誤顯示「已就緒」；提供預設下拉選單＋自訂模型填入。
  - **方言建議**：Google Gemini 中文以標準國語與跨語翻譯最準；講**廣東話（粵語）**推薦 Groq `whisper-large-v3-turbo`；講**台語（閩南語）**推薦本機離線 **Breeze-ASR-26**。
- **電視風格浮動語音字幕（20–144px、0%–100% 高度比例、原文／輸出雙語對照）**
  - 無文字游標時自動以電視大字字幕顯示（或設為「總是顯示」），支援 `20–144 px` 字級、螢幕高度比例 `0%–100%`（`5%` 刻度）、黑框／陰影／描邊、原文與輸出雙語上下對照，以及語音頁即時對照表。
- **三段節能模式 ＋ 系統匣紅叉離線圖示＆省電檔位即時提示**
  - 提供 **不節能 / 普通 / 積極** 三段省電模式；只要服務停止或遙控器斷線／休眠，工作列圖示立即切換為灰階＋右下角**鮮紅白 `×` 標章**，懸停提示、右鍵選單與側邊欄左下角同步顯示連線狀態、電量與省電檔位。
- **精簡高可讀介面（WD-XL Lubrifont 133%）、頂部主題切換、Lite 一鍵升級 Full 與嚴格隱私**
  - 外觀主題（淺色／深色／跟隨系統）置於頂部標題列隨時切換；通用設定精簡為緊湊雙欄與單列開關；按鍵對應頁採向量手勢圖示（`⊙` / `⊙⊙` / 長按膠囊、`—`、`⊘`）；支援四語（繁中／簡中／EN／日本語）免重啟切換與「首次啟動」5 步驟引導。
  - 從輕量 **Lite 可攜版**起步，需要離線辨識時一鍵自動下載 `Hibiki-Offline-ASR-Addon` 升級 **Breeze-ASR-26**；**絕不背景偷聽電腦麥克風**，所有設定與 DPAPI 加密金鑰僅存本機、零遙測。

---

## 系統架構與運作流程

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="HiBiKi AI 響（Hibiki-Remote）系統架構與運作流程圖">
</p>

---

## 支援的遙控器

- **Google TV 遙控器（Chromecast G9N9N 原廠 FW 26.5 及各副廠相容型號）**
- **小米藍牙遙控器 2 Pro（RC003）**
- **小米藍牙遙控器 2（RC001）**
- **其他藍牙遙控器**：可透過內建「遙控器探測工具」檢視 BLE HID／GATT 協定並建立自訂映射

> 💡 注意：請直接以**一般使用者權限**啟動主程式，避免以系統管理員身分啟動造成 Windows UIPI／權限隔離影響藍牙遙控器連線。

---

## 快速開始

### 方式一：下載免安裝可攜版（推薦）

預設採用 **CPU 純軟體渲染（不喚醒 NVIDIA 獨立顯卡、0 MB VRAM）**：

| 版本 | 檔案名稱 | 適用對象 |
| :--- | :--- | :--- |
| **純雲端精簡版（Lite，推薦）** | `Hibiki-Remote-0.1.5-TW-Lite-Portable.zip` | 使用 **Gemini Live / Gemini / Groq / OpenAI 雲端 AI 語音** 或 Windows `Win+H`，體積最精簡；日後需要離線辨識可直接在程式內開啟「離線語音引擎外掛」一鍵升級 |
| **離線語音引擎外掛（Addon）** | `Hibiki-Offline-ASR-Addon-0.1.5-win64.zip` | 供 Lite 版程式內自動下載合併使用，升級後即可免連網執行 **Breeze-ASR-26** |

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

# 2. 安裝相依套件（含 Gemini Live 串流所需 websockets）
pip install -r requirements.txt

# 3. 啟動 HiBiKi AI（或直接雙擊根目錄的 HiBiKi.bat）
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
.\.venv\Scripts\python.exe -m unittest tests.test_gemini_live_asr tests.test_chromecast_voice_host tests.test_chromecast_g9n9n_protocol tests.test_taiwan_localization tests.test_privacy_contract -v
```

---

## 本機設定檔位置

一般模式執行期設定檔保存於 `%LOCALAPPDATA%\Hibiki\`（可攜版保存於同層 `data\`；既有設定會自動移轉）：

| 檔案 | 用途 |
| :--- | :--- |
| `config.json` | 裝置連線、介面語言、輸出語種輪換、Live 串流與備援引擎、字幕樣式、節電模式與語音設定 |
| `key_bindings.json` | 各按鍵單擊／雙擊／長按對應表 |
| `macros.json` | 自訂鍵盤巨集 |
| `voice_dictionary.json` | 常用字字典（自動注入 Gemini Live `customVocabulary` 與辨識後替換） |
| `cloud_asr_secret.json` | Windows DPAPI 加密的雲端語音 API Key（僅存本機，請勿上傳） |
| `logs\app.log` | 診斷記錄檔（絕不含語音內容、API Key 或藍牙 MAC 位址） |

---

## 開源授權與上游致謝

本專案以 **GNU General Public License v3.0 only (`GPL-3.0-only`)** 授權釋出，完整條文請見 [`LICENSE.md`](./LICENSE.md)。

**HiBiKi AI（響）** 基於下列開源專案改造並完整保留上游著作權聲明：

- 上游專案：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- 原始 Windows RC003／ATVV 上游：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)（歷史倉庫 [`ZSTDJan/windows-remote-mic-app`](https://github.com/ZSTDJan/windows-remote-mic-app)）
- G9N9N 韌體相容性參考：[`zfdang/remote-buddy`](https://github.com/zfdang/remote-buddy)
- 內建字型：[WD-XL Lubrifont TC](https://fonts.google.com/)（SIL Open Font License 1.1）
- 詳細上游歸屬、第三方元件清單與 GPL-3.0 §5(a) 修改聲明請參閱：
  - [`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md)
  - [`COPYRIGHT.md`](./COPYRIGHT.md)
  - [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
