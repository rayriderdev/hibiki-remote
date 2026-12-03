import QtQuick
import QtQuick.Controls

// 側欄底部的遙控器電量環：36px，綠色（低電量為紅），中心顯示百分比。
Item {
    id: root

    property var tokens
    property int level: -1
    readonly property bool available: level >= 0 && level <= 100
    readonly property bool low: available && level <= 20
    readonly property color progressColor: low
        ? tokens.errorColor : tokens.successColor

    implicitWidth: 36
    implicitHeight: 36
    activeFocusOnTab: false
    Accessible.role: Accessible.StaticText
    Accessible.name: available
        ? qsTr("遥控器电量 %1%").arg(level)
        : qsTr("遥控器电量不可用")

    Canvas {
        id: ring
        anchors.fill: parent
        antialiasing: true

        onPaint: {
            const ctx = getContext("2d")
            const strokeWidth = 3
            // 半徑留 0.5px 餘量：3px 描邊的外沿若正好貼住 Canvas 邊界，
            // 上下左右的最外圈會被裁掉，圓環看起來像被切平
            const radius = Math.min(width, height) / 2 - strokeWidth / 2 - 0.5
            const centerX = width / 2
            const centerY = height / 2

            ctx.reset()
            ctx.lineWidth = strokeWidth
            ctx.lineCap = "butt"

            ctx.beginPath()
            ctx.strokeStyle = root.tokens.borderStrong
            ctx.arc(centerX, centerY, radius, 0, Math.PI * 2, false)
            ctx.stroke()

            if (root.available && root.level > 0) {
                const start = -Math.PI / 2
                ctx.beginPath()
                ctx.strokeStyle = root.progressColor
                ctx.arc(centerX, centerY, radius, start,
                        start + Math.PI * 2 * root.level / 100, false)
                ctx.stroke()
            }
        }
    }

    // 數字 11/12 600 mono；「%」 8px / 500 text3，與數字同一行內聯
    Text {
        anchors.centerIn: parent
        textFormat: Text.RichText
        text: root.available
            ? String(root.level) + "<span style=\"font-size:8px;font-weight:500;color:"
                + root.tokens.textTertiary + "\">%</span>"
            : "—"
        font.family: root.tokens.fontFamily
        font.letterSpacing: -0.22
        font.pixelSize: 11
        font.weight: Font.DemiBold
        color: root.available ? root.tokens.textPrimary : root.tokens.textTertiary
    }

    onLevelChanged: ring.requestPaint()
    onProgressColorChanged: ring.requestPaint()
    Component.onCompleted: ring.requestPaint()
}
