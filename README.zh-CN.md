<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI 响 Logo">
</p>

<h1 align="center">HiBiKi AI — 響（Hibiki-Remote）</h1>

<p align="center">
  <strong>把蓝牙电视遥控器变成 Windows 的单手 AI 语音输入、实时翻译、电视大字字幕与快捷控制器（v0.1.4）</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <strong>简体中文</strong> ·
  <a href="./README.en.md">English</a> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E5%9C%A8%E7%BA%BF%E8%AF%B4%E6%98%8E%E4%B9%A6-GitHub%20Pages-A855F7?style=flat-square" alt="在线说明书"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.4-6D28D9?style=flat-square" alt="Version v0.1.4"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="四语界面">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI（響 / Hibiki-Remote）** 是一款专为 Windows 10 / 11 设计的蓝牙遥控器操控与 AI 语音打字桌面工具，基于开源项目 [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) 深度改造。只需一支支持 ATVV 蓝牙语音的电视遥控器（如 Google TV **G9N9N**、小米蓝牙遥控器 2 / 2 Pro），即可单手完成跨语言 AI 语音打字、无光标电视大字字幕、口说改错字、方向键选字与多步骤键盘宏。

> 📖 **完整图文使用说明书**：可直接在线浏览 [GitHub Pages 说明书](https://rayriderdev.github.io/hibiki-remote/)，或下载离线单文件 [響－使用說明書.html](./響－使用說明書.html)（支持深浅色切换与打印／导出 PDF）。
> 💬 **问题反馈与建议**：欢迎前往 [Issues](https://github.com/rayriderdev/hibiki-remote/issues) 提交讨论。

---

## v0.1.4 焦点更新与核心特色

- **三段节能模式 ＋ 系统托盘红叉离线图标＆省电档位实时提示（v0.1.4 新增）**
  - 「设备页 → 通用设置」新增**节电模式**（**不节能 / 普通 / 积极**）：不节能可防系统休眠断服并加快重连；普通兼顾续航；积极省电在遥控器休眠后按键再唤醒。
  - **托盘图标一眼辨识**：服务停止或遥控器未连接时，任务栏图标立即显示灰阶＋右下角**鲜红白 `×` 标章**；悬停提示、右键菜单与侧边栏同步显示连接状态与当前省电档位。
- **云端 AI 专用转录模型整合、逐供应商隔离与方言提示（v0.1.4 新增）**
  - 各供应商（Gemini / Groq / OpenAI / 自定义）**独立保存 API Key 与模型**，未填密钥不再误显示「已就绪」；提供**预设下拉菜单＋自定义模型输入**，语音弹窗支持滚动不截断。
  - 支持专用转录模型：**Google Gemini 默认 `gemini-3.5-transcribe`**、**Groq 默认 `whisper-large-v3-turbo` / `whisper-large-v3`**，并内置**方言说明**（Google 模型中文以标准国语为主；广东话推荐 Groq Whisper；台语推荐本地 Breeze-ASR-26）。
- **精简按键映射页卡片（v0.1.4 新增）**
  - 取消卡片最左侧键名格（由引导线指向实体按钮），改为 3 栏等宽；手势改用线条图标（单击 `⊙`／双击 `⊙⊙`／长按胶囊条）、未设置显示 `—`、停用显示禁止通行标志 `⊘`。
- **电视风格浮动字幕（20–144px、0%–100% 高度比例、原文/输出对照表）**
  - 无光标时自动显示电视大字字幕，支持 `20–144 px` 字号、屏幕高度比例 `0%–100%`（`5%` 步进）、原文与输出双语对照及实时对照表。
- **WD-XL Lubrifont 133% 高可读界面、首次启动 5 步引导、Lite 一键外挂升级 Full 与四语实时切换**
  - 从轻量 **Lite 便携版**起步，需要离线识别时开启开关即可自动下载 `Hibiki-Offline-ASR-Addon-0.1.4-win64.zip` 启用 **Breeze-ASR-26**；绝不后台监听电脑麦克风，零遥测。

---

## 系统架构与运作流程

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="HiBiKi AI 響（Hibiki-Remote）系统架构与运作流程图">
</p>

---

## 支持的遥控器

- **Google TV 遥控器（Chromecast G9N9N 等兼容型号）**
- **小米蓝牙遥控器 2 Pro（RC003）**
- **小米蓝牙遥控器 2（RC001）**

> 💡 注意：请以普通用户权限启动主程序，避免以管理员身份运行影响蓝牙连接。

---

## 快速开始

### 方式一：下载免安装便携版（推荐）

默认采用 **CPU 纯软件渲染（不唤醒独立显卡、0 MB VRAM）**：

| 版本 | 文件名 | 适用场景 |
| :--- | :--- | :--- |
| **纯云端精简版（Lite，推荐）** | `Hibiki-Remote-0.1.4-TW-Lite-Portable.zip` | 使用 **Gemini / Groq / OpenAI 云端 AI 语音** 或 Windows `Win+H`，体积最小；需要离线识别时可在程序内一键下载离线引擎外挂升级 |
| **离线语音引擎外挂（Addon）** | `Hibiki-Offline-ASR-Addon-0.1.4-win64.zip` | 供 Lite 版程序内自动下载合并使用，升级后即可离线运行 **Breeze-ASR-26** |

1. 前往 [Releases（最新版）](https://github.com/rayriderdev/hibiki-remote/releases/latest) 下载 `.zip` 压缩包并完整解压。
2. 双击 **`Hibiki-Remote.exe`**，系统托盘会出现 **「響」** 图标。
3. 打开左侧栏 **「首次启动」**，按 5 步清单完成配对、启动服务与云端 AI 设置。

### 方式二：从源码启动（开发者）

要求：**Windows 10 / 11 x64**、**Python 3.12+**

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

## 本机配置文件位置

常规模式保存于 `%LOCALAPPDATA%\Hibiki\`（便携版保存于同级 `data\`）：

| 文件 | 用途 |
| :--- | :--- |
| `config.json` | 设备连接、界面语言、输出语种轮换、字幕样式、主题与语音设置 |
| `key_bindings.json` | 各按键单击／双击／长按映射表 |
| `macros.json` | 自定义键盘宏 |
| `voice_dictionary.json` | 常用字字典 |
| `cloud_asr_secret.json` | 加密的本地云端 API Key（请勿上传） |
| `logs\app.log` | 诊断日志 |

---

## 开源许可与上游致谢

本项目以 **GNU General Public License v3.0 only (`GPL-3.0-only`)** 许可发布，完整条款见 [`LICENSE.md`](./LICENSE.md)。

- 上游项目：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- 原始 Windows RC003／ATVV 上游：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)
- 归属与第三方组件声明：[`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md)、[`COPYRIGHT.md`](./COPYRIGHT.md)、[`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
