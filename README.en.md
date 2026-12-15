<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI Logo">
</p>

<h1 align="center">HiBiKi AI — Hibiki-Remote（響）</h1>

<p align="center">
  <strong>Turn a Bluetooth TV remote into a one-handed real-time streaming AI voice keyboard, translator, TV subtitle display & shortcut controller for Windows</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <strong>English</strong> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/User%20Manual-GitHub%20Pages-A855F7?style=flat-square" alt="User Manual"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.5-6D28D9?style=flat-square" alt="Version v0.1.5"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-ZH--TW%20%7C%20ZH--CN%20%7C%20EN%20%7C%20JA-7C3AED?style=flat-square" alt="4-Language UI">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI (Hibiki-Remote / 響)** is a Windows 10 / 11 desktop utility that turns any supported ATVV Bluetooth TV remote (such as OEM or compatible Google TV **G9N9N**, or Xiaomi Bluetooth Remote 2 / 2 Pro) into a one-handed AI voice-typing, **Gemini Live streaming**, cross-language translation, TV-style floating subtitle, and keyboard-macro controller. Derived from [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck), HiBiKi AI delivers low-latency streaming dictation with full-recording backup, broadcast captions, voice revision, Shift text selection, and full 4-language UI support.

> 📖 **Visual User Manuals**:
> - Interactive 4-language web guide: [GitHub Pages Illustrated Manual](https://rayriderdev.github.io/hibiki-remote/)
> - Offline single-file technical manual: [響－使用說明書.html](./響－使用說明書.html) (4 languages, Light/Dark mode, Print/PDF ready)
> - Remote firmware & long-speech guide: [HiBiKi_AI_遙控器韌體與長語音設定指南.html](./HiBiKi_AI_遙控器韌體與長語音設定指南.html)
>
> 💬 **Issues & Feedback**: Report bugs or feature requests on [GitHub Issues](https://github.com/rayriderdev/hibiki-remote/issues).

---

## Key Features & Latest Highlights

- **Gemini Live WebSocket Streaming (`gemini-transcribe-live-1`) + Dual-Track Full-Recording Fallback**
  - Streams 16 kHz / 16-bit PCM over WebSocket the moment you press the mic button. Enable **Live Interim Subtitle Preview** to see words live on the TV caption overlay while **only finalized text is sent to your cursor**—no flickering backspaces.
  - Dedicated Live controls: **Transcription Mode** (`SMART` punctuation vs. `VERBATIM`), optional **Language Hints (`languageCodes`)**, and automatic injection of your **Custom Dictionary** into `customVocabulary` (up to 1,000 terms).
  - **Dual-Track Buffering (Zero Dropped Words)**: Full raw PCM is simultaneously retained in memory from press to release. If WebSocket fails at startup (handshake timeout, 401/403/429, network error) or disconnects mid-stream / times out on finalize, recording continues uninterrupted and the **complete audio** is automatically handed to your chosen **Fallback Engine** (Gemini REST, Groq, OpenAI/Custom, or local Breeze-ASR-26) with a lightweight toast notice.
- **G9N9N Multi-Firmware Support, “Long Speech Toggle” & Manufacturer/Firmware Guide**
  - Supports both OEM Google Inc. FW 26.5 (~15s hardware capture cap) and compatible non-OEM remotes with no capture cap (e.g., `zhuhai_jieli`), handling 1B/3B BLE HID reports, hardware `AUDIO_STOP` (`00 02`), and rapid-press deadlock prevention.
  - New mappable **Long Speech Toggle** action (press once to start, press again to stop); the Device page displays the active remote's **manufacturer & firmware** right below the remote photo with a direct link to the Firmware & Long-Speech Guide.
- **Corner Circular Countdown Ring + Zero-Flicker Bubble / Subtitle Auto-Dodge**
  - Displays a top-most counterclockwise circular countdown timer in the bottom-right corner whenever an active capture cap applies (turns amber at `<=5s`, red at `<=3s`); automatically hidden for unlimited non-OEM remotes, Xiaomi remotes, or local mic in short-speech mode.
  - Voice status bubbles always stay strictly above TV subtitles and automatically shift up/down to dodge active captions without flickering, while filtering symbol-only ASR noise.
- **Universal BLE GATT & Firmware Tester + Custom Mapping**
  - Inspect any Bluetooth remote's DIS metadata (Manufacturer, Model, FW/HW/SW rev, PnP `VID:PID:REV`), Battery, BLE HID (`0x1812`), and ATVV / Generic GATT voice notifications, send custom hex commands, and configure custom key mappings.
- **Dedicated Cloud Transcription Models, Per-Provider Isolation & Dialect Guidance**
  - Separate Windows DPAPI-encrypted API key & model storage per provider (Gemini / Groq / OpenAI / Custom) with preset dropdowns + custom model input.
  - Built-in dialect tips: **Google Gemini** excels at Standard Mandarin, English, Japanese & translation; **Groq `whisper-large-v3-turbo`** excels at **Cantonese**; offline **Breeze-ASR-26** excels at **Taiwanese Hokkien**.
- **TV-Style Floating Subtitles (20–144px, 0%–100% Height Ratio & Bilingual Comparison Table)**
  - Auto-renders click-through broadcast captions when no text cursor is active (or in Always Show mode), supporting `20–144 px` sizing, `0%–100%` screen height (`5%` steps), bilingual original + translated display, and a live comparison table.
- **3-Tier Power Saving, Red-X Offline Tray Icon, Streamlined Top-Bar Theme & Modular Lite → Full Upgrade**
  - **Power Saving (Off / Normal / Aggressive)** paired with an unmistakable **grey + red `×` tray badge** whenever disconnected/stopped. Theme switcher lives in the top title bar; toggle **Offline ASR Add-on** anytime to download **Breeze-ASR-26**; zero PC mic eavesdropping and zero telemetry.

---

## System Architecture

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="HiBiKi AI System Architecture">
</p>

---

## Supported Remotes

- **Google TV Remote (OEM Chromecast G9N9N FW 26.5 & compatible models)**
- **Xiaomi Bluetooth Remote 2 Pro (RC003)**
- **Xiaomi Bluetooth Remote 2 (RC001)**
- **Other BLE Remotes**: Inspectable and mappable via the built-in BLE GATT & Firmware Tester

> 💡 Tip: Launch HiBiKi AI as a standard (non-administrator) user so Windows UIPI does not interfere with Bluetooth remote connectivity.

---

## Quick Start

### Option 1: Portable ZIP (Recommended)

Defaults to **CPU software rendering (0 MB dGPU VRAM, won't wake NVIDIA GPUs)**:

| Edition | Archive | Best For |
| :--- | :--- | :--- |
| **Lite Portable (Recommended)** | `Hibiki-Remote-0.1.5-TW-Lite-Portable.zip` | **Gemini Live / Gemini / Groq / OpenAI Cloud AI Voice** or `Win+H` — smallest download; upgrade in-app to Full via the Offline ASR Add-on switch |
| **Offline ASR Add-on** | `Hibiki-Offline-ASR-Addon-0.1.5-win64.zip` | Auto-downloaded by Lite edition when toggling Offline ASR Engine ON |

1. Download and extract the `.zip` archive from [Latest Release](https://github.com/rayriderdev/hibiki-remote/releases/latest).
2. Double-click **`Hibiki-Remote.exe`** — the **Hibiki** icon appears in the system tray.
3. Open **First-Run Setup** in the sidebar to complete the 5-step checklist in minutes.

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
| `config.json` | Device, UI language, output language cycle, Live streaming & fallback engine, subtitle style, power mode & voice settings |
| `key_bindings.json` | Single / double / long-press button mappings |
| `macros.json` | Custom multi-step keyboard macros |
| `voice_dictionary.json` | Custom vocabulary & auto-replacement dictionary (auto-injected into Gemini Live `customVocabulary`) |
| `cloud_asr_secret.json` | DPAPI-encrypted local Cloud ASR API keys (never upload) |
| `logs\app.log` | Diagnostic logs |

---

## License & Upstream Credits

Licensed under **GNU General Public License v3.0 only (`GPL-3.0-only`)**. See [`LICENSE.md`](./LICENSE.md).

- Upstream project: [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- Original Windows RC003 / ATVV upstream: [`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)
- G9N9N firmware compatibility reference: [`zfdang/remote-buddy`](https://github.com/zfdang/remote-buddy)
- Bundled UI font: [WD-XL Lubrifont TC](https://fonts.google.com/) (SIL OFL 1.1)
- Full attribution & notices: [`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md), [`COPYRIGHT.md`](./COPYRIGHT.md), [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
