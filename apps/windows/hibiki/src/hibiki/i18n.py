"""Runtime UI localization (zh_TW, zh_CN, en, ja) for Hibiki-Remote.

Provides:
- Active locale state (``zh_TW`` = 繁體中文（台灣）, ``zh_CN`` = 简体中文,
  ``en`` = English, ``ja`` = 日本語).
- ``t(text)`` for Python-side UI strings and status/error messages.
- ``create_qt_translator(parent)`` for live Qt/QML ``qsTr(...)``
  translation via a custom ``QTranslator`` + ``engine.retranslate()``.
- Locale-aware UI font fallback lists (Microsoft JhengHei UI for zh_TW,
  Microsoft YaHei UI for zh_CN, Segoe UI for en, Yu Gothic UI for ja).
"""

from __future__ import annotations

import threading
from typing import Dict, List, Optional, Tuple

from . import i18n_catalogs, zh_tw_converter

LOCALE_ZH_TW = "zh_TW"
LOCALE_ZH_CN = "zh_CN"
LOCALE_EN = "en"
LOCALE_JA = "ja"
SUPPORTED_LOCALES: Tuple[str, ...] = (
    LOCALE_ZH_TW,
    LOCALE_ZH_CN,
    LOCALE_EN,
    LOCALE_JA,
)
DEFAULT_LOCALE = LOCALE_ZH_TW

LOCALE_DISPLAY_NAMES: Dict[str, str] = {
    LOCALE_ZH_TW: "繁體中文",
    LOCALE_ZH_CN: "简体中文",
    LOCALE_EN: "English",
    LOCALE_JA: "日本語",
}

