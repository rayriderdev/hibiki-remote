# Windows 版歸屬與改動說明

## 倉庫歷史

本倉庫的歷史來源為 [`HD838A/remote-mic-app`](https://github.com/HD838A/remote-mic-app)。
目前MoteDeck Windows 版由本專案獨立維護；macOS/Swift 工程不屬於本倉庫維護範圍。
此處記錄程式碼和倉庫沿革，具體第三方程式碼與授權見下文及倉庫根資料夾的
[`THIRD_PARTY_NOTICES.md`](../../../THIRD_PARTY_NOTICES.md)。

本資料夾中的 Windows 用戶端（MoteDeck）基於以下 GPL-3.0-only 專案改造：

- 上游專案：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)
- 上游 Windows 實作：`apps/windows/rc003/`，歷史倉庫
  [`ZSTDJan/windows-remote-mic-app`](https://github.com/ZSTDJan/windows-remote-mic-app)
- 本倉庫：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)

上游專案已經提供了 RC003 的 Windows 參考實作，包括 WinRT BLE、ATVV 語音通訊協定、
Windows Raw Input、SendInput、PortAudio 音訊輸出、Qt/QML 設定頁、診斷、測試和
PyInstaller/Inno Setup 構建流程。本倉庫在 GPL-3.0-only 條件下保留並適配這些能力，
並做了以下面向MoteDeck的改動：

- 用戶可見名稱統一為「MoteDeck」；設定資料夾、互斥鎖、EXE、安裝器檔案名和發布產物
  繼續保留 `RemoteMic` / `RC003` 內部相容標識；
- 適配本倉庫現有的 `LICENSE.md`、`COPYRIGHT.md` 和第三方聲明檔案；
- 補充中文安裝、配對、VB-CABLE 設定、按鍵對應和故障排解說明；
- 保留上游的失敗關閉策略、隱私權約束、跨平台通訊協定測試和 Windows CI 驗證；
- 持續維護單處理程序桌面、按鍵對應、元素導航、輸入法適配及鏈路診斷；具體演進見
  `CHANGELOG.md`，不以歷史驗收替代目前版本驗證。

原始碼中的內部 Python 包名為 `hibiki`；它不是用戶看到的應用程式名稱。上游原始碼及其
GPL 授權適用於本資料夾中的派生程式碼，
本倉庫根資料夾的 [`LICENSE.md`](../../../LICENSE.md) 是隨原始碼發布的完整授權條款。

## 修改聲明（GPL-3.0 §5(a)）

本資料夾的 Windows 用戶端（MoteDeck）是上游專案的**修改版本**，按 GPL-3.0 第 5(a) 條聲明如下：

- 修改方：MoteDeck 專案維護者（HZDavy），修改後倉庫為
  [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)。
