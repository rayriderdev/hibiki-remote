import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import MoteDeckSettings 1.0

// 關於：產品標識 + 版本，下面是作者 / 官網 / 使用說明三條外鏈。
SettingsDialog {
    id: root
    objectName: "aboutDialog"
    title: qsTr("关于")
    closeButtonObjectName: "closeAboutDialogButton"
    preferredWidth: 400

    component LinkRow: AbstractButton {
        id: row
        property string label: ""
        property string value: ""
        Layout.fillWidth: true
        implicitHeight: 40
        hoverEnabled: true
        // 文字與圖示卡在版心線上；懸停底色用負 inset 向兩側外擴，
        // 不再靠內縮 padding 留出底色空間。
        padding: 0
        leftInset: -10
        rightInset: -10
        Accessible.name: label + " " + value

        contentItem: RowLayout {
            spacing: root.tokens.spacingSmall
            UiLabel {
                tokens: root.tokens
                kind: bodyKind
                text: row.label
                color: root.tokens.textSecondary
            }
            Item { Layout.fillWidth: true }
            UiLabel {
                tokens: root.tokens
                kind: bodyKind
                text: row.value
                color: root.tokens.textPrimary
                elide: Text.ElideRight
                Layout.minimumWidth: 0
            }
            SvgIcon {
                name: "external"
                size: 14
                color: root.tokens.textTertiary
            }
        }

        background: Rectangle {
            radius: root.tokens.cornerRadiusControl
            color: row.down || row.hovered ? root.tokens.hover : "transparent"
            Behavior on color { ColorAnimation { duration: 80 } }
            Rectangle {
                anchors.fill: parent
                anchors.margins: -2
                radius: parent.radius + 2
                color: "transparent"
                border.width: 1
                border.color: root.tokens.accent
                visible: row.visualFocus
            }
        }
    }

    contentItem: ColumnLayout {
        spacing: root.tokens.spacingLarge

        RowLayout {
            Layout.fillWidth: true
            spacing: 14

            // 與安裝檔 / 系統匣圖示一致的產品標識
            Image {
                objectName: "aboutBrandIcon"
                source: SettingsController.brandIconSource
                Layout.minimumWidth: 52
                Layout.preferredWidth: 52
                Layout.maximumWidth: 52
                Layout.minimumHeight: 52
                Layout.preferredHeight: 52
                Layout.maximumHeight: 52
                mipmap: true
                smooth: true
                fillMode: Image.PreserveAspectFit
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Item {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 24
                    MoteDeckWordmark {
                        anchors.left: parent.left
                        anchors.verticalCenter: parent.verticalCenter
                        markHeight: 14
                        color: root.tokens.textPrimary
                    }
                }
                UiLabel {
                    objectName: "aboutVersionLabel"
                    tokens: root.tokens
                    kind: noteKind
                    text: qsTr("版本 %1").arg(SettingsController.applicationVersion)
                }
            }
        }

        UiLabel {
            tokens: root.tokens
            kind: bodyKind
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            color: root.tokens.textSecondary
            text: qsTr("开源免费的蓝牙遥控器驱动，用电视遥控器控制电脑。")
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2

            LinkRow {
                objectName: "aboutAuthorLink"
                label: qsTr("作者")
                value: "rayriderdev"
                onClicked: SettingsController.openAuthorPage()
            }
            LinkRow {
                objectName: "aboutWebsiteLink"
                label: qsTr("官网")
                value: "rayriderdev.github.io/hibiki-remote"
                onClicked: SettingsController.openWebsite()
            }
            LinkRow {
                objectName: "aboutUsageLink"
                label: qsTr("使用方法")
                value: qsTr("查看说明")
                onClicked: SettingsController.openUsageGuide()
            }
            LinkRow {
                objectName: "aboutLicenseLink"
                label: qsTr("许可证")
                value: "GPL-3.0-only"
                onClicked: SettingsController.openLicense()
            }
        }

        // GPL-3.0 §5(a)：派生版本必須保留上游歸屬與修改聲明。
        UiLabel {
            objectName: "aboutAttributionLabel"
            tokens: root.tokens
            kind: noteKind
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            color: root.tokens.textTertiary
            text: qsTr("基于 HZDavy/MoteDeck 与 open-voice-bridge（ZSTDJan/windows-remote-mic-app）的 Windows 实现改造，GPL-3.0-only；完整归属与改动声明见安装目录的 ATTRIBUTION 文档。")
        }
    }
}