# Curated exact overrides for high-visibility QML/Python strings where Taiwan
# phrasing reads more naturally than automated conversion alone.
_EXACT_ZH_TW_OVERRIDES: Dict[str, str] = {
    "设备": "裝置",
    "按键": "按鍵",
    "语音": "語音",
    "快速配置": "快速設定",
    "选择要接入的语音应用，按步骤完成配置。": "選擇要使用的語音輸入方式，依照步驟完成設定。",
    "外部应用程序支持": "其他進階外掛與連動",
    "连接后语音键会改用插件提供的语音模式": "連線後語音鍵會改用外掛程式提供的語音模式",
    "语音识别": "語音辨識",
    "语音识别…": "語音辨識…",
    "关闭窗口时隐藏到任务栏": "關閉視窗時隱藏到系統匣",
    "保留右下角图标": "保留右下角系統匣圖示",
    "外观": "外觀",
    "界面主题": "介面主題",
    "跟随系统": "跟隨系統",
    "浅色": "淺色",
    "深色": "深色",
    "软件协助": "說明與診斷",
    "诊断日志": "診斷紀錄檔",
    "记录按键与语音排查信息，本地保存": "記錄按鍵與語音排解資訊，僅儲存在本機",
    "查看帮助": "查看說明",
    "打开日志位置": "開啟紀錄檔資料夾",
    "导出日志": "匯出紀錄檔",
    "导出中…": "匯出中…",
    "检查更新": "檢查更新",
    "开机自动启动": "開機自動啟動",
    "启动服务": "啟動服務",
    "停止服务": "停止服務",
    "选择设备": "選擇裝置",
    "使用此设备": "使用此裝置",
    "重新检查": "重新檢查",
    "未检查": "尚未檢查",
    "正在检查": "檢查中",
    "已连接": "已連線",
    "未连接": "未連線",
    "待启动服务": "待啟動服務",
    "请选择设备": "請選擇裝置",
    "完全退出": "完全結束",
    "点击访问官网下载安装软件": "點擊造訪官網下載並安裝軟體",
    "驱动级按键注入已安装": "驅動程式層級按鍵注入已安裝",
    "点击安装驱动": "點擊安裝驅動程式",
    "语音识别模型已下载": "語音辨識模型已下載",
    "正在下载语音识别模型…": "正在下載語音辨識模型…",
    "点击下载 Breeze-ASR-26 语音模型（约 1.56GB）": "點擊下載 Breeze-ASR-26 離線模型（約 1.56GB）",
    "已就绪": "已就緒",
    "未安装": "未安裝",
    "正在下载模型…": "正在下載模型…",
    "安装": "安裝",
    "卸载": "解除安裝",
    "关闭": "關閉",
    "完成": "完成",
    "取消": "取消",
    "确认": "確認",
    "确定": "確定",
    "保存": "儲存",
    "删除": "刪除",
    "重命名": "重新命名",
    "复制": "複製",
    "配置": "設定",
    "收起": "收合",
    "全局配置": "全域設定",
    "软件配置": "應用程式設定",
    "语言": "語言",
    "界面语言": "介面語言",
    "应用": "應用程式",
    "其他": "其他",
    "应用切换": "切換視窗",
    "右键菜单": "右鍵選單",
    "显示桌面": "顯示桌面",
    "回车": "Enter 鍵",
    "退格": "退格鍵 (Backspace)",
    "未设置": "未設定",
    "禁用": "停用",
    "录音\n增益": "錄音\n增益",
    "延迟\n发送": "延遲\n傳送",
    "切换\n模式": "切換\n模式",
    "打开设置": "開啟設定",
    "退出桥接": "結束橋接服務",
    "谷歌 Chromecast 遥控器": "Google TV 遙控器（G9N9N）",
    "静音": "靜音",
    "静音键": "靜音鍵",
    "信源": "訊號源",
    "语音 / Assistant": "語音 / Assistant",
    "键盘宏": "鍵盤巨集",
    "宏": "巨集",
    "管理键盘宏…": "管理鍵盤巨集…",
    "常用字字典": "常用字字典",
    "编辑字典…": "編輯字典…",
    "语种输出切换": "語種輸出切換",
    "输出语种": "輸出語種",
    "当前轮换顺序：%1": "目前輪換順序：%1",
    "轮换顺序：%1": "輪換順序：%1",
    "设置切换顺序…": "設定切換順序…",
    "勾选要参与切换的语种，并用上下按钮调整轮流切换顺序": "勾選要參與切換的語種，並用上下按鈕調整輪流切換順序",
    "可在「按键」页将任意遥控器按键设为「语种输出切换」，每按一次即按此顺序切换。": "可在「按鍵」頁將任意遙控器按鍵設為「語種輸出切換」，每按一次即依此順序切換。",
    "上移": "上移",
    "下移": "下移",
    "离线语音引擎插件（升级为完整版）": "離線語音引擎外掛（升級為完整版）",
    "开启后将从 GitHub 自动下载离线语音引擎插件并启用本地模型（无需重新下载完整版）": "開啟後將從 GitHub 自動下載離線語音引擎外掛並啟用本機模型（無須重新下載完整版）",
    "已内置完整版离线引擎": "已內建完整版離線引擎",
    "插件已安装并启用": "外掛已安裝並啟用",
    "插件已安装（已关闭）": "外掛已安裝（已關閉）",
    "纯云端精简版（点击开关下载插件）": "純雲端精簡版（開啟開關下載外掛）",
    "正在从 GitHub 下载离线语音引擎插件…": "正在從 GitHub 下載離線語音引擎外掛…",
    "正在解压并校验离线语音引擎插件…": "正在解壓並校驗離線語音引擎外掛…",
    "离线语音引擎插件已安装完成！现在可以下载 Breeze-ASR-26 模型进行离线语音打字。": "離線語音引擎外掛已安裝完成！現在可以下載 Breeze-ASR-26 模型進行離線語音打字。",
    "离线语音引擎插件已关闭。": "離線語音引擎外掛已關閉。",
    "已卸载离线语音引擎插件。": "已解除安裝離線語音引擎外掛。",
    "卸载插件": "移除外掛",
    "升级为完整版": "升級為完整版",
    "下载离线引擎插件失败，请检查网络或前往 GitHub 发布页。": "下載離線引擎外掛失敗，請檢查網路或前往 GitHub 發布頁。",
    "Hibiki AI输入外挂": "Hibiki AI輸入外掛",
    "首次启动": "首次啟動",
    "依序完成以下必要设定，即可使用蓝牙遥控器操控电脑与 AI 语音打字": "依序完成以下必要設定，即可使用藍牙遙控器操控電腦與 AI 語音打字",
    "已完成 %1 / 5 项": "已完成 %1 / 5 項",
    "步骤 1 · 界面语言与外观": "步驟 1 · 介面語言與外觀",
    "步骤 2 · 配对并选择蓝牙遥控器": "步驟 2 · 配對並選擇藍牙遙控器",
    "遥控器连接状态": "遙控器連線狀態",
    "请先在 Windows 蓝牙设置中配对 Google TV G9N9N 或小米遥控器 2 / 2 Pro，再选择设备": "請先在 Windows 藍牙設定中配對 Google TV G9N9N 或小米遙控器 2 / 2 Pro，再選擇裝置",
    "待设置": "待設定",
    "步骤 3 · 启动遥控器服务": "步驟 3 · 啟動遙控器服務",
    "请以普通用户权限启动本程序（勿使用管理员身份，以免影响蓝牙连接）": "請以一般使用者權限啟動本程式（勿以系統管理員身分執行，以免影響藍牙連線）",
    "下次打开程序自动连接遥控器，无需手动启动": "下次開啟程式自動連線遙控器，無須手動啟動",
    "步骤 4 · 设置云端 AI 语音打字（Gemini / Groq）": "步驟 4 · 設定雲端 AI 語音打字（Gemini / Groq）",
    "密钥仅加密保存于本机，支持 Gemini 与 Groq 免费额度": "金鑰僅加密儲存於本機，支援 Gemini 與 Groq 免費額度",
    "贴上 Gemini（AIza...）或 Groq（gsk_...）API 密钥": "貼上 Gemini（AIza...）或 Groq（gsk_...）API 金鑰",
    "免费 API 密钥申请教学": "免費 API 金鑰申請教學",
    "▾ 收起免费 API 密钥申请教学（Google Gemini / Groq）": "▾ 收合免費 API 金鑰申請教學（Google Gemini / Groq）",
    "▸ 如何申请免费 API 密钥？（Google Gemini / Groq）": "▸ 如何申請免費 API 金鑰？（Google Gemini / Groq）",
    "Google Gemini（推荐：单次请求即可跨语言翻译，免费额度高）：\n1. 点击下方按钮前往 Google AI Studio，使用 Google 账号登录。\n2. 点击「Create API key」创建密钥，复制以 AIza 开头的字符串。\n3. 回到上方将供应商选为 Gemini，粘贴密钥并点击「保存」即可开始说话。": "Google Gemini（推薦：單次請求即可跨語言翻譯，免費額度高）：\n1. 點擊下方按鈕前往 Google AI Studio，使用 Google 帳號登入。\n2. 點擊「Create API key」建立金鑰，複製以 AIza 開頭的字串。\n3. 回到上方將供應商選為 Gemini，貼上金鑰並點擊「儲存」即可開始說話。",
    "Groq（推荐：Whisper-large-v3-turbo 识别极快，提供免费额度）：\n1. 点击下方按钮前往 Groq Console，使用 Google 或 GitHub 账号登录。\n2. 点击「Create API Key」，输入名称（如 Hibiki）后复制以 gsk_ 开头的密钥。\n3. 回到上方将供应商选为 Groq，粘贴密钥并点击「保存」即可开始说话。": "Groq（推薦：Whisper-large-v3-turbo 辨識極快，提供免費額度）：\n1. 點擊下方按鈕前往 Groq Console，使用 Google 或 GitHub 帳號登入。\n2. 點擊「Create API Key」，輸入名稱（如 Hibiki）後複製以 gsk_ 開頭的金鑰。\n3. 回到上方將供應商選為 Groq，貼上金鑰並點擊「儲存」即可開始說話。",
    "前往 Google AI Studio 申请": "前往 Google AI Studio 申請",
    "前往 Groq Console 申请": "前往 Groq Console 申請",
    "步骤 5 · 建立语音键与常用按键": "步驟 5 · 建立語音鍵與常用按鍵",
    "一键绑定云端 AI 语音键": "一鍵綁定雲端 AI 語音鍵",
    "按住遥控器语音键说话，松手即直接打字；也可在「按键」页绑定「语种输出切换」或「语音修改上一句」": "按住遙控器語音鍵說話，放開即直接打字；也可在「按鍵」頁綁定「語種輸出切換」或「語音修改上一句」",
    "前往按键设置": "前往按鍵設定",
    "打开字幕": "開啟字幕",
    "开启/关闭字幕": "開啟／關閉字幕",
    "已开启字幕": "已開啟字幕",
    "已关闭字幕": "已關閉字幕",
    "字幕设置": "字幕設定",
    "字幕设置…": "字幕設定…",
    "无游标输入时在屏幕底部以电视大字显示刚说出的语音内容（可于「按键」页绑定快捷键开关）": "沒有游標輸入時在螢幕底部以電視大字顯示剛說出的語音內容（可於「按鍵」頁綁定按鍵開關）",
    "自定义电视风格大字字幕的位置、字型、颜色、黑框、阴影与边线": "自訂電視風格大字字幕的位置、字型、顏色、黑框、陰影與邊線",
    "HiBiKi AI 电视字幕样式预览": "HiBiKi AI 電視字幕樣式預覽",
    "HiBiKi AI 字幕预览：没有游标输入时，语音内容会像电视字幕一样显示在这里！": "HiBiKi AI 字幕預覽：沒有游標輸入時，語音內容會像電視字幕一樣顯示在這裡！",
    "触发时机": "觸發時機",
    "无游标时自动转为屏幕字幕，或任何时候都同步显示字幕": "沒有游標時自動轉為螢幕字幕，或任何時候都同步顯示字幕",
    "无游标时显示": "無游標時顯示",
    "总是显示": "總是顯示",
    "字幕位置": "字幕位置",
    "距边缘高度：%1 px": "距邊緣高度：%1 px",
    "距边缘高度": "距邊緣高度",
    "底部": "底部",
    "中央": "中央",
    "顶部": "頂部",
    "字体大小": "字體大小",
    "字幕字型": "字幕字型",
    "黑框背景": "黑框背景",
    "透明度：%1%": "不透明度：%1%",
    "黑框不透明度": "黑框不透明度",
    "文字阴影": "文字陰影",
    "在字幕下方加入柔和立体阴影": "在字幕下方加入柔和立體陰影",
    "文字边线（描边）": "文字邊線（描邊）",
    "粗细：%1 px": "粗細：%1 px",
    "边线粗细": "邊線粗細",
    "字幕颜色": "字幕顏色",
    "边线颜色": "邊線顏色",
    "显示时长": "顯示時長",
    "字幕在屏幕上保留的时间": "字幕在螢幕上保留的時間",
    "常驻": "常駐",
    "屏幕实景预览": "螢幕實景預覽",
}