- 上游基線：`nijez/open-voice-bridge` 倉庫 `apps/windows/rc003/` 資料夾的公開源碼
  （Windows 實作的歷史倉庫為
  [`ZSTDJan/windows-remote-mic-app`](https://github.com/ZSTDJan/windows-remote-mic-app)），
  以本專案開始改造時的上游 `main` 分支狀態為準。
- 修改時間：2026-10。
- 修改範圍：見上文中列出的本倉庫改動；逐檔案差異可用上游同資料夾原始碼與本倉庫
  `apps/windows/rc003/` 的提交歷史直接比對。
- 授權：上游程式碼與本資料夾的派生程式碼均按 `GPL-3.0-only` 分發，完整授權見倉庫根資料夾
  [`LICENSE.md`](../../../LICENSE.md)；上游原始版權聲明歸上游作者所有。

### 台灣繁體中文改造版本「響（Hibiki-Remote）」修改聲明（GPL-3.0 §5(a)）

本倉庫現行的 Windows 桌面應用程式 **「響」（Hibiki-Remote）** 是基於上述 [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)（`0.3.7`，commit `e828146`）的**修改版本**，按 GPL-3.0 第 5(a) 條聲明如下：

- 修改方：`rayriderdev`，修改後倉庫為 [`rayriderdev/hibiki-remote`](https://github.com/rayriderdev/hibiki-remote)。
- 上游基線：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)（其上游為 [`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge) 與 [`ZSTDJan/windows-remote-mic-app`](https://github.com/ZSTDJan/windows-remote-mic-app)）。
- 修改時間：2026-11 至 2026-12。
- 主要修改範圍：
  - 全面台灣繁體中文在地化（介面文案、氣泡提示、離線／雲端簡轉繁與台灣常用詞彙轉換）並將使用者可見品牌更名為 **「響」**、重繪向量 Logo 與雙主題（瓷白優雅／星雲極光）介面，設定目錄統一為 `%LOCALAPPDATA%\Hibiki`（支援自舊版 `%LOCALAPPDATA%\MoteDeck` 自動一次性移轉）；
  - 新增直出 AI 語音打字（雲端 Groq / Gemini / OpenAI 與本機離線 Whisper／Breeze-ASR-26）、**語音修改上一句**（支援本機規則與雲端同音字智慧修句）與**常用字字典**；
  - 新增**可編輯鍵盤巨集**錄製器與**單手文字選取模式（Shift 鎖定）**；
  - 移除語音設定頁常駐麥克風音量波紋監聽，並新增單檔離線繁體中文 HTML 使用說明書（[`響－使用說明書.html`](../../../響－使用說明書.html) 與 [`docs/index.html`](../../../docs/index.html)）。
- 授權條款：維持 `GPL-3.0-only` 開源授權，完整授權條款見倉庫根目錄 [`LICENSE.md`](../../../LICENSE.md)；所有上游原始著作權聲明均完整保留。

## 其他參考來源

- `scripts/voice_hotkey_probe.py` 的手動掃描碼對照參考
  [上游 v0.2.5 的 send_input_windows.rs](https://github.com/GetSayAll/remote-mic-app-windows/blob/v0.2.5/crates/sayall-windows/src/send_input_windows.rs)
  中的修飾鍵編碼和 80 毫秒邊沿間隔。該腳本僅用於顯式診斷，不作為執行後端或打包內容。

- [`GetSayAll/remote-mic-app-windows`](https://github.com/GetSayAll/remote-mic-app-windows)
  v0.2.2，標籤提交 `1335b82b0028690340c7a604af058bf0e40958a0`：參考其已驗證的
  WeType 固定 `Ctrl+Win` 配方，包括獨立 STA 工作階段級輸入法啟用、冷切換等待 50 毫秒和
  `SendInput` 逐邊沿 80 毫秒間隔。目前 Python 實作沿用本倉庫既有輸入回滾、物理鍵預檢、
  HID tap/F5 攔截和清理重試合同，沒有引入其程式二進製或設定系統。

RC003 的 ATVV UUID、控制命令、IMA/DVI ADPCM 解碼和 HID 對應事實見倉庫根資料夾的
[`THIRD_PARTY_NOTICES.md`](../../../THIRD_PARTY_NOTICES.md)；本分支不依賴另一個平台
的實作檔案。

VB-CABLE 是 VB-Audio 的獨立第三方軟體，不屬於本專案的 GPL 程式碼。Windows 構建
腳本只在顯式執行、哈希固定的步驟中獲取官方安裝檔；應用程式不會靜默安裝或修改系統
預設音訊裝置。使用 VB-CABLE 前請閱讀 Windows README 中的方向說明和授權條款資訊。
應用程式只會在用戶明確確認後呼叫 Windows 的 `runas`/UAC 流程啟動廠商安裝器，
自身處理程序不會提升權限。

WinUHid 同樣是獨立第三方軟體（cgutman/WinUHid，MIT 授權）。構建腳本從本機的
驅動程式包資料夾取用並驗證 `WinUHid.dll` 與驅動程式包（`WinUHidDriver.inf`/`WinUHidDriver.cat`/
`WinUHidDriver.dll`/`WinUHidCertificate.cer`），原樣隨包附帶、不做任何修改。按鍵對應裡的
「驅動程式管理」彈出視窗只在用戶顯式點擊後，經 Windows 自身的 UAC 提升權限流程執行隨包的
`install-winuhid.ps1`（註冊 `Root\WinUHid` 裝置並安裝驅動程式，或反向解除安裝），MoteDeck
自身處理程序不會提升權限，也絕不會靜默安裝驅動程式；未安裝驅動程式時保持 SendInput 後端。

Interception 同樣是獨立第三方軟體（oblitum/Interception）。構建腳本固定哈希地
獲取官方發布包，並隨包附帶官方命令行安裝程式 `install-interception.exe`（未修改）。
按鍵對應裡的「驅動程式管理」彈出視窗只在用戶顯式點擊後，經 Windows 自身的 UAC
提升權限流程啟動該安裝程式（`/install` 或 `/uninstall`），MoteDeck自身處理程序不會提升權限，
也絕不會靜默安裝驅動程式；未安裝驅動程式時保持 SendInput 後端。

搜狗及用戶選擇的其它語音輸入程式同樣是獨立第三方軟體，不屬於本專案，也不會
隨MoteDeck打包。可選的語音程式管理只負責發現或啟動本機已有程式；系統管理員
啟動必須由用戶明確選擇並通過 Windows UAC，MoteDeck自身處理程序不會因此提升權限。
