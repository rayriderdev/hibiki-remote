import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 設定行（稿裡的 .row）：
//   標題放大且不加粗（Font.Normal），非必要說明預設收納至懸停／觸摸氣泡（InfoBubbleBadge），
//   需要常駐顯示動態狀態時可設定 alwaysShowDescription: true。
Item {
    id: root

    property var tokens
    property string titleText: ""
    property string descriptionText: ""
    property bool alwaysShowDescription: false
    property bool showDivider: true
    // 標題固定寬度（稿裡的 168px），0 表示標題自適應
    property int titleWidth: 0
    property bool inlineLabel: false
    property int rowHeight: 54
    property string titleObjectName: ""
    // 標題右側緊跟的內容（稿裡語音頁 .lbl 之後的 pill）
    property alias trailingData: trailingHolder.data
    default property alias actions: actionHolder.data

    readonly property bool inlineMode: titleWidth > 0 || inlineLabel
    readonly property bool showInlineDescription: alwaysShowDescription && descriptionText.length > 0
    readonly property bool showBubbleDescription: !alwaysShowDescription && descriptionText.length > 0

    implicitHeight: showInlineDescription && !inlineMode ? Math.max(rowHeight, 66) : rowHeight

    RowLayout {
        anchors.fill: parent
        spacing: 12

        RowLayout {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            spacing: 8
            visible: root.inlineMode

            Label {
                id: titleLabelCompact
                objectName: root.inlineMode ? root.titleObjectName : ""
                text: root.titleText
                font.family: root.tokens.fontFamily
                font.pixelSize: root.tokens.fontSizeBody
                font.weight: Font.Normal
                lineHeight: 22
                lineHeightMode: Text.FixedHeight
                color: root.tokens.textPrimary
                Layout.alignment: Qt.AlignVCenter
                Layout.preferredWidth: root.titleWidth > 0 ? root.titleWidth
                    : titleLabelCompact.implicitWidth
                elide: Text.ElideRight

                HoverHandler { id: compactTitleHover }
            }
            InfoBubbleBadge {
                visible: root.showBubbleDescription
                tokens: root.tokens
                text: root.descriptionText
                externalHovered: compactTitleHover.hovered
                Layout.alignment: Qt.AlignVCenter
            }
            Label {
                visible: root.showInlineDescription
                text: root.descriptionText
                font.family: root.tokens.fontFamily
                font.pixelSize: root.tokens.fontSizeSmall
                font.weight: Font.Normal
                lineHeight: 19
                lineHeightMode: Text.FixedHeight
                color: root.tokens.textTertiary
                Layout.alignment: Qt.AlignVCenter
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                elide: Text.ElideRight
            }
            Item {
                visible: !root.showInlineDescription
                Layout.fillWidth: true
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Layout.alignment: Qt.AlignVCenter
            spacing: 2
            visible: !root.inlineMode

            Item {
                id: stackedTitleBox
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                implicitHeight: 22

                Row {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 6

                    Label {
                        id: titleLabel
                        objectName: !root.inlineMode ? root.titleObjectName : ""
                        width: Math.min(implicitWidth,
                            Math.max(0, stackedTitleBox.width - (stackedBubble.visible ? 26 : 0)))
                        text: root.titleText
                        font.family: root.tokens.fontFamily
                        font.pixelSize: root.tokens.fontSizeBody
                        font.weight: Font.Normal
                        lineHeight: 22
                        lineHeightMode: Text.FixedHeight
                        color: root.tokens.textPrimary
                        elide: Text.ElideRight
                        anchors.verticalCenter: parent.verticalCenter

                        HoverHandler { id: stackedTitleHover }
                    }
                    InfoBubbleBadge {
                        id: stackedBubble
                        visible: root.showBubbleDescription
                        tokens: root.tokens
                        text: root.descriptionText
                        externalHovered: stackedTitleHover.hovered
                        anchors.verticalCenter: parent.verticalCenter
                    }
                }
            }
            Label {
                text: root.descriptionText
                font.family: root.tokens.fontFamily
                font.pixelSize: root.tokens.fontSizeSmall
                font.weight: Font.Normal
                lineHeight: 19
                lineHeightMode: Text.FixedHeight
                color: root.tokens.textTertiary
                elide: Text.ElideRight
                Layout.fillWidth: true
                visible: root.showInlineDescription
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
