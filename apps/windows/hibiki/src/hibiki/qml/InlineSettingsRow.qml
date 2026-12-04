import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 設定行（語音頁／首次啟動頁／彈出視窗共用）：
//   標題放大且預設不加粗（Font.Normal）；非必要說明預設收納於懸停／觸摸氣泡（InfoBubbleBadge），
//   若該列需常駐顯示動態摘要（如目前輪換順序、已配置數量），可設 alwaysShowDescription: true。
Item {
    id: root

    property var tokens
    property string titleText: ""
    property int titleFontWeight: Font.Normal
    property string descriptionText: ""
    property bool alwaysShowDescription: false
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

    readonly property bool showInlineDescription: alwaysShowDescription && descriptionText.length > 0
    readonly property bool showBubbleDescription: !alwaysShowDescription && descriptionText.length > 0

    implicitHeight: showInlineDescription ? 68 : 54
    Layout.fillWidth: true

    RowLayout {
        anchors.fill: parent
        spacing: 12

        Column {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Layout.alignment: Qt.AlignVCenter
            spacing: 2

            Row {
                width: parent.width
                spacing: 6

                Label {
                    id: titleLabel
                    objectName: root.objectName.length > 0
                        ? root.objectName + "_titleLabel" : ""
                    width: Math.min(implicitWidth,
                        Math.max(0, parent.width - (rowInfoBadge.visible ? 26 : 0)))
                    text: root.titleText
                    font.family: root.tokens.fontFamily
                    font.pixelSize: root.tokens.fontSizeBody
                    font.weight: root.titleFontWeight
                    lineHeight: 22
                    lineHeightMode: Text.FixedHeight
                    verticalAlignment: Text.AlignVCenter
                    color: root.tokens.textPrimary
                    elide: Text.ElideRight
                    anchors.verticalCenter: parent.verticalCenter
                    HoverHandler { id: titleHover }
                    CompactToolTip {
                        tokens: root.tokens
                        active: !root.showBubbleDescription && titleHover.hovered && titleLabel.truncated
                        text: root.titleText
                    }
                }

                InfoBubbleBadge {
                    id: rowInfoBadge
                    visible: root.showBubbleDescription
                    tokens: root.tokens
                    text: root.descriptionText
                    externalHovered: titleHover.hovered
                    anchors.verticalCenter: parent.verticalCenter
                }
            }

            Label {
                id: descriptionLabel
                objectName: root.descriptionObjectName.length > 0
                    ? root.descriptionObjectName
                    : root.objectName.length > 0
                        ? root.objectName + "_descriptionLabel" : ""
                visible: root.showInlineDescription
                width: parent.width
                text: root.descriptionText
                font.family: root.tokens.fontFamily
                font.pixelSize: root.tokens.fontSizeSmall
                font.weight: Font.Normal
                lineHeight: 19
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
