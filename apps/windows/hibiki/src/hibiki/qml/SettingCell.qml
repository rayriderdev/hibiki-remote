import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// .split 中的一格：標題放大且不加粗，說明預設以懸停／觸摸氣泡顯示。
Item {
    id: root

    property var tokens
    property string titleText: ""
    property string descriptionText: ""
    property bool alwaysShowDescription: false
    property string titleObjectName: ""
    default property alias actions: actionHolder.data

    readonly property bool showInlineDescription: alwaysShowDescription && descriptionText.length > 0
    readonly property bool showBubbleDescription: !alwaysShowDescription && descriptionText.length > 0

    implicitHeight: 54

    RowLayout {
        anchors.fill: parent
        spacing: 10

        Item {
            id: cellTitleArea
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            implicitHeight: 22
            Layout.alignment: Qt.AlignVCenter

            Row {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                spacing: 6

                Label {
                    id: cellTitleLabel
                    objectName: root.titleObjectName
                    width: root.showInlineDescription
                        ? implicitWidth
                        : Math.min(implicitWidth,
                            Math.max(0, cellTitleArea.width - (cellBubble.visible ? 26 : 0)))
                    text: root.titleText
                    font.family: root.tokens.fontFamily
                    font.pixelSize: root.tokens.fontSizeBody
                    font.weight: Font.Normal
                    lineHeight: 22
                    lineHeightMode: Text.FixedHeight
                    color: root.tokens.textPrimary
                    elide: Text.ElideRight
                    anchors.verticalCenter: parent.verticalCenter

                    HoverHandler { id: cellTitleHover }
                }
                InfoBubbleBadge {
                    id: cellBubble
                    visible: root.showBubbleDescription
                    tokens: root.tokens
                    text: root.descriptionText
                    externalHovered: cellTitleHover.hovered
                    anchors.verticalCenter: parent.verticalCenter
                }
                Label {
                    visible: root.showInlineDescription
                    width: Math.max(0, cellTitleArea.width - cellTitleLabel.width - 8)
                    text: root.descriptionText
                    font.family: root.tokens.fontFamily
                    font.pixelSize: root.tokens.fontSizeSmall
                    font.weight: Font.Normal
                    lineHeight: 19
                    lineHeightMode: Text.FixedHeight
                    color: root.tokens.textTertiary
                    elide: Text.ElideRight
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
        }

        RowLayout {
            id: actionHolder
            spacing: 4
            Layout.alignment: Qt.AlignVCenter
        }
    }
}
