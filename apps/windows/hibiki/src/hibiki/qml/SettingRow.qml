import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 設定行（稿裡的 .row）：
//   .h44 → 行高 48，標題與說明橫排、基線對齊、間距 12（標題可固定 168 寬）
//   .h60 → 行高 64，標題 13/18 在上，說明 12/16 在下，間距 2
//   右側 .act 間距 4；行尾 1px line 分隔線。
Item {
    id: root

    property var tokens
    property string titleText: ""
    property string descriptionText: ""
    property bool showDivider: true
    // 標題固定寬度（稿裡的 168px），0 表示標題自適應
    property int titleWidth: 0
    property bool inlineLabel: false
    property int rowHeight: 48
    property string titleObjectName: ""
    // 標題右側緊跟的內容（稿裡語音頁 .lbl 之後的 pill）
    property alias trailingData: trailingHolder.data
    default property alias actions: actionHolder.data

    readonly property bool inlineMode: titleWidth > 0 || inlineLabel

    implicitHeight: rowHeight

    RowLayout {
        anchors.fill: parent
        spacing: 12

        RowLayout {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            spacing: 12
            visible: root.inlineMode

            Label {
                id: titleLabelCompact
                objectName: root.inlineMode ? root.titleObjectName : ""
                text: root.titleText
                font.family: root.tokens.fontFamily
                font.pixelSize: 13
                font.weight: Font.DemiBold
                lineHeight: 18
                lineHeightMode: Text.FixedHeight
                color: root.tokens.textPrimary
                Layout.alignment: Qt.AlignBaseline
                Layout.preferredWidth: root.titleWidth > 0 ? root.titleWidth
                    : titleLabelCompact.implicitWidth
                elide: Text.ElideRight
            }
            Label {
                text: root.descriptionText
                font.family: root.tokens.fontFamily
                font.pixelSize: 12
                lineHeight: 16
                lineHeightMode: Text.FixedHeight
                color: root.tokens.textTertiary
                Layout.alignment: Qt.AlignBaseline
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                elide: Text.ElideRight
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Layout.alignment: Qt.AlignVCenter
            spacing: 2
            visible: !root.inlineMode

            Label {
                id: titleLabel
                objectName: !root.inlineMode ? root.titleObjectName : ""
                text: root.titleText
                font.family: root.tokens.fontFamily
                font.pixelSize: 13
                font.weight: Font.DemiBold
                lineHeight: 18
                lineHeightMode: Text.FixedHeight
                color: root.tokens.textPrimary
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Label {
                text: root.descriptionText
                font.family: root.tokens.fontFamily
                font.pixelSize: 12
                lineHeight: 16
                lineHeightMode: Text.FixedHeight
                color: root.tokens.textTertiary
                elide: Text.ElideRight
                Layout.fillWidth: true
                visible: text.length > 0
            }
        }

        RowLayout {
            id: trailingHolder
            spacing: 4
            visible: children.length > 0
            Layout.alignment: Qt.AlignVCenter
        }

        RowLayout {
            id: actionHolder
            spacing: 4
            Layout.alignment: Qt.AlignVCenter
        }
    }

    Rectangle {
        visible: root.showDivider
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: root.tokens.hairlineWidth
        color: root.tokens.line
    }
}
