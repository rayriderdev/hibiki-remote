<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="响 Logo">
</p>

<h1 align="center">響（Hibiki-Remote）</h1>

<p align="center">
  <strong>把蓝牙电视遥控器变成 Windows 的单手 AI 语音输入、实时翻译与快捷控制器（v0.1.2）</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <strong>简体中文</strong> ·
  <a href="./README.en.md">English</a> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E5%9C%A8%E7%BA%BF%E8%AF%B4%E6%98%8E%E4%B9%A6-GitHub%20Pages-A855F7?style=flat-square" alt="在线说明书"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases"><img src="https://img.shields.io/badge/Version-v0.1.2-6D28D9?style=flat-square" alt="Version v0.1.2"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="四语界面">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**「響」（Hibiki-Remote）** 是一款专为 Windows 10 / 11 设计的蓝牙遥控器操控与 AI 语音打字桌面工具，基于开源项目 [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) 深度改造。只需一支支持 ATVV 蓝牙语音的电视遥控器（如 Google TV **G9N9N**、小米蓝牙遥控器 2 / 2 Pro），即可单手完成语音打字、跨语言翻译输入、口说改错字、方向键选字、复制粘贴与多步骤键盘宏。

> 📖 **完整图文使用说明书**：可直接在线浏览 [GitHub Pages 说明书](https://rayriderdev.github.io/hibiki-remote/)，或下载离线单文件 [響－使用說明書.html](./響－使用說明書.html)（支持深浅色切换与打印／导出 PDF）。
> 💬 **问题反馈与建议**：欢迎前往 [Issues](https://github.com/rayriderdev/hibiki-remote/issues) 提交讨论。

---

## 核心特色

- **直出 AI 语音打字与跨语言实时翻译（云端／离线双模式）**
  - 按住遥控器语音键说话，松手后直接输入到当前光标位置；输出语言支持自由切换 **繁體中文／简体中文／English／日本語／原文**。
  - **跨语言口说翻译**：说中文可直接输出英文或日文；说日文可直接输出中文或英文；说英文也可直接输出中文或日文。
  - **录音浮动气泡显示当前输出语种**：按住说话时，屏幕底部波形气泡左侧会同步显示当前输出语种徽章（`繁中` / `简中` / `EN` / `日本語` / `原文`，修正模式显示 `修正·<语种>`），一目了然。
  - 云端模式支持 **Groq**（`whisper-large-v3-turbo`）、**Gemini** 与 **OpenAI**；离线模式支持本地 Whisper／Breeze-ASR-26 模型。
- **四语界面即时切换**
  - 设置界面内置 **繁體中文、简体中文、English、日本語** 四种显示语言，可在「设备 → 语言」一键即时切换，无需重启。
- **语音修改上一句（口说改错字）**
  - 可将任意按键（例如静音键）设为「修正上句」，按下后弹出气泡预览刚输出的句子，接着按住语音键说出修改指令（如「把 A 改成 B」、「删掉最后两个字」、「全部删掉」、「加上感叹号」），自动退格并替换。
  - 结合本地毫秒级规则与云端智能修句（自动备援模型机制）。
- **单手文字选取模式（Shift 锁定）**
  - 可将任意按键设为「文字选取模式」开关；开启后方向键 `← → ↑ ↓`（含长按连发）自动转为 `Shift + 方向键` 框选文字。
  - 按下 `Del`、`Esc`、`Enter`、复制／剪切／粘贴／撤销、宏或启动语音时会自动安全退出，不会卡住 Shift 键。
- **可编辑键盘宏与完整按键映射**
  - 每颗实体按键的 **单击／双击／长按** 均可独立配置为快捷键、系统控制、启动程序或自定义多步骤键盘宏（支持录制、调整顺序与延迟）。
- **常用字字典与完整备份还原**
  - 自定义专有名词、人名、项目代号与常见同音错字替换；支持导出完整配置备份（可选含 API Key），放进新版便携版目录即可自动导入。
- **双主题美学与严格隐私原则**
  - 全新矢量「響」Logo 与 **浅色「瓷白优雅」／深色「星云极光」** 双主题界面，提供实时屏幕气泡状态反馈。
  - **绝不后台监听电脑麦克风**：仅在按下遥控器语音键时通过蓝牙接收遥控器麦克风音频。
  - 所有配置与 API Key 均仅保存于本机 `%LOCALAPPDATA%\Hibiki\`（便携版位于 `data\`），不收集任何遥测数据。

---

## 系统架构与运作流程

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="響（Hibiki-Remote）系统架构与运作流程图">
</p>

---

## 支持的遥控器

- **Google TV 遥控器（Chromecast G9N9N 等兼容型号）**
- **小米蓝牙遥控器 2 Pro（RC003）**
- **小米蓝牙遥控器 2（RC001）**

> 💡 注意：若以「管理员身份」启动应用，可能因 Windows UIPI／权限隔离影响蓝牙遥控器连接，请直接以普通用户权限启动。

---

## 快速开始

### 方式一：下载免安装便携版（推荐）

本项目提供两种免安装便携版本，默认均采用 **CPU 纯软件渲染（不唤醒独立显卡、0 MB VRAM）**：

| 版本 | 文件名 | 适用场景 |
| :--- | :--- | :--- |
| **纯云端精简版（Lite，推荐）** | `Hibiki-Remote-0.1.2-TW-Lite-Portable.zip` | 使用 **Groq / Gemini / OpenAI 云端 AI 语音** 或 Windows `Win+H`，体积最小、下载最快（不含本地离线 Whisper 引擎） |
| **离线完整版（Full）** | `Hibiki-Remote-0.1.2-TW-Full-Portable.zip` | 需要在离线环境下载并运行 **Breeze-ASR-26 本地离线模型**（同时支持云端 AI） |

1. 前往 [Releases](https://github.com/rayriderdev/hibiki-remote/releases) 页面下载对应版本的 `.zip` 压缩包并完整解压。
2. 双击文件夹内的 **`Hibiki-Remote.exe`**，系统托盘会出现 **「響」** 图标。
3. 在 Windows 蓝牙设置中配对你的遥控器后，点击托盘图标即可进行按键映射、语言切换与语音设置。

> 💡 进阶选项：若希望改用 Direct3D 11 硬件加速渲染界面，启动前设置环境变量 `HIBIKI_GPU_RENDER=1` 即可。

### 方式二：从源码启动（开发者）

要求：**Windows 10 / 11 x64**、**Python 3.12+**

```powershell
# 1. 克隆源码并创建虚拟环境
git clone https://github.com/rayriderdev/hibiki-remote.git
cd hibiki-remote\apps\windows\hibiki
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动「響」
$env:PYTHONPATH = "src"
python -m hibiki
```

### 运行自动化测试

```powershell
cd apps\windows\hibiki
$env:PYTHONPATH = "src"
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest tests.test_taiwan_localization tests.test_privacy_contract -v
```

---

## 本机配置文件位置

常规模式运行时配置文件保存于 `%LOCALAPPDATA%\Hibiki\`（便携版保存于同级 `data\`；旧版配置会自动迁移）：

| 文件 | 用途 |
| :--- | :--- |
| `config.json` | 设备连接、界面语言、输出语言、主题外观与语音模式设置 |
| `key_bindings.json` | 各按键单击／双击／长按映射表 |
| `macros.json` | 自定义键盘宏 |
| `voice_dictionary.json` | 常用字字典 |
| `cloud_asr_secret.json` | 云端语音 API Key（仅存本机，请勿上传） |
| `logs\app.log` | 诊断日志 |

---

## 开源许可与上游致谢

本项目以 **GNU General Public License v3.0 only (`GPL-3.0-only`)** 许可发布，完整条款见 [`LICENSE.md`](./LICENSE.md)。

**「響」** 基于以下开源项目改造而成，特此致谢并完整保留上游版权声明：

- 上游项目：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- 原始 Windows RC003／ATVV 上游：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)（历史仓库 [`ZSTDJan/windows-remote-mic-app`](https://github.com/ZSTDJan/windows-remote-mic-app)）
- 详细归属、第三方组件清单与 GPL-3.0 §5(a) 修改说明请参见：
  - [`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md)
  - [`COPYRIGHT.md`](./COPYRIGHT.md)
  - [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
