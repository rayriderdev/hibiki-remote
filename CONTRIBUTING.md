# 貢獻指南

歡迎為 **響（Hibiki-Remote）** 回報問題、提出功能建議或提交 Pull Request！

## 提交前檢查
1. **介面與文件語系**：面向使用者的介面文案、提示氣泡與文件請維持台灣繁體中文慣用語。
2. **隱私與安全邊界**：
   - 請勿提交任何 API 金鑰（`cloud_asr_secret.json`、`.env` 等）或個人設定檔。
   - 請勿將大型 `.zip` 壓縮檔或 PyInstaller 暫存輸出納入 Git 追蹤。
   - 保持「絕不背景監聽電腦麥克風、絕不靜默提權」原則。
3. **授權合規**：本專案採用 `GPL-3.0-only` 授權，新增或修改程式碼皆以相同條款釋出。

## 本機執行測試
```powershell
cd apps\windows\motedeck
$env:PYTHONPATH = "src"
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest tests.test_product_identity tests.test_application_update tests.test_taiwan_localization tests.test_privacy_contract -v
```
