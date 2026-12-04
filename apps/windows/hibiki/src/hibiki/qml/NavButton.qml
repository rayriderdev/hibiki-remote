import QtQuick
import QtQuick.Controls

// 左側導航項：72×56，圖示 20 在上、文字 11/14 在下（間距 4）；選取豎條見 main.qml navigationIndicator。
AbstractButton {
    id: root

    property var tokens
    property string iconName: ""

    checkable: false
    hoverEnabled: true
    implicitWidth: tokens ? tokens.navigationWidth : 76
    implicitHeight: tokens.navigationItemHeight
    padding: 0
    leftInset: 0
    rightInset: 0
    topInset: 0
    bottomInset: 0

    readonly property color ink: checked
        ? (tokens.darkMode ? "#F0ABFC" : tokens.accent)
        : (hovered ? tokens.textPrimary : tokens.textTertiary)

    contentItem: Item {
        Column {
            anchors.centerIn: parent
            spacing: 4

            SvgIcon {
                id: navIcon
                anchors.horizontalCenter: parent.horizontalCenter
                name: root.iconName
                size: 20
                color: root.ink
            }
            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.text
                color: root.ink
                font.family: root.tokens.fontFamily
                font.pixelSize: root.tokens.fontSizeTiny
                font.weight: Font.Normal
                lineHeight: 16
                lineHeightMode: Text.FixedHeight
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
        }
    }

    background: Rectangle {
        objectName: root.objectName + "_background"
        anchors.fill: parent
        anchors.leftMargin: 8
        anchors.rightMargin: 8
        anchors.topMargin: 3
        anchors.bottomMargin: 3
        radius: 10
        color: root.checked
            ? root.tokens.accentSoft
            : root.hovered ? root.tokens.hover : "transparent"
        border.width: root.checked && root.tokens.darkMode ? 1 : 0
        border.color: root.tokens.accentLine
        Behavior on color { ColorAnimation { duration: 90 } }
    }

    // 選取豎條由 main.qml 中共享的 navigationIndicator 繪製（可在各項間滑動）；
    // 這裡只負責新選取圖示的描線動畫。
    onCheckedChanged: if (checked) drawAnimation.restart()

    NumberAnimation {
        id: drawAnimation
        target: navIcon
        property: "drawProgress"
        from: 0
        to: 1
        duration: 520
        easing.type: Easing.InOutCubic
    }
}
