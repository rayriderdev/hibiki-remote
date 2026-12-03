# 安全性政策

## 隱私與安全原則
- **響（Hibiki-Remote）** 所有設定與雲端 AI 語音 API 金鑰皆僅儲存在本機（可攜版為同目錄 `data\`，安裝版為 `%LOCALAPPDATA%\MoteDeck\`），API 金鑰以 Windows DPAPI 加密保護。
- 僅在使用者按下遙控器語音鍵時接收藍牙音訊，不背景監聽電腦麥克風，也不收集遙測資料。
- 每個 GitHub Release 均附帶 `SHA256SUMS.txt`，建議下載後核對檔案雜湊值。

## 回報安全性問題
若你發現任何安全性漏洞，請透過本倉庫的 GitHub Security Advisories（或先以不含敏感資訊的摘要開立 Issue 聯繫維護者），我們會儘速核實並修正。
