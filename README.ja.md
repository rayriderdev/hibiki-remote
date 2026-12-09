<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI 響 Logo">
</p>

<h1 align="center">HiBiKi AI — 響（Hibiki-Remote）</h1>

<p align="center">
  <strong>Bluetooth テレビリモコンを Windows 用の片手 AI 音声入力・リアルタイム翻訳・テレビ風字幕・ショートカットコントローラーに（v0.1.4）</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <a href="./README.en.md">English</a> ·
  <strong>日本語</strong>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E3%83%9E%E3%83%8B%E3%83%A5%E3%82%A2%E3%83%AB-GitHub%20Pages-A855F7?style=flat-square" alt="オンラインマニュアル"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.4-6D28D9?style=flat-square" alt="Version v0.1.4"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="4言語 UI">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI（響 / Hibiki-Remote）** は、Windows 10 / 11 向けの Bluetooth リモコン操作＆AI 音声入力デスクトップアプリです。オープンソースプロジェクト [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) をベースに機能拡張を行い、Google TV **G9N9N** や Xiaomi Bluetooth リモコン 2 / 2 Pro などの ATVV 対応リモコン 1 本で、片手の AI 音声タイピング・多言語翻訳・テレビ風フローティング字幕・直前文の音声修正・キーボードマクロを実現します。

> 📖 **ビジュアル操作マニュアル**：[GitHub Pages](https://rayriderdev.github.io/hibiki-remote/) で閲覧できるほか、オフライン単一 HTML [響－使用說明書.html](./響－使用說明書.html) としても利用できます。
> 💬 **不具合報告・ご要望**：[GitHub Issues](https://github.com/rayriderdev/hibiki-remote/issues) よりお気軽にご連絡ください。

---

## v0.1.4 の新機能と主な特長

- **3 段階省電力モード ＋ トレイ赤×オフラインアイコン＆省電力レベル常時表示（v0.1.4 新機能）**
  - 「デバイス → 一般設定」で **省電力モード（オフ／標準／積極）** を選択可能。オフはシステムスリープによる停止を防ぎ最速再接続、標準はバランス重視、積極はリモコン休止後にボタン押下で復帰します。
  - サービス停止やリモコン未接続時はタスクバーアイコンが即座に **グレー＋右下赤×バッジ** に切り替わり、ツールチップ・右クリックメニュー・左下サイドバーに現在の接続状態と省電力レベルを常時表示します。
- **クラウド AI 専用文字起こしモデル対応・プロバイダ別分離＆方言ガイド（v0.1.4 新機能）**
  - Gemini / Groq / OpenAI / カスタムごとに API キーと選択モデルを独立保存（未設定プロバイダが誤って「準備完了」にならないよう修正）。プリセット選択＋カスタム入力対応、設定ダイアログもスクロール対応。
  - 専用文字起こしモデル **Google Gemini `gemini-3.5-transcribe`**・**Groq `whisper-large-v3-turbo` / `whisper-large-v3`** を標準サポートし、方言ガイド（Google は標準中国語向け／広東語は Groq Whisper／台湾語はローカル Breeze-ASR-26 推奨）を内蔵。
- **アイコン主体のすっきりボタン割り当てカード（v0.1.4 新機能）**
  - 引き出し線で実機ボタンを指しているため左端のキー名枠を廃止し、3 列等幅へ整理。シングル `⊙`／ダブル `⊙⊙`／長押しカプセルの線画アイコン、未設定は `—`、無効は進入禁止 `⊘` で直感的に表示します。
- **テレビ風フローティング字幕（20–144px・画面高さ 0%–100%・原文／出力対照表）**
  - 入力カーソルがない画面（動画鑑賞・プレゼン等）で自動表示し、`20–144 px`・高さ比率 `0%–100%`（5% 刻み）・原文と出力の上下対照表示・リアルタイム対照表に対応。
- **133% 高視認性 UI（WD-XL Lubrifont）・初回 5 ステップガイド・Lite → Full アドオン拡張・4 言語即時切替**
  - 軽量な **Lite ポータブル版** から始め、必要に応じて設定スイッチ 1 つで `Hibiki-Offline-ASR-Addon-0.1.4-win64.zip` を自動取得し **Breeze-ASR-26** へアップグレード可能。PC マイク監視なし・テレメトリゼロ。

---

## システム構成と動作フロー

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="HiBiKi AI システム構成図">
</p>

---

## 対応リモコン

- **Google TV リモコン（Chromecast G9N9N および互換機種）**
- **Xiaomi Bluetooth リモコン 2 Pro（RC003）**
- **Xiaomi Bluetooth リモコン 2（RC001）**

> 💡 ヒント：Bluetooth 接続への影響を避けるため、管理者権限ではなく通常ユーザー権限で起動してください。

---

## クイックスタート

### 方法 1：ポータブル版（おすすめ）

既定で **CPU ソフトウェア描画（VRAM 0 MB）** を採用しています：

| エディション | ファイル名 | おすすめ用途 |
| :--- | :--- | :--- |
| **軽量版（Lite・おすすめ）** | `Hibiki-Remote-0.1.4-TW-Lite-Portable.zip` | **Gemini / Groq / OpenAI クラウド AI 音声** や `Win+H` 向け（最軽量・アプリ内スイッチで完全版へ拡張可能） |
| **オフライン音声エンジン拡張（Addon）** | `Hibiki-Offline-ASR-Addon-0.1.4-win64.zip` | Lite 版のオフライン拡張スイッチ有効化時に自動ダウンロードされるアドオン |

1. [最新リリース](https://github.com/rayriderdev/hibiki-remote/releases/latest) から `.zip` をダウンロードして解凍します。
2. **`Hibiki-Remote.exe`** を起動し、サイドバーの **「初回セットアップ」** に沿って設定を完了してください。

### 方法 2：ソースコードから起動（開発者向け）

動作環境：**Windows 10 / 11 x64**、**Python 3.12 以上**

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

## ローカル設定ファイルの保存場所

通常モードでは `%LOCALAPPDATA%\Hibiki\`（ポータブル版は `data\`）に保存されます：

| ファイル | 用途 |
| :--- | :--- |
| `config.json` | デバイス接続・表示言語・出力言語切替・字幕設定・テーマ設定 |
| `key_bindings.json` | 各ボタンの単押し／2 回押し／長押し設定 |
| `macros.json` | カスタムキーボードマクロ |
| `voice_dictionary.json` | ユーザー辞書 |
| `cloud_asr_secret.json` | 暗号化されたローカル API キー（共有厳禁） |
| `logs\app.log` | 診断ログ |

---

## ライセンスと謝辞

本プロジェクトは **GNU General Public License v3.0 only (`GPL-3.0-only`)** のもとで公開されています（[`LICENSE.md`](./LICENSE.md)）。

- 派生元プロジェクト：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- Windows RC003／ATVV 原典：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)
- 同梱フォント：[WD-XL Lubrifont TC](https://fonts.google.com/)（SIL OFL 1.1）
- 帰属表示・通知：[`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md)、[`COPYRIGHT.md`](./COPYRIGHT.md)、[`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
