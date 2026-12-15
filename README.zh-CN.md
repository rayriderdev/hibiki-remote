<p align="center">
  <img src="./apps/windows/hibiki/src/hibiki/qml/assets/brand-mark-dark.svg" width="96" height="96" alt="HiBiKi AI 响 Logo">
</p>

<h1 align="center">HiBiKi AI — 響（Hibiki-Remote）</h1>

<p align="center">
  <strong>把蓝牙电视遥控器变成 Windows 的单手 AI 实时流式语音输入、跨语翻译、电视大字字幕与快捷控制器</strong>
</p>

<p align="center">
  <a href="./README.md">繁體中文</a> ·
  <strong>简体中文</strong> ·
  <a href="./README.en.md">English</a> ·
  <a href="./README.ja.md">日本語</a>
</p>

<p align="center">
  <a href="https://rayriderdev.github.io/hibiki-remote/"><img src="https://img.shields.io/badge/%E5%9C%A8%E7%BA%BF%E8%AF%B4%E6%98%8E%E4%B9%A6-GitHub%20Pages-A855F7?style=flat-square" alt="在线说明书"></a>
  <a href="https://github.com/rayriderdev/hibiki-remote/releases/latest"><img src="https://img.shields.io/badge/Version-v0.1.5-6D28D9?style=flat-square" alt="Version v0.1.5"></a>
  <img src="https://img.shields.io/badge/Windows%2010%2F11-x64-6D28D9?style=flat-square" alt="Windows 10/11 x64">
  <img src="https://img.shields.io/badge/UI-%E7%B9%81%20%7C%20%E7%AE%80%20%7C%20EN%20%7C%20%E6%97%A5-7C3AED?style=flat-square" alt="四语界面">
  <a href="./LICENSE.md"><img src="https://img.shields.io/badge/License-GPL--3.0--only-4C1D95?style=flat-square" alt="GPL-3.0-only"></a>
</p>

---

