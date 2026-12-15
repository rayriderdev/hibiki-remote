<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI 響 Logo">
</p>

<h1 align="center">HiBiKi AI — 響（Hibiki-Remote）</h1>

<p align="center">
  <strong>Bluetooth テレビリモコンを Windows 用の片手 AI リアルタイムストリーミング音声入力・翻訳・テレビ風字幕・ショートカットコントローラーに</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <a href="./README.en.md">English</a> ·
  <strong>日本語</strong>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E3%83%9E%E3%83%8B%E3%83%A5%E3%82%A2%E3%83%AB-GitHub%20Pages-A855F7?style=flat-square" alt="オンラインマニュアル"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.5-6D28D9?style=flat-square" alt="Version v0.1.5"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="4言語 UI">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI（響 / Hibiki-Remote）** は、Windows 10 / 11 向けの Bluetooth リモコン操作＆AI 音声入力デスクトップアプリです。オープンソースプロジェクト [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) をベースに機能拡張を行い、Google TV **G9N9N**（純正・互換機種）や Xiaomi Bluetooth リモコン 2 / 2 Pro などの ATVV 対応リモコン 1 本で、**Gemini Live リアルタイムストリーミング音声入力**・完全録音バックアップ・多言語翻訳・テレビ風フローティング字幕・直前文の音声修正・キーボードマクロを実現します。

