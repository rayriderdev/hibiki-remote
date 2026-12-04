<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI 響 Logo">
</p>

<h1 align="center">HiBiKi AI — 響（Hibiki-Remote）</h1>

<p align="center">
  <strong>Bluetooth テレビリモコンを Windows 用の片手 AI 音声入力・リアルタイム翻訳・テレビ風字幕・ショートカットコントローラーに（v0.1.3）</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <a href="./README.en.md">English</a> ·
  <strong>日本語</strong>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E3%83%9E%E3%83%8B%E3%83%A5%E3%82%A2%E3%83%AB-GitHub%20Pages-A855F7?style=flat-square" alt="オンラインマニュアル"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.3-6D28D9?style=flat-square" alt="Version v0.1.3"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="4言語 UI">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI（響 / Hibiki-Remote）** は、Windows 10 / 11 向けの Bluetooth リモコン操作＆AI 音声入力デスクトップアプリです。オープンソースプロジェクト [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) をベースに機能拡張を行い、Google TV **G9N9N** や Xiaomi Bluetooth リモコン 2 / 2 Pro などの ATVV 対応リモコン 1 本で、片手の AI 音声タイピング・多言語翻訳・テレビ風フローティング字幕・直前文の音声修正・キーボードマクロを実現します。

> 📖 **ビジュアル操作マニュアル**：[GitHub Pages](https://rayriderdev.github.io/hibiki-remote/) で閲覧できるほか、オフライン単一 HTML [響－使用說明書.html](./響－使用說明書.html) としても利用できます。
> 💬 **不具合報告・ご要望**：[GitHub Issues](https://github.com/rayriderdev/hibiki-remote/issues) よりお気軽にご連絡ください。

---

## v0.1.3 の新機能と主な特長

- **視認性を大幅に高めた新 UI（WD-XL Lubrifont・133% 拡大・ホバー説明バブル）**
  - **WD-XL Lubrifont TC** フォントを同梱し、既定 **133%** スケール＆太字を使わないくっきり拡大文字で読みやすく刷新。
  - 補足説明は **`?` ホバー／タッチバブル** に格納し、カーソルを合わせるかタップしたときだけ表示されるすっきりした画面構成に。
  - **デバイス画面の横向きリモコン表示**に加え、**接続状態とバッテリー残量を左下サイドバーに統合**してどの画面でも一目で確認可能。
- **「初回セットアップ」5 ステップガイド（Gemini / Groq 無料 API 取得手順つき）**
  - サイドバーの「初回セットアップ」から、表示言語・Bluetooth ペアリング・サービス起動・無料 API キー取得・音声キー作成まで迷わず完了。
  - **Google Gemini（AI Studio）** と **Groq Console** の無料 API キー取得手順と公式ページへの直通ボタンを内蔵。
- **テレビ風フローティング音声字幕（カーソル未入力時に自動表示）**
  - 「字幕を表示」をオンにすると、テキスト入力カーソルがない画面（動画鑑賞・プレゼン等）で話した内容や翻訳結果を、テレビ字幕のような大きなオーバーレイ文字で画面に表示します（「常に表示」モードも選択可能）。
  - 表示位置（下部／中央／上部）、余白、文字サイズ（20–80px）、フォント、半透明黒背景と不透明度、影、縁取りと色、表示時間を自在にカスタマイズでき、リモコンボタンへの「**字幕オン／オフ**」割り当てにも対応。
- **直接 AI 音声入力・クロス言語翻訳・「出力言語の切替」ボタン**
  - リモコンのマイクボタン長押しで **繁體中文／简体中文／English／日本語／原文** へ直接翻訳・入力。
  - 新機能「**出力言語の切替**」を任意ボタンに割り当てれば、押すたびに出力言語を順番にローテーション（順番と対象言語はカスタマイズ可能）。録音波形バブルにも現在の出力言語バッジを表示します。
- **軽量版から完全版へワンクリック拡張（Lite → Full アドオン）＆ GitHub 最新版チェック**
  - 軽量な **Lite ポータブル版** から始めて、オフライン音声認識が必要になった時だけ設定のスイッチをオンにすれば、GitHub Releases から `Hibiki-Offline-ASR-Addon-0.1.3.zip` を自動取得して **Breeze-ASR-26** オフライン認識へアップグレードできます。
- **Chromecast リモコンのスリープ復帰時・音声自動再接続**
  - アプリ起動時にリモコンがスリープ中でも、ボタンを押して起床した瞬間に音声 GATT チャンネルを自動再接続します。
- **4 言語 UI の即時切替・音声修正・片手選択・厳格なローカルプライバシー**
  - **繁體中文・简体中文・English・日本語** を再起動なしで即時切替。PC マイクのバックグラウンド監視なし・テレメトリ一切なし。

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
| **軽量版（Lite・おすすめ）** | `Hibiki-Remote-0.1.3-TW-Lite-Portable.zip` | **Gemini / Groq / OpenAI クラウド AI 音声** や `Win+H` 向け（最軽量・アプリ内スイッチで完全版へ拡張可能） |
| **オフライン音声エンジン拡張（Addon）** | `Hibiki-Offline-ASR-Addon-0.1.3.zip` | Lite 版のオフライン拡張スイッチ有効化時に自動ダウンロードされるアドオン |
| **完全版（Full）** | `Hibiki-Remote-0.1.3-TW-Full-Portable.zip` | オフライン環境で **Breeze-ASR-26** をローカル実行する方向け |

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
