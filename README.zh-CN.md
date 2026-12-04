<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI 响 Logo">
</p>

<h1 align="center">HiBiKi AI — 響（Hibiki-Remote）</h1>

<p align="center">
  <strong>把蓝牙电视遥控器变成 Windows 的单手 AI 语音输入、实时翻译、电视大字字幕与快捷控制器（v0.1.3）</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <strong>简体中文</strong> ·
  <a href="./README.en.md">English</a> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E5%9C%A8%E7%BA%BF%E8%AF%B4%E6%98%8E%E4%B9%A6-GitHub%20Pages-A855F7?style=flat-square" alt="在线说明书"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.3-6D28D9?style=flat-square" alt="Version v0.1.3"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="四语界面">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI（響 / Hibiki-Remote）** 是一款专为 Windows 10 / 11 设计的蓝牙遥控器操控与 AI 语音打字桌面工具，基于开源项目 [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) 深度改造。只需一支支持 ATVV 蓝牙语音的电视遥控器（如 Google TV **G9N9N**、小米蓝牙遥控器 2 / 2 Pro），即可单手完成跨语言 AI 语音打字、无光标电视大字字幕、口说改错字、方向键选字与多步骤键盘宏。

> 📖 **完整图文使用说明书**：可直接在线浏览 [GitHub Pages 说明书](https://rayriderdev.github.io/hibiki-remote/)，或下载离线单文件 [響－使用說明書.html](./響－使用說明書.html)（支持深浅色切换与打印／导出 PDF）。
> 💬 **问题反馈与建议**：欢迎前往 [Issues](https://github.com/rayriderdev/hibiki-remote/issues) 提交讨论。

---

## v0.1.3 焦点更新与核心特色

- **全新高可读性界面（WD-XL Lubrifont + 133% 放大 + 悬停气泡说明）**
  - 内置打包 **WD-XL Lubrifont TC** 字体，默认以 **133%** 缩放呈现，所有设置选项全面放大且采用非加粗清晰笔画。
  - 非必要静态说明默认收纳在选项旁的 **`?` 悬停／触摸气泡** 中，鼠标悬停或触控点击即展开完整说明，界面更清爽。
  - **设备页横放遥控器主卡**，并将遥控器**已连接状态与电量圆环整合显示在窗口左下角**，在任意页面都能一目了然。
- **「首次启动」5 步骤引导页（内置 Gemini / Groq 免费 API 教学）**
  - 侧边栏新增「首次启动」清单，逐步确认界面语言、蓝牙配对、后台服务、云端 AI 密钥与语音键绑定。
  - 内置 **Google Gemini（AI Studio）** 与 **Groq Console** 免费 API Key 申请步骤教学与一键打开入口，新手 3 分钟上手。
- **电视风格浮动语音字幕（无光标自动显示）**
  - 开启「打开字幕」后，当前景窗口没有可输入文字的光标时，说出或翻译后的语音会自动以**电视大字字幕**显示在屏幕底部／居中／顶部（也可切换为「总是显示字幕」）。
  - 支持自定义字幕位置、边距、字号（20–80px）、字体、半透明圆角黑底框与透明度、阴影、圆形描边与颜色、停留时间，并支持一键实时预览及遥控器按键「**开启／关闭字幕**」快速切换。
- **直出 AI 语音打字、跨语言实时翻译与「语种输出切换」**
  - 按住遥控器语音键说话，松手即直接打字；支持 **繁體中文／简体中文／English／日本語／原文** 跨语言实时翻译输出。
  - 新增「**语种输出切换**」按键动作，每次按下按序轮换输出语种（默认 `繁中 → 简中 → English → 日本語`），并可自定义轮换顺序与启用项。
  - 录音波形气泡左侧同步显示当前输出语种徽章（`繁中` / `简中` / `EN` / `日本語` / `原文`）。
- **精简版一键外挂升级完整版（Lite → Full）＆ GitHub 自动检查更新**
  - 从轻巧的 **Lite 精简版**起步，需要离线识别时只需开启「语音 → 离线语音引擎插件」开关，即可自动从 GitHub Release 下载外挂并启用 **Breeze-ASR-26** 本地离线模型。
  - 内置对接 GitHub `releases/latest` 的版本检查与 SHA-256 校验。
- **Chromecast 遥控器唤醒自动重连语音通道**
  - 即使启动程序时遥控器处于休眠状态，后续只要唤醒遥控器或按下任意按键，即自动立即重试并接通语音通道；休眠退出更快更干净。
- **语音修改上一句、单手选字模式、键盘宏、常用字字典与四语实时切换**
  - 完整支持 **繁體中文、简体中文、English、日本語** 四语界面免重启切换，绝不后台监听电脑麦克风，零遥测。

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
| **纯云端精简版（Lite，推荐）** | `Hibiki-Remote-0.1.3-TW-Lite-Portable.zip` | 使用 **Gemini / Groq / OpenAI 云端 AI 语音** 或 Windows `Win+H`，体积最小；需要离线识别时可在程序内一键下载离线引擎外挂升级 |
| **离线语音引擎外挂（Addon）** | `Hibiki-Offline-ASR-Addon-0.1.3.zip` | 供 Lite 版程序内自动下载合并使用，升级后即可离线运行 **Breeze-ASR-26** |
| **离线完整版（Full）** | `Hibiki-Remote-0.1.3-TW-Full-Portable.zip` | 直接内置离线语音引擎运行时，适合离线环境部署 |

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
