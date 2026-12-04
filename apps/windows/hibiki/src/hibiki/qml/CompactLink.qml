import QtQuick
import QtQuick.Controls

// 稿裡的 .link：12px / 600，accent-text 色，padding 0 4，圓角 6，懸停淺底，無下劃線。
CompactButton {
    id: root

    flat: true
    implicitHeight: 24
    implicitWidth: contentItem.implicitWidth + 8
    leftPadding: 4
    rightPadding: 4
    font.pixelSize: tokens ? tokens.fontSizeSmall : 14
    font.weight: Font.Normal

    contentItem: Label {
        text: root.text
        font: root.font
        color: root.enabled ? root.tokens.textPrimary : root.tokens.textTertiary
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }

    background: Rectangle {
        radius: 6
        color: root.hovered || root.down ? root.tokens.hover : "transparent"
    }

    HoverHandler {
        cursorShape: root.enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
    }
}
