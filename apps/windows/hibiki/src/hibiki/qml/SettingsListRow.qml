import QtQuick
import QtQuick.Layouts

Rectangle {
    id: root

    property var tokens
    property string titleText: ""
    property string descriptionText: ""
    property bool alwaysShowDescription: false
    property string descriptionObjectName: ""
    property bool inlineDescription: false
    property bool showDivider: true
    default property alias actionData: actionRow.data

    readonly property bool showInlineDescription: alwaysShowDescription && descriptionText.length > 0
    readonly property bool showBubbleDescription: !alwaysShowDescription && descriptionText.length > 0

    color: "transparent"
    Layout.fillWidth: true
    implicitHeight: inlineDescription
        ? rowLayout.implicitHeight + 10
        : Math.max(50, rowLayout.implicitHeight + 10)

    RowLayout {
        id: rowLayout
        anchors.fill: parent
        anchors.leftMargin: 9
        anchors.rightMargin: 9
        anchors.topMargin: 5
        anchors.bottomMargin: 5
        spacing: 9

        GridLayout {
            Layout.fillWidth: true
            columns: root.inlineDescription ? 2 : 1
            columnSpacing: root.tokens.spacingSmall
            rowSpacing: 1
            RowLayout {
                Layout.row: 0
                Layout.column: 0
                Layout.fillWidth: !root.inlineDescription || !root.showInlineDescription
                Layout.alignment: Qt.AlignVCenter
                spacing: 6

                UiLabel {
                    id: titleLabel
                    tokens: root.tokens
                    kind: bodyKind
                    Layout.alignment: Qt.AlignVCenter
                    text: root.titleText
                    font.pixelSize: root.tokens.fontSizeBody
                    font.weight: Font.Normal
                    elide: Text.ElideRight
                    HoverHandler { id: titleHover }
                    CompactToolTip {
                        tokens: root.tokens
                        active: !root.showBubbleDescription && titleHover.hovered && titleLabel.truncated
                        text: root.titleText
                    }
                }
                InfoBubbleBadge {
                    visible: root.showBubbleDescription
                    tokens: root.tokens
                    text: root.descriptionText
                    externalHovered: titleHover.hovered
                    Layout.alignment: Qt.AlignVCenter
                }
                Item { Layout.fillWidth: true }
            }
            UiLabel {
                id: descriptionLabel
                objectName: root.descriptionObjectName.length > 0
                    ? root.descriptionObjectName : root.objectName + "_descriptionLabel"
                visible: root.showInlineDescription
                tokens: root.tokens
                kind: noteKind
                Layout.row: root.inlineDescription ? 0 : 1
                Layout.column: root.inlineDescription ? 1 : 0
                Layout.fillWidth: true
                Layout.alignment: Qt.AlignVCenter
                text: root.descriptionText
                maximumLineCount: 1
                elide: Text.ElideRight
                wrapMode: Text.NoWrap
                HoverHandler { id: descriptionHover }
                CompactToolTip {
                    tokens: root.tokens
                    active: descriptionHover.hovered && descriptionLabel.truncated
                    text: root.descriptionText
                }
            }
        }

        RowLayout {
            id: actionRow
            spacing: root.tokens.spacingSmall
            Layout.preferredWidth: implicitWidth
            Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
        }
    }

    SettingsRowDivider {
        objectName: root.objectName + "_divider"
        tokens: root.tokens
        visible: root.showDivider
    }
}
