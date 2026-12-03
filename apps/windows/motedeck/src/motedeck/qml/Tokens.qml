import QtQuick
import QtCore
import MoteDeckSettings 1.0

// 設計變量：與高保真稿（v2/styles.css）的 CSS 變量一一對應。
// 只保留黑白灰；綠色/紅色只用於電量、狀態燈和語音音量。
QtObject {
    id: tokens

    property SystemPalette palette: SystemPalette {
        colorGroup: SystemPalette.Active
    }
    readonly property bool systemDark:
        palette.window.r * 0.299
        + palette.window.g * 0.587
        + palette.window.b * 0.114 < 0.5

    // 外觀：0 跟隨系統，1 淺色，2 深色；本機持久化
    property Settings uiSettings: Settings {
        category: "appearance"
        location: SettingsController.uiIniPath
        property int themeMode: 0
    }
    readonly property int themeMode: uiSettings.themeMode
    function setThemeMode(mode) { uiSettings.themeMode = mode }
    readonly property bool darkMode: themeMode === 2 || (themeMode === 0 && systemDark)

    // ── 顏色（深色模式：暗深紫色系） ──────────────────────
    property color background: darkMode ? "#110B1C" : "#f5f5f5"        // --bg
    property color surface: darkMode ? "#1B122B" : "#ffffff"           // --panel
    property color surfaceMuted: darkMode ? "#24193A" : "#f0f0f0"      // --inset
    property color fieldBackground: darkMode ? "#24193A" : "#f0f0f0"
    property color sidebar: darkMode ? "#160E24" : "#ffffff"
    property color line: darkMode ? Qt.rgba(0.76, 0.58, 1.0, 0.12) : "#e6e6e6"       // --line
    property color border: line
    property color borderStrong: darkMode ? Qt.rgba(0.76, 0.58, 1.0, 0.24) : "#d4d4d4" // --line2
    property color cardBorder: line
    property color textPrimary: darkMode ? "#F5F0FF" : "#141414"
    property color textSecondary: darkMode ? "#B8A8D4" : "#525252"
    property color textTertiary: darkMode ? "#8B79AD" : "#6b6b6b"
    property color disabledText: textTertiary
    property color hover: darkMode ? Qt.rgba(0.72, 0.48, 1.0, 0.12) : Qt.rgba(0, 0, 0, 0.05)
    property color accent: darkMode ? "#A855F7" : "#141414"            // --ink
    property color accentText: darkMode ? "#FFFFFF" : "#ffffff"        // --on-accent
    property color accentSoft: darkMode ? "#2E1D4C" : "#f0f0f0"        // --sel-bg
    property color accentLine: darkMode ? Qt.rgba(0.75, 0.52, 1.0, 0.50) : "#bdbdbd"
    property color wire: darkMode ? Qt.rgba(0.75, 0.55, 1.0, 0.26) : "#c8c8c8"
    property color halo: darkMode ? Qt.rgba(0.66, 0.33, 0.97, 0.18) : Qt.rgba(0, 0, 0, 0.08)
    property color successColor: darkMode ? "#4ade80" : "#16a34a"
    property color successText: darkMode ? "#6ee7a0" : "#15803d"
    property color successSoft: darkMode ? Qt.rgba(0.29, 0.87, 0.5, 0.14)
                                            : Qt.rgba(0.086, 0.64, 0.29, 0.10)
    property color errorColor: darkMode ? "#ff6b81" : "#c42b1c"
    property color errorBackground: darkMode ? "#3F1B2E" : "#fdeceb"
    property color voiceAccent: darkMode ? "#C084FC" : "#7E22CE"

    // 相容舊頁面的別名
    property color windowFrame: background
    property color windowFrameBorder: line
    property color nativeWindowBorder: darkMode ? "#4B3275" : "#a8adb4"
    property color nativeCaptionColor: sidebar
    property color nativeCaptionTextColor: textPrimary
    property color buttonBackground: surfaceMuted
    property color buttonHover: hover
    property color buttonText: textPrimary
    property color remotePhotoShadowColor: darkMode ? "#B306020E" : "#40000000"
    property int remotePhotoShadowRadius: 22
    property int remotePhotoShadowOffset: 12

    // ── 字型 ──────────────────────────────────────────────
    readonly property bool hasSegoeVariable:
        Qt.platform.os === "windows"
        && Qt.fontFamilies().indexOf("Segoe UI Variable Text") >= 0
    readonly property bool hasSegoeVariableDisplay:
        Qt.platform.os === "windows"
        && Qt.fontFamilies().indexOf("Segoe UI Variable Display") >= 0
    property string fontFamily: hasSegoeVariable ? "Segoe UI Variable Text" : "Segoe UI"
    property string fontFamilyDisplay:
        hasSegoeVariableDisplay ? "Segoe UI Variable Display" : fontFamily
    property string fontFamilyMono: "Cascadia Mono"
    property real fontSizeTiny: 10
    property real fontSizeMapGesture: 10
    property real fontSizeSmall: 11
    property real fontSizeMappingKey: 12
    property real fontSizeControl: 12
    property int fontSizeBody: 13
    property int fontSizeSection: 14
    property int fontSizeTitle: 15
    property int fontSizePageTitle: 28
    property int fontSizeHeroTitle: 24

    // ── 尺寸 ──────────────────────────────────────────────
    property int cornerRadiusCard: 14
    property int cornerRadiusLarge: 14
    property int cornerRadiusControl: 8
    property int cornerRadiusSmall: 8
    property int windowClientRadius: 8
    property int windowFrameGap: 0
    property real hairlineWidth: 1
    property int structuralDividerWidth: 1
    property int spacingTiny: 4
    property int spacingSmall: 6
    property int spacingMedium: 12
    property int spacingLarge: 16

    // ── 彈出視窗版心 ──────────────────────────────────────────
    // 所有彈出視窗的標題、內容行、底部按鈕左右都卡在 dialogPadding 這條線上；
    // 標題行高 dialogTitleHeight，上方留 dialogTopPadding，
    // 標題與內容之間留 dialogHeaderGap，內容與底部按鈕之間留 dialogFooterGap。
    property int dialogPadding: 24
    property int dialogTopPadding: 20
    property int dialogTitleHeight: 28
    property int dialogHeaderGap: 16
    property int dialogFooterGap: 20
    // 關閉按鈕是 28px 的點擊區，× 字形只有約 12px；向外讓出這段距離，
    // 讓 × 的視覺右邊緣落在版心線上，而不是點擊區右邊緣。
    property int dialogCloseButtonOutset: 8

    property int titleBarHeight: 72
    property int navigationWidth: 72
    property int navigationItemHeight: 56
    property int controlHeight: 30
    property int buttonHeight: controlHeight
    property int buttonWidth2Chars: 48
    property int buttonWidth4Chars: 76
    property int buttonWidth6Chars: 96
    property int buttonWidth9Chars: 124
    property int statusBarMinHeight: 0
    property int pageMaxWidth: 920
    property int pageHorizontalPadding: 20
    property int pageRightPadding: 28
    property int pageVerticalPadding: 0
    property int pageBottomPadding: 24
    property int sectionVerticalPadding: 10
}
