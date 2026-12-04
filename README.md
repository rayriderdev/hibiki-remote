<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="響 Logo">
</p>

<h1 align="center">響（Hibiki-Remote）</h1>

<p align="center">
  <strong>把藍牙電視遙控器變成 Windows 的單手 AI 語音輸入、即時翻譯與快捷控制器（v0.1.2）</strong>
</p>

<p align="center">
  <strong>繁體中文</strong> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <a href="./README.en.md">English</a> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E7%B7%9A%E4%B8%8A%E8%AA%AA%E6%98%8E%E6%9B%B8-GitHub%20Pages-A855F7?style=flat-square" alt="線上說明書"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases"><img src="https://img.shields.io/badge/Version-v0.1.2-6D28D9?style=flat-square" alt="Version v0.1.2"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="四語介面">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**「響」（Hibiki-Remote）** 是一款專為 Windows 10 / 11 設計的藍牙遙控器操控與 AI 語音打字桌面工具，基於開源專案 [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) 深度改造並進行台灣繁體中文在地化。只要一支支援 ATVV 藍牙語音的電視遙控器（如 Google TV **G9N9N**、小米藍牙遙控器 2 / 2 Pro），就能單手完成語音打字、口說改錯字、方向鍵選字、複製貼上與多步驟鍵盤巨集。

