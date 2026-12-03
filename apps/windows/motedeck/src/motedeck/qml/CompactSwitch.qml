import QtQuick
import QtQuick.Controls

// 開關：38×22，圓角膠囊；關閉態淺灰軌 + 白色滑塊，開啟態墨黑軌 + 反色滑塊。
Switch {
    id: root

    property var tokens

    hoverEnabled: true
    implicitWidth: 38
    implicitHeight: 22
    padding: 0
    spacing: 0

    indicator: Rectangle {
        objectName: root.objectName + "_track"
        implicitWidth: 38
        implicitHeight: 22
        width: implicitWidth
        height: implicitHeight
        x: 0
        y: (root.height - height) / 2
        radius: height / 2
        readonly property bool useAuroraTrack:
            root.enabled && root.checked && root.tokens.darkMode
        color: !root.enabled
            ? root.tokens.surfaceMuted
            : root.checked
                ? (root.hovered ? root.tokens.accentHover : root.tokens.accent)
                : root.tokens.darkMode
                    ? (root.hovered ? "#37265C" : "#2A1C4A")
                    : (root.hovered ? "#C6BED9" : "#DAD4E8")
        gradient: useAuroraTrack ? auroraTrackGradient : null
        border.width: root.tokens.darkMode && !root.checked ? 1 : 0
        border.color: root.tokens.borderStrong
        opacity: root.enabled ? 1 : 0.48

        Gradient {
            id: auroraTrackGradient
            orientation: Gradient.Horizontal
            GradientStop { position: 0.0; color: root.hovered ? "#C084FC" : "#A855F7" }
            GradientStop { position: 1.0; color: root.hovered ? "#67E8F9" : "#22D3EE" }
        }

        Rectangle {
            objectName: root.objectName + "_thumb"
            width: 16
            height: 16
            x: root.checked ? parent.width - width - 3 : 3
            y: 3
            radius: width / 2
            color: root.checked
                ? "#FFFFFF"
                : root.tokens.darkMode ? "#B9A5DF" : "#FFFFFF"

            Behavior on x {
                NumberAnimation {
                    duration: 120
                    easing.type: Easing.OutCubic
                }
            }
        }

        Behavior on color {
            ColorAnimation { duration: 90 }
        }
    }
}
