import QtQuick
import QtQuick.Controls

// 精簡「?」說明徽章：滑鼠懸停（含整列標題區）或觸摸點擊時以氣泡顯示說明文字。
Item {
    id: root

    property var tokens
    property string text: ""
    property bool externalHovered: false
    property real maximumTextWidth: 320
    property bool pinned: false

    visible: text.length > 0
    implicitWidth: 20
    implicitHeight: 20

    readonly property bool bubbleActive: text.length > 0
        && (pinned || badgeHover.hovered || externalHovered)

    onTextChanged: if (text.length === 0) pinned = false
    onVisibleChanged: if (!visible) pinned = false

    Rectangle {
        anchors.centerIn: parent
        width: 18
        height: 18
        radius: 9
        color: root.bubbleActive ? root.tokens.accentSoft : "transparent"
        border.width: root.tokens.hairlineWidth
        border.color: root.bubbleActive
            ? root.tokens.accentLine : root.tokens.borderStrong
    }

    Text {
        anchors.centerIn: parent
        text: "?"
        color: root.bubbleActive
            ? root.tokens.accent : root.tokens.textTertiary
        font.family: root.tokens.fontFamily
        font.pixelSize: 12
        font.weight: Font.Normal
    }

    HoverHandler {
        id: badgeHover
        cursorShape: Qt.PointingHandCursor
        onHoveredChanged: {
            if (!hovered && !root.externalHovered)
                root.pinned = false
        }
    }

    TapHandler {
        onTapped: root.pinned = !root.pinned
    }

    CompactToolTip {
        id: tip
        tokens: root.tokens
        persistent: true
        maximumTextWidth: root.maximumTextWidth
        active: root.bubbleActive
        text: root.text
    }
}