_LOCALE_LOCK = threading.Lock()
_CURRENT_LOCALE: str = DEFAULT_LOCALE


def normalize_locale(value: object) -> str:
    """Return a supported locale code, defaulting to ``zh_TW``."""

    if not isinstance(value, str):
        return DEFAULT_LOCALE
    cleaned = value.strip().replace("-", "_")
    lowered = cleaned.casefold()
    if lowered in {"zh_tw", "zh_hant", "zh_hk", "tw", "hant"}:
        return LOCALE_ZH_TW
    if lowered in {"zh_cn", "zh_hans", "cn", "hans"}:
        return LOCALE_ZH_CN
    if lowered in {"en", "en_us", "en_gb", "english"} or lowered.startswith("en_"):
        return LOCALE_EN
    if lowered in {"ja", "ja_jp", "jp", "japanese"} or lowered.startswith("ja_"):
        return LOCALE_JA
    return DEFAULT_LOCALE


def current_locale() -> str:
    with _LOCALE_LOCK:
        return _CURRENT_LOCALE


def set_locale(locale: object) -> str:
    global _CURRENT_LOCALE
    normalized = normalize_locale(locale)
    with _LOCALE_LOCK:
        _CURRENT_LOCALE = normalized
    return normalized


def locale_index(locale: Optional[str] = None) -> int:
    code = normalize_locale(locale) if locale is not None else current_locale()
    try:
        return SUPPORTED_LOCALES.index(code)
    except ValueError:
        return 0


