<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI Logo">
</p>

<h1 align="center">HiBiKi AI — Hibiki-Remote（響）</h1>

<p align="center">
  <strong>Turn a Bluetooth TV remote into a one-handed AI voice typing, real-time translation, TV subtitle & shortcut controller for Windows (v0.1.4)</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <strong>English</strong> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/User%20Manual-GitHub%20Pages-A855F7?style=flat-square" alt="User Manual"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.4-6D28D9?style=flat-square" alt="Version v0.1.4"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-ZH--TW%20%7C%20ZH--CN%20%7C%20EN%20%7C%20JA-7C3AED?style=flat-square" alt="4-Language UI">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI (Hibiki-Remote / 響)** is a Windows 10 / 11 desktop utility that turns any supported ATVV Bluetooth TV remote (such as the Google TV **G9N9N** or Xiaomi Bluetooth Remote 2 / 2 Pro) into a one-handed AI voice-typing, cross-language translation, TV-style floating subtitle, and keyboard-macro controller. Derived from the open-source project [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck), HiBiKi AI adds direct cloud/offline AI dictation, broadcast-style captions, voice revision, one-handed Shift text selection, and full 4-language UI support.

> 📖 **Visual User Manual**: Browse the interactive guide on [GitHub Pages](https://rayriderdev.github.io/hibiki-remote/) or open the standalone [響－使用說明書.html](./響－使用說明書.html) offline.
> 💬 **Issues & Feedback**: Report bugs or feature requests on [GitHub Issues](https://github.com/rayriderdev/hibiki-remote/issues).

---

## What's New in v0.1.4 & Key Features

- **3-Tier Power Saving Mode + Unmistakable Red-X Offline Tray Icon & Live Power Tier Status (New in v0.1.4)**
  - Choose **Power Saving** (**Off / Normal / Aggressive**) under Device → General: **Off** prevents system idle sleep interruption with fastest reconnects; **Normal** balances battery; **Aggressive** sleeps until a physical button press wakes it.
  - Whenever the service stops or the remote disconnects/sleeps, the taskbar tray icon immediately switches to a grey tile with a **vivid red `×` badge**; tray tooltips, right-click menu headers, and the bottom-left sidebar always show both connection state and active power-saving tier.
- **Dedicated Cloud Transcription Models, Per-Provider Isolation & Dialect Guidance (New in v0.1.4)**
  - Separate encrypted API key & model persistence per provider (Gemini / Groq / OpenAI / Custom) — unconfigured providers no longer falsely appear Ready; preset dropdown + custom model input inside a scrollable dialog.
  - Defaults to dedicated transcription models: **Google Gemini `gemini-3.5-transcribe`** and **Groq `whisper-large-v3-turbo` / `whisper-large-v3`**, with inline dialect guidance (Google expects standard Mandarin for Chinese; Groq Whisper excels at Cantonese; local **Breeze-ASR-26** is best for Taiwanese Hokkien).
- **Streamlined Icon-Based Button Mapping Cards (New in v0.1.4)**
  - Removes redundant left keycaps (leader lines already point to each remote button) for wider 3-column cards with vector gesture icons (single `⊙`, double `⊙⊙`, long-press capsule), em-dash `—` for unset, and prohibited `⊘` for disabled slots.
- **TV-Style Floating Subtitles (20–144px, 0%–100% Height Ratio & Original/Output Bilingual Table)**
  - Auto-renders large broadcast captions when no text cursor is active (or in Always mode) with `20–144 px` font size, `0%–100%` screen height ratio (`5%` steps), bilingual original+output view, and a volatile comparison table.
- **High-Legibility 133% UI (`WD-XL Lubrifont TC`), First-Run 5-Step Wizard, Modular Lite → Full Add-on & 4-Language UI**
  - Start with the lightweight **Lite Portable** build and toggle **Offline ASR Engine Add-on** anytime to auto-download `Hibiki-Offline-ASR-Addon-0.1.4-win64.zip` from GitHub Releases; strict local privacy with zero PC mic eavesdropping or telemetry.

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
| **Lite Portable (Recommended)** | `Hibiki-Remote-0.1.4-TW-Lite-Portable.zip` | **Gemini / Groq / OpenAI Cloud AI Voice** or `Win+H` — smallest download; can upgrade in-app to Full via the Offline ASR Add-on switch |
| **Offline ASR Add-on** | `Hibiki-Offline-ASR-Addon-0.1.4-win64.zip` | Auto-downloaded by Lite edition when toggling Offline ASR Engine ON |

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
