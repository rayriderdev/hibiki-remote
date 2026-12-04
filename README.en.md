<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="Hibiki Logo">
</p>

<h1 align="center">Hibiki-Remote（響）</h1>

<p align="center">
  <strong>Turn a Bluetooth TV remote into a one-handed AI voice typing, real-time translation & shortcut controller for Windows (v0.1.2)</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <strong>English</strong> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/User%20Manual-GitHub%20Pages-A855F7?style=flat-square" alt="User Manual"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases"><img src="https://img.shields.io/badge/Version-v0.1.2-6D28D9?style=flat-square" alt="Version v0.1.2"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-ZH--TW%20%7C%20ZH--CN%20%7C%20EN%20%7C%20JA-7C3AED?style=flat-square" alt="4-Language UI">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**Hibiki-Remote（響）** is a Windows 10 / 11 desktop utility that turns any supported ATVV Bluetooth TV remote (such as the Google TV **G9N9N** or Xiaomi Bluetooth Remote 2 / 2 Pro) into a one-handed AI voice-typing, cross-language translation, and keyboard-macro controller. Derived from the open-source project [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck), Hibiki adds direct cloud/offline AI dictation, voice revision of the previous sentence, one-handed Shift text selection, keyboard macros, and full multilingual support.

> 📖 **Visual User Manual**: Browse the interactive guide on [GitHub Pages](https://rayriderdev.github.io/hibiki-remote/) or open the standalone [響－使用說明書.html](./響－使用說明書.html) offline.
> 💬 **Issues & Feedback**: Report bugs or feature requests on [GitHub Issues](https://github.com/rayriderdev/hibiki-remote/issues).

---

## Key Features

- **Direct AI Voice Typing & Cross-Language Translation (Cloud & Offline)**
  - Hold the remote's microphone button to speak and release to inject text directly at your cursor — no virtual sound card required.
  - Choose your target output language freely: **Traditional Chinese (`zh-TW`)**, **Simplified Chinese (`zh-CN`)**, **English (`en`)**, **Japanese (`ja`)**, or **Original (`raw`)**.
  - **Cross-language speech-to-text**: Speak Chinese and output natural English or Japanese; speak Japanese and output Chinese or English; speak English and output Chinese or Japanese.
  - **Live Output-Language Badge on Recording Bubble**: While holding the mic key, the floating waveform bubble displays the active output language badge (`繁中` / `简中` / `EN` / `日本語` / `原文`, or `修正·<lang>` during voice edit) so you always know which language will be typed.
  - Cloud providers include **Groq** (`whisper-large-v3-turbo`), **Gemini**, and **OpenAI**; offline mode supports local Whisper / Breeze-ASR-26 models.
- **4-Language Live UI Switching**
  - Switch the desktop UI instantly between **繁體中文**, **简体中文**, **English**, and **日本語** under **Device → Language** with no restart required.
- **Voice Edit Previous Sentence**
  - Bind any button (e.g. Mute) or double-press the Mic key to revise the sentence you just dictated (e.g. replace a word, delete the last words, clear, or add punctuation) with automatic backspace and replacement.
- **One-Handed Text Selection Mode (Shift Lock)**
  - Toggle selection mode with any button so D-Pad arrows (`← → ↑ ↓`, including hold-repeat) send `Shift + Arrow` to highlight text, automatically exiting on `Del`, `Esc`, `Enter`, copy/paste, macros, or voice capture.
- **Editable Multi-Step Keyboard Macros & Full Button Mapping**
  - Independently map **Single Click / Double Click / Long Press** on every remote button to hotkeys, system actions, app launchers, or multi-step keyboard macros (keys, text, delays).
- **Custom Dictionary & One-Click Full Backup**
  - Add proper nouns, technical terms, and homophone replacements shared by both offline and cloud ASR.
  - Export a full settings backup (`hibiki-backup.json`, optionally including your encrypted Cloud API key) and drop it next to a new Portable build for automatic import on first launch.
- **Dual-Theme Design & Strict Privacy**
  - Features the vector **Hibiki** emblem with **Porcelain Elegance (Light)** and **Nebula Fantasy (Dark)** themes.
  - **Never listens to your PC microphone in the background**: audio is captured strictly over Bluetooth from the remote while you hold the mic button.
  - All settings and API keys stay locally in `%LOCALAPPDATA%\Hibiki\` (or `data\` in Portable mode) with zero telemetry.

---

## System Architecture

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="Hibiki-Remote System Architecture">
</p>

---

## Supported Remotes

- **Google TV Remote (Chromecast G9N9N and compatible models)**
- **Xiaomi Bluetooth Remote 2 Pro (RC003)**
- **Xiaomi Bluetooth Remote 2 (RC001)**

> 💡 Tip: Launch Hibiki-Remote as a standard (non-administrator) user so Windows UIPI does not interfere with Bluetooth remote connectivity.

---

## Quick Start

### Option 1: Portable ZIP (Recommended)

Both portable builds default to **CPU software rendering (0 MB dGPU VRAM, won't wake NVIDIA GPUs)**:

| Edition | Archive | Best For |
| :--- | :--- | :--- |
| **Lite Portable (Recommended)** | `Hibiki-Remote-0.1.2-TW-Lite-Portable.zip` | **Groq / Gemini / OpenAI Cloud AI Voice** or Windows `Win+H` — smallest download, fastest startup |
| **Full Portable (Offline ASR)** | `Hibiki-Remote-0.1.2-TW-Full-Portable.zip` | Running local offline **Breeze-ASR-26 / Whisper** models without internet (also supports Cloud AI) |

1. Download and extract the `.zip` archive from [Releases](https://github.com/rayriderdev/hibiki-remote/releases).
2. Double-click **`Hibiki-Remote.exe`** — the **Hibiki** icon appears in the system tray.
3. Pair your Bluetooth remote in Windows Settings, then open Hibiki from the tray to switch UI language, map buttons, and configure voice output.

> 💡 Advanced: Set `HIBIKI_GPU_RENDER=1` before launch if you prefer Direct3D 11 hardware rendering.

### Option 2: Run from Source (Developers)

Requirements: **Windows 10 / 11 x64**, **Python 3.12+**

```powershell
# 1. Clone and create virtual environment
git clone https://github.com/rayriderdev/hibiki-remote.git
cd hibiki-remote\apps\windows\hibiki
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch Hibiki-Remote
$env:PYTHONPATH = "src"
python -m hibiki
```

### Run Automated Tests

```powershell
cd apps\windows\hibiki
$env:PYTHONPATH = "src"
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest tests.test_taiwan_localization tests.test_privacy_contract -v
```

---

## Local Configuration Files

Runtime settings live in `%LOCALAPPDATA%\Hibiki\` (or `data\` beside the executable in Portable mode; existing configs migrate automatically):

| File | Purpose |
| :--- | :--- |
| `config.json` | Device, UI language, ASR output language, theme & voice mode settings |
| `key_bindings.json` | Single / double / long-press button mappings |
| `macros.json` | Custom multi-step keyboard macros |
| `voice_dictionary.json` | Custom vocabulary & auto-replacement dictionary |
| `cloud_asr_secret.json` | Encrypted local Cloud ASR API key (never upload) |
| `logs\app.log` | Diagnostic logs |

---

## License & Upstream Credits

Licensed under **GNU General Public License v3.0 only (`GPL-3.0-only`)**. See [`LICENSE.md`](./LICENSE.md) for the full text.

**Hibiki-Remote** is derived from and grateful to:

- Upstream project: [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- Original Windows RC003 / ATVV upstream: [`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge) (historical repo [`ZSTDJan/windows-remote-mic-app`](https://github.com/ZSTDJan/windows-remote-mic-app))
- Full attribution, third-party notices, and GPL-3.0 §5(a) modification statements:
  - [`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md)
  - [`COPYRIGHT.md`](./COPYRIGHT.md)
  - [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