def locale_from_index(index: int) -> str:
    try:
        idx = int(index)
    except (TypeError, ValueError):
        return DEFAULT_LOCALE
    if 0 <= idx < len(SUPPORTED_LOCALES):
        return SUPPORTED_LOCALES[idx]
    return DEFAULT_LOCALE


def cjk_font_fallbacks(locale: Optional[str] = None) -> List[str]:
    """Return Windows UI font fallbacks tailored to the active locale."""

    code = normalize_locale(locale) if locale is not None else current_locale()
    if code == LOCALE_ZH_TW:
        return [
            "Microsoft JhengHei UI",
            "Microsoft JhengHei",
            "Microsoft YaHei UI",
            "Microsoft YaHei",
        ]
    if code == LOCALE_JA:
        return [
            "Yu Gothic UI",
            "Meiryo UI",
            "Microsoft JhengHei UI",
            "Microsoft YaHei UI",
        ]
    if code == LOCALE_EN:
        return [
            "Segoe UI Variable Text",
            "Segoe UI",
            "Microsoft JhengHei UI",
            "Yu Gothic UI",
        ]
    return ["Microsoft YaHei UI", "Microsoft YaHei"]


def translate_to_zh_tw(text: str) -> str:
    """Translate a single UI string from Simplified Chinese to Taiwan zh-TW."""

    if not text:
        return ""
    override = _EXACT_ZH_TW_OVERRIDES.get(text)
    if override is not None:
        return override
    return zh_tw_converter.to_zh_tw(text, convert_idioms=True, speech_mode=False)


def t(text: str, *, locale: Optional[str] = None) -> str:
    """Return ``text`` localized for the active (or specified) UI locale."""

    if not text:
        return ""
    target = normalize_locale(locale) if locale is not None else current_locale()
    if target == LOCALE_ZH_TW:
        return translate_to_zh_tw(text)
    if target in (LOCALE_EN, LOCALE_JA):
        translated = i18n_catalogs.translate_catalog(text, target)
        if translated is not None:
            return translated
        return text
    return text


def create_qt_translator(parent=None):
    """Build a PySide6 ``QTranslator`` that dynamically translates QML ``qsTr()``.

    Returns ``None`` when PySide6 is not installed (pure-Python tests).
    """

    try:
        from PySide6.QtCore import QTranslator
    except ImportError:
        return None

    class _HibikiTranslator(QTranslator):
        def translate(self, context, sourceText, disambiguation=None, n=-1):  # noqa: N802
            if not sourceText:
                return ""
            return t(str(sourceText))

    return _HibikiTranslator(parent)