> 📖 **ビジュアル操作マニュアル**：
> - オンライン 4 言語対話マニュアル：[GitHub Pages 図解マニュアル](https://rayriderdev.github.io/hibiki-remote/)
> - オフライン単一 HTML 技術マニュアル：[響－使用說明書.html](./響－使用說明書.html)（4言語・ダーク/ライト切替・印刷/PDF対応）
> - リモコンファームウェア＆長音声ガイド：[HiBiKi_AI_遙控器韌體與長語音設定指南.html](./HiBiKi_AI_遙控器韌體與長語音設定指南.html)
>
> 💬 **不具合報告・ご要望**：[GitHub Issues](https://github.com/rayriderdev/hibiki-remote/issues) よりお気軽にご連絡ください。

---

## 主な特長と最新アップデート

- **Gemini Live WebSocket ストリーミング文字起こし（`gemini-transcribe-live-1`）＋ デュアルトラック完全録音フォールバック**
  - 音声ボタンを押した瞬間に WebSocket 接続して 16 kHz PCM をリアルタイム送信。「Live リアルタイム字幕プレビュー」をオンにすれば話しながらテレビ字幕へ途中結果を表示しつつ、**カーソルへは最終確定文のみ入力**するためチラつきません。
  - **Live 専用設定**：文字起こしモード（`SMART` 句読点整形／`VERBATIM` 逐語出力）、言語ヒント（`languageCodes`）、ユーザー辞書を最大 1,000 語まで `customVocabulary` へ自動注入。
  - **絶対に言葉を落とさない二重バッファ**：ストリーミング中もローカルメモリに最初から最後まで完全な PCM を保持。起動時エラーや途中切断・タイムアウトが発生しても録音を止めず、離した時点で**バックアップエンジン**（Gemini REST / Groq / OpenAI / カスタム / オフライン Breeze-ASR-26）へ全音声を自動引き継ぎして完了させます。
- **G9N9N 複数ファームウェア対応・「長音声トグル」＆メーカー／ファームウェアガイド**
  - 純正 Google Inc. FW 26.5（15 秒ハードウェア上限あり）と上限のない互換リモコン（`zhuhai_jieli` 等）の双方に対応。1B/3B BLE HID レポート、ハードウェア `AUDIO_STOP`（`00 02`）、連打デッドロック防止を実装。
  - 任意のボタンに割り当てられる **「長音声トグル（開始／停止切替）」** を追加。デバイス画面のリモコン直下に現在の**メーカー・ファームウェア情報**とガイドリンクを表示します。
- **画面隅のリング型カウントダウンタイマー ＋ 字幕・バブルの非重複スマート回避**
  - 録音上限がある純正リモコンや長音声モード時に画面右下最前面へ**反時計回りのカウントダウンリング**を表示（残り 5 秒でアンバー、3 秒で赤）。上限のない互換リモコンや PC マイクの短音声時は自動で非表示になります。
  - 音声バブルは常にテレビ字幕より前面を維持しつつ、重ならない位置へ自動で上下回避（チラつきゼロ）。記号のみの誤認識ノイズも自動フィルタします。
- **汎用 BLE GATT／ファームウェア検証ツール＆カスタムボタン割り当て**
  - 任意の Bluetooth リモコンの DIS 情報（メーカー・型番・FW/HW/SW・PnP `VID:PID:REV`）、バッテリー、BLE HID (`0x1812`)、ATVV／汎用 GATT 音声通知を検査し、カスタム Hex 送信や独自マッピングを行えます。
- **クラウド AI 専用文字起こしモデル・プロバイダ別分離＆方言ガイド**
  - Gemini / Groq / OpenAI / カスタムごとに API キーと選択モデルを Windows DPAPI で独立保存。**日本語・英語・標準中国語と翻訳は Gemini**、**広東語は Groq `whisper-large-v3-turbo`**、**台湾語はローカル Breeze-ASR-26** を推奨ガイド付きで選べます。
- **テレビ風フローティング字幕（20–144px・画面高さ 0%–100%・原文／出力対照表）**
  - 入力カーソルがない画面で自動表示し、`20–144 px`・高さ比率 `0%–100%`（5% 刻み）・原文＋出力の上下対照表示・リアルタイム対照表に対応。
- **3 段階省電力モード ＋ トレイ赤×オフラインアイコン・上部テーマ切替・Lite → Full アドオン拡張**
  - **省電力モード（オフ／標準／積極）** と切断時の**グレー＋右下赤×トレイアイコン**を搭載。テーマ切替はタイトルバーへ配置し、必要なときだけ **Breeze-ASR-26** をワンクリック追加可能。PC マイク監視なし・テレメトリゼロ。

---

## システム構成と動作フロー

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="HiBiKi AI システム構成図">
</p>

---

## 対応リモコン

- **Google TV リモコン（純正 Chromecast G9N9N FW 26.5 および互換機種）**
- **Xiaomi Bluetooth リモコン 2 Pro（RC003）**
- **Xiaomi Bluetooth リモコン 2（RC001）**
- **その他の Bluetooth リモコン**：内蔵 BLE GATT 検証ツールで解析・カスタム割り当て可能

> 💡 ヒント：Bluetooth 接続への影響を避けるため、管理者権限ではなく通常ユーザー権限で起動してください。

---

## クイックスタート

### 方法 1：ポータブル版（おすすめ）

既定で **CPU ソフトウェア描画（VRAM 0 MB）** を採用しています：

| エディション | ファイル名 | おすすめ用途 |
| :--- | :--- | :--- |
| **軽量版（Lite・おすすめ）** | `Hibiki-Remote-0.1.5-TW-Lite-Portable.zip` | **Gemini Live / Gemini / Groq / OpenAI クラウド AI 音声** や `Win+H` 向け（最軽量・アプリ内スイッチで完全版へ拡張可能） |
| **オフライン音声エンジン拡張（Addon）** | `Hibiki-Offline-ASR-Addon-0.1.5-win64.zip` | Lite 版のオフライン拡張スイッチ有効化時に自動ダウンロードされるアドオン |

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
| `config.json` | デバイス接続・表示言語・出力言語切替・Live ストリーミング＆バックアップ設定・字幕設定・省電力モード |
| `key_bindings.json` | 各ボタンの単押し／2 回押し／長押し設定 |
| `macros.json` | カスタムキーボードマクロ |
| `voice_dictionary.json` | ユーザー辞書（Gemini Live `customVocabulary` へ自動連携） |
| `cloud_asr_secret.json` | DPAPI 暗号化されたローカル API キー（共有厳禁） |
| `logs\app.log` | 診断ログ |

---

## ライセンスと謝辞

本プロジェクトは **GNU General Public License v3.0 only (`GPL-3.0-only`)** のもとで公開されています（[`LICENSE.md`](./LICENSE.md)）。

- 派生元プロジェクト：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- Windows RC003／ATVV 原典：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)
- G9N9N ファームウェア互換参考：[`zfdang/remote-buddy`](https://github.com/zfdang/remote-buddy)
- 同梱フォント：[WD-XL Lubrifont TC](https://fonts.google.com/)（SIL OFL 1.1）
- 帰属表示・通知：[`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md)、[`COPYRIGHT.md`](./COPYRIGHT.md)、[`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
