import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 設定行（語音頁用，稿裡的 .h60 .row）：
//   行高 64；左側 .lbl 標題 13/18 600 + 說明 12/16 text3（間距 2，超長省略）；
//   其後是 .pill 狀態（gap 12），最右 .act 編輯控件和動作（gap 4）；行尾 1px line。
Item {
    id: root

    property var tokens
    property string titleText: ""
    property int titleFontWeight: Font.DemiBold
    property string descriptionText: ""
    property string descriptionObjectName: ""
    property bool descriptionNeverElide: false
    property string stateText: ""
    property color stateColor: tokens.textSecondary
    // 狀態是否以 pill 展示（語音鍵行把狀態寫進說明裡，不顯示 pill）
    property bool statePillVisible: true
    readonly property bool stateOk: Qt.colorEqual(stateColor, tokens.successColor)
    readonly property bool stateNeutral: Qt.colorEqual(stateColor, tokens.textSecondary)
        || Qt.colorEqual(stateColor, tokens.disabledText)
    // 相容舊呼叫
    property int titleWidth: 72
    property real editorColumnWidth: 0
    property bool editorColumnVisible: editorRow.children.length > 0
    property int stateColumnWidth: 0
    property int actionColumnWidth: 0
    property bool showDivider: true
    property alias editorData: editorRow.data
    default property alias actionData: actionRow.data

    implicitHeight: 64
    Layout.fillWidth: true

    RowLayout {
        anchors.fill: parent
        spacing: 12

        Column {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Layout.alignment: Qt.AlignVCenter
            spacing: 2

            Label {
                id: titleLabel
                objectName: root.objectName.length > 0
                    ? root.objectName + "_titleLabel" : ""
                width: Math.min(implicitWidth, parent.width)
                text: root.titleText
                font.family: root.tokens.fontFamily
                font.pixelSize: 13
                font.weight: root.titleFontWeight
                lineHeight: 18
                lineHeightMode: Text.FixedHeight
                verticalAlignment: Text.AlignVCenter
                color: root.tokens.textPrimary
                elide: Text.ElideRight
                HoverHandler { id: titleHover }
                CompactToolTip {
                    tokens: root.tokens
                    active: titleHover.hovered && titleLabel.truncated
                    text: root.titleText
                }
            }

            Label {
                id: descriptionLabel
                objectName: root.descriptionObjectName.length > 0
                    ? root.descriptionObjectName
                    : root.objectName.length > 0
                        ? root.objectName + "_descriptionLabel" : ""
                visible: root.descriptionText.length > 0
                width: parent.width
                text: root.descriptionText
                font.family: root.tokens.fontFamily
                font.pixelSize: 12
                lineHeight: 16
                lineHeightMode: Text.FixedHeight
                verticalAlignment: Text.AlignVCenter
                color: root.tokens.textTertiary
                wrapMode: Text.NoWrap
                elide: root.descriptionNeverElide ? Text.ElideNone : Text.ElideRight
                HoverHandler { id: descriptionHover }
                CompactToolTip {
                    tokens: root.tokens
                    active: descriptionHover.hovered && descriptionLabel.truncated
                    text: root.descriptionText
                }
            }
        }

        StatusPill {
            objectName: root.objectName.length > 0
                ? root.objectName + "_stateLabel" : ""
            property string text: root.stateText
            visible: root.statePillVisible && root.stateText.length > 0
            tokens: root.tokens
            label: root.stateText
            ok: root.stateOk
            dotColor: root.stateOk || root.stateNeutral ? "transparent" : root.stateColor
            Layout.alignment: Qt.AlignVCenter
        }

        RowLayout {
            spacing: 4
            Layout.alignment: Qt.AlignRight | Qt.AlignVCenter

            RowLayout {
                id: editorRow
                objectName: root.objectName.length > 0
                    ? root.objectName + "_editorColumn" : ""
                visible: root.editorColumnVisible
                spacing: 4
                Layout.alignment: Qt.AlignVCenter
            }

            RowLayout {
                id: actionRow
                objectName: root.objectName.length > 0
                    ? root.objectName + "_actionColumn" : ""
                visible: children.length > 0
                spacing: 4
                Layout.alignment: Qt.AlignVCenter
            }
        }
    }

    SettingsRowDivider {
        objectName: root.objectName + "_divider"
        tokens: root.tokens
        visible: root.showDivider
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
    }
}
