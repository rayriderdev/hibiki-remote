import QtQuick
import QtQuick.Controls
import MoteDeckSettings 1.0

// 點擊視窗左上角圖示彈出的圖示風格選擇：
// 1. MoteDeck 經典：0.2.0 版本的老膠囊圖示
// 2. Milo 經典：目前預設圖示
// 點擊任意一項立即儲存生效並關閉視窗。
SettingsDialog {
    id: root
    objectName: "brandIconDialog"
    title: qsTr("选择图标")
    closeButtonObjectName: "closeBrandIconDialogButton"
    preferredWidth: 420

    component IconOption: AbstractButton {
        id: option
        property int mode: 0
        property string label: ""
        property string note: ""
        property string previewSource: ""
        readonly property bool selected: SettingsController.brandIconMode === option.mode
        width: parent.width
        implicitHeight: 56
        hoverEnabled: true
        Accessible.name: label + "，" + note

        contentItem: Item {
            Image {
                id: preview
                anchors.left: parent.left
                anchors.leftMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                width: 32
                height: 32
                source: option.previewSource
                sourceSize.width: 32 * Screen.devicePixelRatio
                sourceSize.height: 32 * Screen.devicePixelRatio
                mipmap: true
                smooth: true
                fillMode: Image.PreserveAspectFit
            }

            Column {
                anchors.left: preview.right
                anchors.leftMargin: 16
                anchors.verticalCenter: parent.verticalCenter
                spacing: 2
                UiLabel {
                    tokens: root.tokens
                    kind: bodyKind
                    text: option.label
                    color: root.tokens.textPrimary
                }
                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    text: option.note
                    color: root.tokens.textSecondary
                }
            }

            Rectangle {
                anchors.right: parent.right
                anchors.rightMargin: 8
                anchors.verticalCenter: parent.verticalCenter
                width: 16
                height: 16
                radius: 8
                color: option.selected ? root.tokens.accent : "transparent"
                border.width: 1
                border.color: option.selected ? root.tokens.accent : root.tokens.border

                IconGlyph {
                    tokens: root.tokens
                    anchors.centerIn: parent
                    glyph: "\uE73E"
                    glyphSize: 10
                    color: root.tokens.accentText
                    visible: option.selected
                }
            }
        }

        background: Rectangle {
            radius: root.tokens.cornerRadiusControl
            color: option.hovered ? root.tokens.hover : "transparent"
            Behavior on color { ColorAnimation { duration: 80 } }
        }

        onClicked: {
            SettingsController.setBrandIconMode(option.mode)
            root.close()
        }
    }

    contentItem: Column {
        spacing: root.tokens.spacingSmall

        IconOption {
            mode: 0
            label: qsTr("響 · 暗紫")
            note: qsTr("默认图标")
            previewSource: root.tokens.darkMode
                ? "assets/brand-mark-dark.svg" : "assets/brand-mark.svg"
        }

        IconOption {
            mode: 1
            label: qsTr("響 · 简约")
            note: qsTr("极简纯色图标")
            previewSource: root.tokens.darkMode
                ? "assets/brand-mark-classic-dark.svg" : "assets/brand-mark-classic.svg"
        }
    }
}
