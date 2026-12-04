<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI Logo">
</p>

<h1 align="center">HiBiKi AI — Hibiki-Remote（響）</h1>

<p align="center">
  <strong>Turn a Bluetooth TV remote into a one-handed AI voice typing, real-time translation, TV subtitle & shortcut controller for Windows (v0.1.3)</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <strong>English</strong> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/User%20Manual-GitHub%20Pages-A855F7?style=flat-square" alt="User Manual"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.3-6D28D9?style=flat-square" alt="Version v0.1.3"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-ZH--TW%20%7C%20ZH--CN%20%7C%20EN%20%7C%20JA-7C3AED?style=flat-square" alt="4-Language UI">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI (Hibiki-Remote / 響)** is a Windows 10 / 11 desktop utility that turns any supported ATVV Bluetooth TV remote (such as the Google TV **G9N9N** or Xiaomi Bluetooth Remote 2 / 2 Pro) into a one-handed AI voice-typing, cross-language translation, TV-style floating subtitle, and keyboard-macro controller. Derived from the open-source project [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck), HiBiKi AI adds direct cloud/offline AI dictation, broadcast-style captions, voice revision, one-handed Shift text selection, and full 4-language UI support.

> 📖 **Visual User Manual**: Browse the interactive guide on [GitHub Pages](https://rayriderdev.github.io/hibiki-remote/) or open the standalone [響－使用說明書.html](./響－使用說明書.html) offline.
> 💬 **Issues & Feedback**: Report bugs or feature requests on [GitHub Issues](https://github.com/rayriderdev/hibiki-remote/issues).

---

## What's New in v0.1.3 & Key Features

- **High-Legibility UI Refresh (`WD-XL Lubrifont TC`, 133% Scale & Hover/Touch Info Bubbles)**
  - Bundles **WD-XL Lubrifont TC** at **133%** default Windows UI scale with enlarged, crisp non-bold option labels for effortless readability.
  - Non-essential static descriptions are tucked into clean **`?` hover/touch info bubbles**, keeping every settings page uncluttered.
  - Redesigned **Device** hero card showcases the remote horizontally, while **remote connection status and battery gauge are unified in the bottom-left sidebar** across all pages.
- **First-Run Setup Wizard (`首次啟動`) with Gemini & Groq Free API Guides**
  - A dedicated 5-step sidebar checklist walks first-time users through UI language, Bluetooth pairing, service startup, Cloud AI setup, and one-click voice key binding.
  - Includes built-in step-by-step instructions and direct links to obtain free API keys from **Google AI Studio (Gemini)** and **Groq Console**.
- **TV-Style Floating Voice Subtitles (`Open Subtitles`)**
  - When enabled and no active editable text cursor is detected (or in Always mode), spoken/translated text renders as large broadcast-style on-screen captions without sending stray keystrokes.
  - Fully customizable: position (bottom / center / top), margin, font size (20–80px), font family, rounded semi-transparent black backdrop & opacity, drop shadow, circular outline stroke & color, auto-hide duration, live preview, plus a bindable **Toggle Subtitles** remote button action.
- **Direct AI Voice Typing, Cross-Language Translation & Output Language Cycling**
  - Hold the remote mic button to speak and release to type directly at your cursor — supporting **Traditional Chinese, Simplified Chinese, English, Japanese, and Original** output.
  - New **Output Language Cycle** button action switches target output language with a single remote click (customizable cycle order & enabled languages), while the floating recording bubble displays the active output language badge (`繁中` / `简中` / `EN` / `日本語` / `原文`).
- **Modular Lite → Full Offline ASR Add-on & GitHub Latest Release Updater**
  - Start with the lightweight **Lite Portable** build; toggle **Offline ASR Engine Add-on** in Voice Settings anytime to download `Hibiki-Offline-ASR-Addon-0.1.3.zip` directly from GitHub Releases and unlock offline **Breeze-ASR-26** transcription.
  - Built-in updater checks GitHub `/releases/latest` with SHA-256 verification.
- **Chromecast Remote Wake Auto-Recovery**
  - Automatically retries Chromecast voice GATT initialization as soon as a sleeping remote wakes up or any button is pressed, plus fast clean shutdown when asleep.
- **Voice Edit Previous Sentence, One-Handed Shift Selection, Macros, Dictionary & Strict Privacy**
  - Complete 4-language live UI (`繁體中文`, `简体中文`, `English`, `日本語`), never listens to your PC mic in the background, and stores all config & encrypted keys strictly locally with zero telemetry.

---

## System Architecture

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="HiBiKi AI System Architecture">
</p>

---

## Supported Remotes

- **Google TV Remote (Chromecast G9N9N and compatible models)**
- **Xiaomi Bluetooth Remote 2 Pro (RC003)**
- **Xiaomi Bluetooth Remote 2 (RC001)**

> 💡 Tip: Launch HiBiKi AI as a standard (non-administrator) user so Windows UIPI does not interfere with Bluetooth remote connectivity.

---

## Quick Start

### Option 1: Portable ZIP (Recommended)

Defaults to **CPU software rendering (0 MB dGPU VRAM, won't wake NVIDIA GPUs)**:

| Edition | Archive | Best For |
| :--- | :--- | :--- |
| **Lite Portable (Recommended)** | `Hibiki-Remote-0.1.3-TW-Lite-Portable.zip` | **Gemini / Groq / OpenAI Cloud AI Voice** or `Win+H` — smallest download; can upgrade in-app to Full via the Offline ASR Add-on switch |
| **Offline ASR Add-on** | `Hibiki-Offline-ASR-Addon-0.1.3.zip` | Auto-downloaded by Lite edition when toggling Offline ASR Engine ON |
| **Full Portable (Offline ASR)** | `Hibiki-Remote-0.1.3-TW-Full-Portable.zip` | Pre-bundled offline ASR runtime for air-gapped / offline Breeze-ASR-26 setups |

1. Download and extract the `.zip` archive from [Latest Release](https://github.com/rayriderdev/hibiki-remote/releases/latest).
2. Double-click **`Hibiki-Remote.exe`** — the **Hibiki** icon appears in the system tray.
3. Open **First-Run Setup** in the sidebar to complete the 5-step setup in minutes.

### Option 2: Run from Source (Developers)

Requirements: **Windows 10 / 11 x64**, **Python 3.12+**

```powershell
git clone https://github.com/rayriderdev/hibiki-remote.git
cd hibiki-remote\apps\windows\hibiki
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH = "src"
python -m hibiki
```

---

## Local Configuration Files

Stored in `%LOCALAPPDATA%\Hibiki\` (or `data\` beside the executable in Portable mode):

| File | Purpose |
| :--- | :--- |
| `config.json` | Device, UI language, output language cycle, subtitle style, theme & voice settings |
| `key_bindings.json` | Single / double / long-press button mappings |
| `macros.json` | Custom multi-step keyboard macros |
| `voice_dictionary.json` | Custom vocabulary & auto-replacement dictionary |
| `cloud_asr_secret.json` | Encrypted local Cloud ASR API key (never upload) |
| `logs\app.log` | Diagnostic logs |

---

## License & Upstream Credits

Licensed under **GNU General Public License v3.0 only (`GPL-3.0-only`)**. See [`LICENSE.md`](./LICENSE.md).

- Upstream project: [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- Original Windows RC003 / ATVV upstream: [`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)
- Bundled UI font: [WD-XL Lubrifont TC](https://fonts.google.com/) (SIL OFL 1.1)
- Full attribution & notices: [`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md), [`COPYRIGHT.md`](./COPYRIGHT.md), [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