**HiBiKi AI（響 / Hibiki-Remote）** 是一款专为 Windows 10 / 11 设计的蓝牙遥控器操控与 AI 语音打字桌面工具，基于开源项目 [`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck) 深度改造。只需一支支持 ATVV 蓝牙语音的电视遥控器（如 Google TV **G9N9N** 原厂／兼容版、小米蓝牙遥控器 2 / 2 Pro），即可单手完成 **Gemini Live 实时流式语音打字**、双轨备份不丢字、跨语言翻译、无光标电视大字字幕、口说改错字、方向键选字与多步骤键盘宏。

> 📖 **完整图文使用说明书**：
> - 在线四语互动版：[GitHub Pages 完整图解手册](https://rayriderdev.github.io/hibiki-remote/)
> - 离线单文件技术手册：[響－使用說明書.html](./響－使用說明書.html)（支持四语、深浅色切换与打印／导出 PDF）
> - 遥控器固件与长语音攻略：[HiBiKi_AI_遙控器韌體與長語音設定指南.html](./HiBiKi_AI_遙控器韌體與長語音設定指南.html)
>
> 💬 **问题反馈与建议**：欢迎前往 [Issues](https://github.com/rayriderdev/hibiki-remote/issues) 提交讨论。

---

## 核心特色与最新功能

- **Gemini Live 实时流式转录（`gemini-transcribe-live-1`）＋ 双轨全程完整录音备份**
  - 按下语音键即建立 WebSocket 连接并实时推送 16 kHz PCM；开启「Live 实时字幕预览」可边说边在电视字幕看到暂定文字，**光标处仅输入最终定稿**，避免反复退格闪烁。
  - 支持 **Live 专属设置**：转录模式（`SMART` 智能标点润饰／`VERBATIM` 逐字原样）、语言提示（`languageCodes`）、自动注入「常用字词典」（上限 1,000 词）。
  - **双轨缓冲・绝不丢字**：流式传输期间本地内存同步完整保留整段原始音频；无论启动握手失败、网络异常还是中途断线／超时，均不中断录音，松开后自动由**备份引擎**（Gemini REST、Groq、OpenAI／自定义、本地离线 Breeze-ASR-26）使用完整录音接手完成，并弹出气泡提醒。
- **G9N9N 多固件兼容、「长语音开关」与厂牌固件指南**
  - 兼容不同批次的 G9N9N（含原厂 Google Inc. FW 26.5 单次 15 秒硬件上限版，以及副厂无秒数上限版如 `zhuhai_jieli`），支持 1B / 3B BLE HID Report、ATVV `AUDIO_STOP` 安全收尾与快速连按防死锁保护。
  - 新增可绑定动作 **「长语音开关」**（按一下开始、再按一下结束）；设备页遥控器正下方直接显示当前遥控器的**制造商、固件版本**并一键打开固件与长语音设置指南。
- **屏幕角落圆环倒计时器 ＋ 气泡与字幕零闪烁智能避让**
  - 存在录音时长限制的原厂遥控器或长语音上限模式下，屏幕角落顶层显示**逆时针缩短的读秒圆环**（剩 5 秒转琥珀色、3 秒转红色）；无限制的副厂遥控器、小米遥控器或本地麦克风在短语音时自动隐藏圆环。
  - 语音状态气泡始终位于电视字幕之上，字幕同时显示时气泡自动上下避让不重叠、不闪烁，并自动过滤纯符号噪点。
- **通用 BLE GATT／固件探测工具与自定义按键映射**
  - 内置遥控器探测对话框，可读取任意蓝牙遥控器的 DIS 信息（厂商、型号、FW/HW/SW 版本、PnP `VID:PID:REV`）、电量、BLE HID (`0x1812`) 与 ATVV／通用 GATT 语音通道，支持自定义 Hex 指令测试与按键映射。
- **云端 AI 专用转录模型、逐供应商隔离与方言建议**
  - 各供应商（Gemini / Groq / OpenAI / 自定义）**独立加密保存 API Key 与模型**，未填密钥不再误显示「已就绪」；内置**方言建议**（Google 模型中文以标准普通话与翻译最强；粤语推荐 Groq `whisper-large-v3-turbo`；闽南语／台语推荐本地离线 **Breeze-ASR-26**）。
- **电视风格浮动字幕（20–144px、0%–100% 高度比例、原文／输出对照表）**
  - 无光标时自动显示电视大字字幕，支持 `20–144 px` 字号、屏幕高度比例 `0%–100%`（`5%` 步进）、原文与输出双语对照及语音页实时对照表。
- **三段节能模式 ＋ 托盘红叉离线图标＆精简高可读界面**
  - 提供 **不节能 / 普通 / 积极** 三段节能；服务停止或遥控器断线时托盘图标立即显示灰阶＋**鲜红白 `×` 标章**。外观主题移至顶部标题栏一键切换，通用设置精简合并，支持四语免重启切换与 **Lite 一键升级 Full（Breeze-ASR-26）**；绝不后台监听电脑麦克风，零遥测。

---

## 系统架构与运作流程

<p align="center">
  <img src="./Resources/hibiki-architecture.svg" width="880" alt="HiBiKi AI 響（Hibiki-Remote）系统架构与运作流程图">
</p>

---

## 支持的遥控器

- **Google TV 遥控器（Chromecast G9N9N 原厂 FW 26.5 及各兼容型号）**
- **小米蓝牙遥控器 2 Pro（RC003）**
- **小米蓝牙遥控器 2（RC001）**
- **其他蓝牙遥控器**：可通过内置 BLE GATT 探测工具测试并建立自定义映射

> 💡 注意：请以普通用户权限启动主程序，避免以管理员身份运行影响蓝牙连接。

---

## 快速开始

### 方式一：下载免安装便携版（推荐）

默认采用 **CPU 纯软件渲染（不唤醒独立显卡、0 MB VRAM）**：

| 版本 | 文件名 | 适用场景 |
| :--- | :--- | :--- |
| **纯云端精简版（Lite，推荐）** | `Hibiki-Remote-0.1.5-TW-Lite-Portable.zip` | 使用 **Gemini Live / Gemini / Groq / OpenAI 云端 AI 语音** 或 Windows `Win+H`，体积最小；需要离线识别时可在程序内一键下载离线引擎外挂升级 |
| **离线语音引擎外挂（Addon）** | `Hibiki-Offline-ASR-Addon-0.1.5-win64.zip` | 供 Lite 版程序内自动下载合并使用，升级后即可离线运行 **Breeze-ASR-26** |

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
| `config.json` | 设备连接、界面语言、输出语种轮换、Live 流式与备份引擎、字幕样式、节电模式与语音设置 |
| `key_bindings.json` | 各按键单击／双击／长按映射表 |
| `macros.json` | 自定义键盘宏 |
| `voice_dictionary.json` | 常用字词典（自动注入 Gemini Live `customVocabulary` 与识别后替换） |
| `cloud_asr_secret.json` | Windows DPAPI 加密的本地云端 API Key（请勿上传） |
| `logs\app.log` | 诊断日志 |

---

## 开源许可与上游致谢

本项目以 **GNU General Public License v3.0 only (`GPL-3.0-only`)** 许可发布，完整条款见 [`LICENSE.md`](./LICENSE.md)。

- 上游项目：[`HZDavy/MoteDeck`](https://github.com/HZDavy/MoteDeck)
- 原始 Windows RC003／ATVV 上游：[`nijez/open-voice-bridge`](https://github.com/nijez/open-voice-bridge)
- G9N9N 固件兼容性参考：[`zfdang/remote-buddy`](https://github.com/zfdang/remote-buddy)
- 归属与第三方组件声明：[`apps/windows/hibiki/ATTRIBUTION.md`](./apps/windows/hibiki/ATTRIBUTION.md)、[`COPYRIGHT.md`](./COPYRIGHT.md)、[`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)