> 📖 **完整圖文使用說明書**：可直接於線上瀏覽 [GitHub Pages 說明書](https://rayriderdev.github.io/hibiki-remote/)，或下載離線單檔 [響－使用說明書.html](./響－使用說明書.html)（支援深淺色切換與列印／匯出 PDF）。
> 💬 **問題回報與建議**：歡迎到 [Issues](https://github.com/rayriderdev/hibiki-remote/issues) 留言回饋。

---

## 核心特色

- **直出 AI 語音打字與跨語言即時翻譯（雲端／離線雙模式）**
  - 按住遙控器語音鍵說話，放開後直接輸入到目前游標位置；輸出語言可自由切換 **繁體中文（台灣）／简体中文／English／日本語／原文**。
  - **支援跨語言口說翻譯**：說中文可直接輸出英文或日文；說日文可直接輸出中文或英文；說英文也可直接輸出中文或日文。
  - **錄音浮動氣泡顯示目前輸出語種**：按住說話時，底部波形氣泡左側同步顯示目前輸出語種徽章（`繁中` / `简中` / `EN` / `日本語` / `原文`，修正模式顯示 `修正·<語種>`），不再怕切錯語言。
  - 雲端模式支援 **Groq**（`whisper-large-v3-turbo`）、**Gemini** 與 **OpenAI**；離線模式支援本機 Whisper／Breeze-ASR-26 模型。
- **四語介面即時切換**
  - 設定介面內建 **繁體中文、简体中文、English、日本語** 四種顯示語言，可在「裝置 → 語言」一鍵即時切換，免重新啟動。
- **語音修改上一句（口說改錯字）**
  - 可將任意按鍵（例如靜音鍵）設為「修正上句」，按下後彈出醒目氣泡預覽剛輸出的句子，接著按住語音鍵說出修改指令（如「把 A 改成 B」、「刪掉最後兩個字」、「全部刪掉」、「加上驚嘆號」），自動退格並替換。
  - 結合本機毫秒級規則與雲端同音字智慧修句（Groq 優先使用 `qwen/qwen3.8-27b` 並具自動備援模型機制）。
- **單手文字選取模式（Shift 鎖定）**
  - 可將任意按鍵設為「文字選取模式」開關；開啟後方向鍵 `← → ↑ ↓`（含長按連發）自動轉為 `Shift + 方向鍵` 圈選文字。
  - 按下 `Del`、`Esc`、`Enter`、複製／剪下／貼上／復原、巨集或啟動語音時會自動安全退出，不卡住 Shift 鍵。
- **可編輯鍵盤巨集與完整按鍵映射**
  - 每顆實體按鍵的 **單擊／雙擊／長按** 皆可獨立配置為快捷鍵、系統控制、開啟程式或自訂多步驟鍵盤巨集（支援錄製、調整順序與延遲）。
- **常用字字典**
  - 自訂專有名詞、人名、專案代號與台灣慣用詞彙，提升語音辨識準確率。
- **雙主題美學與嚴格隱私原則**
  - 全新向量「響」Logo 與 **淺色「瓷白優雅」／深色「星雲極光」** 雙主題介面，提供即時螢幕氣泡狀態回饋。
  - **絕不背景偷聽電腦麥克風**：語音設定頁已移除即時收音波形監聽，僅在按下遙控器語音鍵時透過藍牙接收遙控器麥克風音訊。
  - 所有設定與 API Key 皆僅儲存於本機 `%LOCALAPPDATA%\Hibiki\`（可攜版位於 `data\`），不收集任何遙測數據。

---

## 系統架構與運作流程

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="響（Hibiki-Remote）系統架構與運作流程圖">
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

本專案提供兩種免安裝可攜版本，預設皆採用 **CPU 純軟體渲染（不喚醒 NVIDIA 獨立顯卡、0 MB VRAM）**，請依使用習慣自由選擇：

| 版本 | 檔案名稱 | 適用對象 |
| :--- | :--- | :--- |
| **純雲端精簡版（Lite，推薦）** | `Hibiki-Remote-0.1.2-TW-Lite-Portable.zip` | 使用 **Groq / Gemini / OpenAI 雲端 AI 語音** 或 Windows `Win+H`，體積最精簡、下載最快（不含本機離線 Whisper 引擎） |
| **離線完整版（Full）** | `Hibiki-Remote-0.1.2-TW-Full-Portable.zip` | 需要在無網路環境下載並執行 **MediaTek Breeze-ASR-26 本機離線國台語模型**（同時亦支援雲端 AI） |

1. 前往 [Releases](https://github.com/rayriderdev/hibiki-remote/releases) 頁面下載對應版本的 `.zip` 壓縮檔並完整解壓縮。
2. 雙擊資料夾內的 **`Hibiki-Remote.exe`**，系統匣會出現 **「響」** 圖示。
3. 在 Windows 藍牙設定中配對你的遙控器後，點擊系統匣圖示即可進行按鍵對應與語音設定。

> 💡 進階選項：若希望改用 Direct3D 11 硬體加速繪製介面，啟動前設定環境變數 `HIBIKI_GPU_RENDER=1` 即可。

### 方式二：從原始碼啟動（開發者）

需求：**Windows 10 / 11 x64**、**Python 3.12**

```powershell
# 1. 取得原始碼並建立虛擬環境
git clone https://github.com/rayriderdev/hibiki-remote.git
cd hibiki-remote\apps\windows\hibiki
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. 安裝相依套件
pip install -r requirements.txt

# 3. 啟動「響」（或直接雙擊根目錄的 啟動 響（台灣版）.bat）
$env:PYTHONPATH = "src"
python -m hibiki
```

### 執行自動化測試

```powershell
cd apps\windows\hibiki
$env:PYTHONPATH = "src"
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest tests.test_taiwan_localization tests.test_privacy_contract -v
```

---

## 本機設定檔位置

一般模式執行期設定檔保存於 `%LOCALAPPDATA%\Hibiki\`（可攜版保存於同層 `data\`；既有設定會自動移轉）：

| 檔案 | 用途 |
| :--- | :--- |
| `config.json` | 裝置連線、主題外觀與語音模式設定 |
| `key_bindings.json` | 各按鍵單擊／雙擊／長按對應表 |
| `macros.json` | 自訂鍵盤巨集 |
| `voice_dictionary.json` | 常用字字典 |
| `cloud_asr_secret.json` | 雲端語音 API Key（僅存本機，請勿上傳） |
| `logs\app.log` | 診斷記錄檔 |

---

## 開源授權與上游致謝

本專案以 **GNU General Public License v3.0 only (`GPL-3.0-only`)** 授權釋出，完整條文請見 [`LICENSE.md`](./LICENSE.md)。

**「響」** 是基於下列開源專案改造而成的台灣繁體中文衍伸版本，特此致謝並完整保留上游著作權聲明：

- 上游專案：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- 原始 Windows RC003／ATVV 上游：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)（歷史倉庫 [`ZSTDJan/windows-remote-mic-app`](https://github.com/ZSTDJan/windows-remote-mic-app)）
- 詳細上游歸屬、第三方元件清單與 GPL-3.0 §5(a) 修改聲明請參閱：
  - [`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md)
  - [`COPYRIGHT.md`](./COPYRIGHT.md)
  - [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
