<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="響 Logo">
</p>

<h1 align="center">響（Hibiki-Remote）</h1>

<p align="center">
  <strong>Bluetooth テレビリモコンを Windows 用の片手 AI 音声入力・リアルタイム翻訳・ショートカットコントローラーに（v0.1.2）</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <a href="./README.en.md">English</a> ·
  <strong>日本語</strong>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E3%83%9E%E3%83%8B%E3%83%A5%E3%82%A2%E3%83%AB-GitHub%20Pages-A855F7?style=flat-square" alt="オンラインマニュアル"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases"><img src="https://img.shields.io/badge/Version-v0.1.2-6D28D9?style=flat-square" alt="Version v0.1.2"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="4言語 UI">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**「響」（Hibiki-Remote）** は、Windows 10 / 11 向けの Bluetooth リモコン操作＆AI 音声入力デスクトップアプリです。オープンソースプロジェクト [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) をベースに機能拡張を行い、Google TV **G9N9N** や Xiaomi Bluetooth リモコン 2 / 2 Pro などの ATVV 対応リモコン 1 本で、片手の AI 音声タイピング・多言語翻訳入力・直前文の音声修正・方向キー選択・複数ステップのキーボードマクロを実現します。

> 📖 **ビジュアル操作マニュアル**：[GitHub Pages](https://rayriderdev.github.io/hibiki-remote/) で閲覧できるほか、オフライン単一 HTML [響－使用說明書.html](./響－使用說明書.html) としても利用できます。
> 💬 **不具合報告・ご要望**：[GitHub Issues](https://github.com/rayriderdev/hibiki-remote/issues) よりお気軽にご連絡ください。

---

## 主な機能

- **直接 AI 音声入力＆クロス言語リアルタイム翻訳（クラウド／オフライン両対応）**
  - リモコンのマイクボタンを長押しして話し、離すだけで現在のカーソル位置へ直接テキスト入力（仮想マイク不要）。
  - 出力言語は **繁體中文／简体中文／English／日本語／原文** から自由に選択できます。
  - **多言語翻訳入力に対応**：中国語で話して英語や日本語を出力、日本語で話して中国語や英語を出力、英語で話して中国語や日本語を出力できます。
  - **録音バブルに現在の出力言語バッジを表示**：録音中に画面下部の波形バブル左側に現在の出力言語（`繁中` / `简中` / `EN` / `日本語` / `原文`、修正モード時は `修正·<言語>`）が表示されるため、出力言語の誤操作を防ぎます。
  - クラウドは **Groq**（`whisper-large-v3-turbo`）・**Gemini**・**OpenAI** に対応し、オフラインはローカル Whisper／Breeze-ASR-26 モデルに対応します。
- **4 言語 UI のリアルタイム切替**
  - 「デバイス → 言語」から **繁體中文・简体中文・English・日本語** を再起動なしで即座に切り替えられます。
- **直前の文を音声で修正**
  - 任意のボタン（ミュートキーなど）やマイクキー 2 回押しで修正モードに入り、直前に入力した文を音声指示で訂正・削除・置換できます。
- **片手テキスト選択モード（Shift ロック）**
  - 任意のボタンで選択モードを ON にすると、十字キー `← → ↑ ↓`（長押しリピート対応）が `Shift + 方向キー` として動作し、`Del` / `Esc` / `Enter` / コピー・貼付・マクロ実行時に自動解除されます。
- **編集可能なキーボードマクロ＆自由なボタン割り当て**
  - 各物理ボタンの **単押し／2 回押し／長押し** にショートカット、システム操作、アプリ起動、複数ステップのキーボードマクロ（キー・文字入力・待機）を自由に割り当て可能。
- **ユーザー辞書＆完全バックアップ復元**
  - 固有名詞や誤認識の自動置換ルールを登録可能。マクロ・辞書・音声設定（任意で API キー含む）を 1 つの `hibiki-backup.json` に書き出し、新版フォルダに置くだけで自動復元できます。
- **2 つのデザインテーマ＆徹底したプライバシー保護**
  - ライト「Porcelain Elegance」／ダーク「Nebula Fantasy」テーマとリアルタイム画面バブル通知を搭載。
  - **PC マイクのバックグラウンド監視は一切行いません**：リモコンのマイクキー押下時のみ Bluetooth 経由で音声を受信します。
  - 設定と API キーはすべてローカルの `%LOCALAPPDATA%\Hibiki\`（ポータブル版は `data\`）のみに保存され、テレメトリ送信はありません。

---

## システム構成と動作フロー

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="響（Hibiki-Remote）システム構成図">
</p>

---

## 対応リモコン

- **Google TV リモコン（Chromecast G9N9N および互換機種）**
- **Xiaomi Bluetooth リモコン 2 Pro（RC003）**
- **Xiaomi Bluetooth リモコン 2（RC001）**

> 💡 ヒント：管理者権限で起動すると Windows UIPI の影響で Bluetooth リモコン接続に支障が出る場合があるため、通常ユーザー権限のまま起動してください。

---

## クイックスタート

### 方法 1：インストール不要のポータブル版（おすすめ）

ポータブル版はどちらも **CPU ソフトウェア描画（dGPU を起動せず VRAM 0 MB）** が既定です：

| エディション | ファイル名 | おすすめ用途 |
| :--- | :--- | :--- |
| **クラウド軽量版（Lite・おすすめ）** | `Hibiki-Remote-0.1.2-TW-Lite-Portable.zip` | **Groq / Gemini / OpenAI クラウド AI 音声** や Windows `Win+H` を利用する方向け（最軽量） |
| **オフライン完全版（Full）** | `Hibiki-Remote-0.1.2-TW-Full-Portable.zip` | オフライン環境で **Breeze-ASR-26 / Whisper** モデルをローカル実行したい方向け（クラウド AI にも対応） |

1. [Releases](https://github.com/rayriderdev/hibiki-remote/releases) から `.zip` をダウンロードして解凍します。
2. **`Hibiki-Remote.exe`** を起動すると、タスクトレイに **「響」** アイコンが表示されます。
3. Windows の Bluetooth 設定でリモコンをペアリングし、トレイから設定画面を開いて表示言語・ボタン配置・出力言語を設定してください。

> 💡 上級者向け：Direct3D 11 ハードウェア描画を使いたい場合は起動前に環境変数 `HIBIKI_GPU_RENDER=1` を設定してください。

### 方法 2：ソースコードから起動（開発者向け）

動作環境：**Windows 10 / 11 x64**、**Python 3.12 以上**

```powershell
# 1. リポジトリを取得して仮想環境を作成
git clone https://github.com/rayriderdev/hibiki-remote.git
cd hibiki-remote\apps\windows\hibiki
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. 依存パッケージをインストール
pip install -r requirements.txt

# 3. 起動
$env:PYTHONPATH = "src"
python -m hibiki
```

### 自動テストの実行

```powershell
cd apps\windows\hibiki
$env:PYTHONPATH = "src"
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest tests.test_taiwan_localization tests.test_privacy_contract -v
```

---

## ローカル設定ファイルの保存場所

通常モードでは `%LOCALAPPDATA%\Hibiki\`（ポータブル版は実行ファイル横の `data\`）に保存されます：

| ファイル | 用途 |
| :--- | :--- |
| `config.json` | デバイス接続・表示言語・出力言語・テーマ・音声モード設定 |
| `key_bindings.json` | 各ボタンの単押し／2 回押し／長押し設定 |
| `macros.json` | カスタムキーボードマクロ |
| `voice_dictionary.json` | ユーザー辞書 |
| `cloud_asr_secret.json` | 暗号化されたローカル API キー（共有厳禁） |
| `logs\app.log` | 診断ログ |

---

## ライセンスと謝辞

本プロジェクトは **GNU General Public License v3.0 only (`GPL-3.0-only`)** のもとで公開されています（詳細は [`LICENSE.md`](./LICENSE.md)）。

以下のオープンソースプロジェクトに深く感謝いたします：

- 派生元プロジェクト：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- Windows RC003／ATVV 実装の原典：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)（旧リポジトリ [`ZSTDJan/windows-remote-mic-app`](https://github.com/ZSTDJan/windows-remote-mic-app)）
- 帰属表示・サードパーティ通知・GPL-3.0 §5(a) 変更声明：
  - [`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md)
  - [`COPYRIGHT.md`](./COPYRIGHT.md)
  - [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
