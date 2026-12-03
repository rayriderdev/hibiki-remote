import QtQuick
import QtQuick.Controls

// 三種按鈕外觀，與高保真稿 v2 一致（高 30，圓角 8，13px，內部間距 6）：
//   flat        —— .btn-t 透明底，懸停淺底，padding 0 8，text2
//   outlined    —— .btn2 白底 line2 描邊，padding 0 12，500
//   highlighted —— .btn1 墨黑實心，padding 0 14，600
// inverse：放在深色主卡上（btn-t 文字 #d4d4d4；btn2 #f2f2f2 底 #141414 字）
Button {
    id: root

    property var tokens
    property int compactMinimumWidth: 0
    property bool subduedText: false
    property bool inverse: false
    // 尾隨圖示（稿裡 btn-t 後的 external / chevron），14px
    property string trailingIcon: ""
    // 直角樣式：只給「造訪官網 / 下載外掛程式」這類弱化文字入口用
    property bool radiusless: false

    readonly property int sidePadding: flat ? 8 : highlighted ? 14 : 12
    readonly property color textColor: !enabled
        ? tokens.textTertiary
        : inverse
            ? (highlighted || !flat ? "#1E1B2E" : "#E9DDFC")
            : highlighted
                ? tokens.accentText
                : flat
                    ? tokens.textSecondary
                    : subduedText ? tokens.textTertiary : tokens.textPrimary

    hoverEnabled: true
    implicitHeight: tokens ? tokens.buttonHeight : 30
    implicitWidth: Math.max(compactMinimumWidth,
        contentItem.implicitWidth + leftPadding + rightPadding)
    leftPadding: sidePadding
    rightPadding: sidePadding
    topPadding: 0
    bottomPadding: 0
    font.family: tokens ? tokens.fontFamily : "Segoe UI"
    font.pixelSize: tokens ? tokens.fontSizeBody : 13
    font.weight: highlighted ? Font.DemiBold : flat ? Font.Normal : Font.Medium

    contentItem: Item {
        implicitWidth: buttonLabel.implicitWidth
            + (trailing.visible ? trailing.width + contentRow.spacing : 0)
        implicitHeight: contentRow.implicitHeight

        Row {
            id: contentRow
            anchors.centerIn: parent
            spacing: 6

            Label {
                id: buttonLabel
                text: root.text
                color: root.textColor
                font: root.font
                // 只依賴按鈕可用寬度，避免與 Row 寬度互相綁定導致寬度為 0
                width: Math.max(0, Math.min(implicitWidth, root.availableWidth
                    - (trailing.visible ? trailing.width + contentRow.spacing : 0)))
                elide: Text.ElideRight
                anchors.verticalCenter: parent.verticalCenter
            }
            SvgIcon {
                id: trailing
                visible: root.trailingIcon.length > 0
                name: root.trailingIcon
                size: 14
                color: root.inverse ? "#a3a3a3" : root.tokens.textTertiary
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }

    background: Rectangle {
        radius: root.radiusless ? 0 : root.tokens.cornerRadiusControl
        readonly property bool useFantasyGradient:
            !root.inverse && !root.flat && root.highlighted && root.tokens.darkMode
        color: root.inverse
            ? (root.flat
                ? (root.down || root.hovered ? Qt.rgba(1, 1, 1, 0.14) : "transparent")
                : (root.down ? "#E9DDFC" : root.hovered ? "#FFFFFF" : "#F6F2FF"))
            : root.flat
                ? (root.down || root.hovered ? root.tokens.hover : "transparent")
                : root.highlighted
                    ? (root.down
                        ? root.tokens.accentPressed
                        : root.hovered
                            ? root.tokens.accentHover
                            : root.tokens.accent)
                    : (root.down || root.hovered ? root.tokens.surfaceMuted : root.tokens.surface)
        gradient: useFantasyGradient ? fantasyButtonGradient : null
        border.width: root.flat
            ? 0
            : (root.highlighted && root.tokens.darkMode && !root.inverse)
                ? 1
                : (root.highlighted ? 0 : root.tokens.hairlineWidth)
        border.color: root.inverse
            ? Qt.rgba(1, 1, 1, 0.85)
            : (root.highlighted && root.tokens.darkMode)
                ? (root.hovered ? Qt.rgba(0.95, 0.82, 1.0, 0.72) : Qt.rgba(0.85, 0.65, 1.0, 0.42))
                : root.tokens.borderStrong
        opacity: root.enabled ? 1 : (root.tokens.darkMode ? 0.50 : 0.42)
        Behavior on color { ColorAnimation { duration: 90 } }

        Gradient {
            id: fantasyButtonGradient
            orientation: Gradient.Horizontal
            GradientStop {
                position: 0.0
                color: root.down ? "#7E22CE" : root.hovered ? "#A855F7" : "#9333EA"
            }
            GradientStop {
                position: 1.0
                color: root.down ? "#A21CAF" : root.hovered ? "#E879F9" : "#C026D3"
            }
        }

        // 鍵盤/遙控器導航的焦點環，滑鼠點擊時不顯示
        Rectangle {
            anchors.fill: parent
            anchors.margins: -3
            radius: parent.radius + 3
            color: "transparent"
            border.width: 2
            border.color: root.tokens.darkMode ? root.tokens.accentSecondary : root.tokens.accent
            visible: root.visualFocus
        }
    }
}
