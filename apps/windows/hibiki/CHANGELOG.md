# 更新紀錄（Changelog）

## v0.1.1（2026-12-03）
- 正式定調英文專案名稱為 **Hibiki-Remote**、中文名稱為 **響**，主執行檔更名為 `Hibiki-Remote.exe`，設定目錄統一為 `%LOCALAPPDATA%\Hibiki`（支援自舊版 `MoteDeck.exe` 與 `%LOCALAPPDATA%\MoteDeck` 自動移轉）。
- 內建「檢查更新」、關於視窗與說明文件連結全面切換至 [`rayriderdev/hibiki-remote`](https://github.com/rayriderdev/hibiki-remote) 與線上說明書 [`rayriderdev.github.io/hibiki-remote`](https://rayriderdev.github.io/hibiki-remote/)。
- 新增 `Hibiki-Remote-<版本>-TW-Portable.zip` 自動更新檔名辨識，並發布首個免安裝可攜版與 `SHA256SUMS.txt`。
- 全面台灣繁體中文在地化與暗深紫色系介面重塑、向量「響」Logo 替換。
- 新增 **直出 AI 語音打字**（雲端 Groq / Gemini / OpenAI 與本機離線 Breeze-ASR-26）、**語音修改上一句**（含同音字智慧修句與多層模型備援）、**單手文字選取模式（Shift 鎖定）**、**可編輯鍵盤巨集** 與 **常用字字典**。
- 移除語音設定頁常駐電腦麥克風波動監聽，並新增單檔離線繁中 HTML 使用說明書。

---

> 本專案係基於 `HZDavy/MoteDeck`（`0.3.7`）與 `nijez/open-voice-bridge` 改造之 GPL-3.0 衍伸版本，完整上游修改聲明見 [`ATTRIBUTION.md`](./ATTRIBUTION.md)。
