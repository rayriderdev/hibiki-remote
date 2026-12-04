import QtQuick
import QtCore
import HibikiSettings 1.0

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

    // ── 顏色（淺色：瓷白優雅 Porcelain Elegance ／ 深色：星雲極光 Nebula Fantasy） ──
    property color background: darkMode ? "#0B0718" : "#F7F6FB"        // --bg
    property color surface: darkMode ? Qt.rgba(0.10, 0.065, 0.20, 0.90) : "#FFFFFF" // --panel
    property color surfaceMuted: darkMode ? "#20143D" : "#F1EEF9"      // --inset
    property color fieldBackground: darkMode ? "#1E1338" : "#F3F0FA"
    property color sidebar: darkMode ? "#110A24" : "#FFFFFF"
    property color sidebarGradientBottom: darkMode ? "#090514" : "#FBF9FF"
    property color line: darkMode ? Qt.rgba(0.75, 0.56, 1.0, 0.18) : "#E6E1F2"        // --line
    property color border: line
    property color borderStrong: darkMode ? Qt.rgba(0.76, 0.56, 1.0, 0.34) : "#D2C9E6" // --line2
    property color cardBorder: darkMode ? Qt.rgba(0.75, 0.56, 1.0, 0.22) : "#E6E1F2"
    property color cardTopHighlight: darkMode ? Qt.rgba(0.88, 0.74, 1.0, 0.26) : Qt.rgba(1, 1, 1, 0.9)
    property color textPrimary: darkMode ? "#F8F4FF" : "#1E1B2E"
    property color textSecondary: darkMode ? "#C4B5E3" : "#564E70"
    property color textTertiary: darkMode ? "#907DB8" : "#7B7296"
    property color disabledText: textTertiary
    property color hover: darkMode ? Qt.rgba(0.68, 0.42, 1.0, 0.16) : Qt.rgba(0.43, 0.16, 0.85, 0.06)
    property color accent: darkMode ? "#A855F7" : "#6D28D9"            // --ink
    property color accentHover: darkMode ? "#C084FC" : "#5B21B6"
    property color accentPressed: darkMode ? "#9333EA" : "#4C1D95"
    property color accentSecondary: darkMode ? "#22D3EE" : "#8B5CF6"
    property color auroraStart: darkMode ? "#9333EA" : "#6D28D9"
    property color auroraMid: darkMode ? "#C026D3" : "#7C3AED"
    property color auroraEnd: darkMode ? "#22D3EE" : "#8B5CF6"
    property color accentText: "#FFFFFF"                               // --on-accent
    property color accentSoft: darkMode ? "#2C1854" : "#F2ECFF"        // --sel-bg
    property color accentLine: darkMode ? Qt.rgba(0.76, 0.52, 1.0, 0.58) : "#C4B5FD"
    property color wire: darkMode ? Qt.rgba(0.56, 0.78, 1.0, 0.34) : "#C7BFE0"
    property color halo: darkMode ? Qt.rgba(0.75, 0.45, 1.0, 0.28) : Qt.rgba(0.43, 0.16, 0.85, 0.12)
    property color heroStart: darkMode ? "#1E114A" : "#2D2152"
    property color heroMid: darkMode ? "#581C87" : "#432F7A"
    property color heroEnd: darkMode ? "#86198F" : "#241942"
    property color heroBorder: darkMode ? Qt.rgba(0.78, 0.58, 1.0, 0.42) : Qt.rgba(0.82, 0.76, 0.98, 0.35)
    property color heroGlowPrimary: darkMode ? "#4222D3EE" : "#2CFFFFFF"
    property color heroGlowSecondary: darkMode ? "#3AF472B6" : "#22DDD6FE"
    property color heroSubText: darkMode ? "#DDD6FE" : "#D6CEE8"
    property color heroTitleText: "#FFFFFF"
    property color successColor: darkMode ? "#34D399" : "#16A34A"
    property color successText: darkMode ? "#6EE7B7" : "#15803D"
    property color successSoft: darkMode ? Qt.rgba(0.20, 0.83, 0.60, 0.16)
                                            : Qt.rgba(0.086, 0.64, 0.29, 0.10)
    property color errorColor: darkMode ? "#FB7185" : "#DC2626"
    property color errorBackground: darkMode ? "#42162E" : "#FEF2F2"
    property color voiceAccent: darkMode ? "#E879F9" : "#7C3AED"

    // 相容舊頁面的別名
    property color windowFrame: background
    property color windowFrameBorder: line
    property color nativeWindowBorder: darkMode ? "#6D3FC7" : "#CFC7E3"
    property color nativeCaptionColor: sidebar
    property color nativeCaptionTextColor: textPrimary
    property color buttonBackground: surfaceMuted
    property color buttonHover: hover
    property color buttonText: textPrimary
    property color remotePhotoShadowColor: darkMode ? "#CC060114" : "#401E1B2E"
    property int remotePhotoShadowRadius: 22
    property int remotePhotoShadowOffset: 12

    // ── 字型（優先使用內建 WD-XL Lubrifont TC，回退 Windows 系統字型） ──
    readonly property bool hasLubrifont:
        Qt.fontFamilies().indexOf("WDXL Lubrifont TC") >= 0
    readonly property bool hasSegoeVariable:
        Qt.platform.os === "windows"
        && Qt.fontFamilies().indexOf("Segoe UI Variable Text") >= 0
    readonly property bool hasSegoeVariableDisplay:
        Qt.platform.os === "windows"
        && Qt.fontFamilies().indexOf("Segoe UI Variable Display") >= 0
    property string fontFamily: hasLubrifont
        ? "WDXL Lubrifont TC"
        : (hasSegoeVariable ? "Segoe UI Variable Text" : "Segoe UI")
    property string fontFamilyDisplay: hasLubrifont
        ? "WDXL Lubrifont TC"
        : (hasSegoeVariableDisplay ? "Segoe UI Variable Display" : fontFamily)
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
