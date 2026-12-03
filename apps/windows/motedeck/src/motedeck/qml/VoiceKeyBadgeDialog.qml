// 語音鍵徽章視窗：定義方框裡的單字/圖示和字色；系統匣指示目前語音模式
// 用的就是同一份徽章，切換提示氣泡的字色也跟隨這裡選的顏色。
// SettingsController is a QML singleton - see main.qml.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import MoteDeckSettings 1.0

SettingsDialog {
    id: root
    objectName: "voiceKeyBadgeDialog"
    title: qsTr("语音键徽章")
    titleNote: qsTr("方框里的单字用于托盘指示当前语音模式。")
    preferredWidth: 440
    closeButtonObjectName: "voiceKeyBadgeCloseButton"
    standardButtons: Dialog.Ok | Dialog.Cancel

    property int slot: 0
    // 開啟時後端算好的預設顯示（命名取首字 / 未命名取序號）。
    property string autoDisplay: ""
    // 本機暫存的選擇：點「確定」才寫入設定。
    property string pendingText: ""
    property string pendingGlyph: ""
    property string pendingColor: ""
    // 底色：空=跟隨系統深淺模式，dark=黑底（預設字自動變白），light=白底。
    property string pendingBg: ""

    // 預置圖示：Segoe Fluent/MDL2 的常用字形，系統匣渲染用同一套字型。
    readonly property var glyphOptions: [
        { "code": "E720", "name": qsTr("麦克风") },
        { "code": "E765", "name": qsTr("键盘") },
        { "code": "E767", "name": qsTr("音量") },
        { "code": "E8BD", "name": qsTr("消息") },
        { "code": "E787", "name": qsTr("日历") },
        { "code": "E713", "name": qsTr("设置") }
    ]
    // 預置字色；空字串表示跟隨主題（只換字色，方框底色不變）。
    readonly property var colorOptions: [
        { "value": "", "name": qsTr("默认") },
        { "value": "#0078D4", "name": qsTr("蓝") },
        { "value": "#C42B1C", "name": qsTr("红") },
        { "value": "#0F7B0F", "name": qsTr("绿") },
        { "value": "#CA5010", "name": qsTr("橙") },
        { "value": "#8764B8", "name": qsTr("紫") },
        { "value": "#038387", "name": qsTr("青") },
        { "value": "#E3008C", "name": qsTr("品红") }
    ]
    // 預置底色；空字串表示跟隨系統深淺模式自動切換。
    readonly property var bgOptions: [
        { "value": "", "name": qsTr("跟系统") },
        { "value": "dark", "name": qsTr("黑底") },
        { "value": "light", "name": qsTr("白底") }
    ]

    // 預覽方框與系統匣 PNG 同一套配色：底色用所選深淺（未選則跟系統），
    // 字色用所選顏色；黑底時預設黑字自動變白字。
    readonly property bool previewDark:
        root.pendingBg === "dark"
        || (root.pendingBg.length === 0 && root.tokens.darkMode)
    readonly property color previewBackground:
        root.previewDark ? "#18181b" : "#ffffff"
    readonly property color previewBorder:
        root.previewDark ? "#7a7a80" : "#d6d6db"
    readonly property color previewText:
        root.pendingColor.length > 0
            ? root.pendingColor
            : (root.previewDark ? "#ffffff" : "#121214")
    readonly property string previewDisplay:
        root.pendingGlyph.length > 0
            ? String.fromCharCode(parseInt(root.pendingGlyph, 16))
            : (root.pendingText.length > 0
                ? root.pendingText : root.autoDisplay)
    readonly property string iconFontFamily:
        Qt.fontFamilies().indexOf("Segoe Fluent Icons") >= 0
            ? "Segoe Fluent Icons"
            : Qt.fontFamilies().indexOf("Segoe MDL2 Assets") >= 0
                ? "Segoe MDL2 Assets" : root.tokens.fontFamily

    // 「跟系統」色塊：深淺漸變示意兩種主題都會跟隨。
    Gradient {
        id: bgSystemGradient
        orientation: Gradient.Horizontal
        GradientStop { position: 0.0; color: "#18181b" }
        GradientStop { position: 1.0; color: "#ffffff" }
    }

    function openForSlot(slotId) {
        root.slot = Number(slotId)
        root.pendingText = ""
        root.pendingGlyph = ""
        root.pendingColor = ""
        root.pendingBg = ""
        root.autoDisplay = ""
        const rows = SettingsController.voiceKeyConfigs
        for (var i = 0; i < rows.length; i++) {
            if (Number(rows[i].id) !== root.slot)
                continue
            const row = rows[i]
            root.pendingText = String(row.badgeText || "")
            root.pendingGlyph = String(row.badgeGlyph || "")
            root.pendingColor = String(row.badgeColor || "")
            root.pendingBg = String(row.badgeBg || "")
            // 自動顯示規則與後端一致：命名取首字，未命名取清單序號。
            if (row.badgeAuto) {
                root.autoDisplay = String(row.badgeDisplay || "")
            } else {
                const name = String(row.name || "").trim()
                root.autoDisplay = name.length > 0
                    ? name.charAt(0) : String(i + 1)
            }
            break
        }
        root.open()
    }

    onAccepted: {
        SettingsController.setVoiceKeyConfigBadge(
            root.slot, root.pendingText, root.pendingGlyph,
            root.pendingColor, root.pendingBg)
    }

    // 左側標籤列統一寬度，四行的控件從同一條豎線開始，避免參差不齊。
    readonly property real labelColumnWidth: 36

    contentItem: ColumnLayout {
        spacing: root.tokens.spacingLarge

        // 預覽條：整條淺底圓角，左邊是系統匣實際觀感，右邊一句說明。
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 72
            radius: 10
            color: root.tokens.surfaceMuted

            RowLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: root.tokens.spacingMedium

                Rectangle {
                    id: badgePreview
                    objectName: "voiceKeyBadgePreview"
                    Layout.preferredWidth: 48
                    Layout.preferredHeight: 48
                    radius: 12
                    color: root.previewBackground
                    border.width: 2
                    border.color: root.previewBorder

                    Label {
                        anchors.centerIn: parent
                        visible: root.previewDisplay.length > 0
                        text: root.previewDisplay
                        font.family: root.pendingGlyph.length > 0
                            ? root.iconFontFamily : root.tokens.fontFamily
                        font.pixelSize: root.pendingGlyph.length > 0 ? 24 : 22
                        font.bold: root.pendingGlyph.length === 0
                        renderType: Text.QtRendering
                        color: root.previewText
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                }

                UiLabel {
                    Layout.fillWidth: true
                    tokens: root.tokens
                    kind: noteKind
                    wrapMode: Text.WordWrap
                    text: root.autoDisplay.length > 0
                        ? qsTr("留空单字按默认显示“%1”。").arg(root.autoDisplay)
                        : qsTr("留空单字按默认规则显示。")
                }
            }
        }

        GridLayout {
            Layout.fillWidth: true
            columns: 2
            columnSpacing: root.tokens.spacingMedium
            rowSpacing: root.tokens.spacingMedium

            // 單字：最多一個字元；輸入後清掉圖示選擇。
            UiLabel {
                tokens: root.tokens
                kind: noteKind
                Layout.preferredWidth: root.labelColumnWidth
                Layout.alignment: Qt.AlignLeft | Qt.AlignVCenter
                text: qsTr("单字")
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                CompactTextField {
                    id: badgeTextField
                    objectName: "voiceKeyBadgeTextField"
                    tokens: root.tokens
                    Layout.preferredWidth: 96
                    maximumLength: 1
                    placeholderText: root.autoDisplay.length > 0
                        ? root.autoDisplay : qsTr("1")
                    text: root.pendingText
                    Accessible.name: qsTr("单字")
                    onTextEdited: {
                        root.pendingText = text
                        if (text.length > 0)
                            root.pendingGlyph = ""
                    }
                }
                Item { Layout.fillWidth: true }
            }

            // 圖示：選取後清掉單字；再點一次取消回到單字。
            UiLabel {
                tokens: root.tokens
                kind: noteKind
                Layout.preferredWidth: root.labelColumnWidth
                Layout.alignment: Qt.AlignLeft | Qt.AlignVCenter
                text: qsTr("图标")
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                Repeater {
                    model: root.glyphOptions

                    delegate: AbstractButton {
                        id: glyphOption
                        required property var modelData
                        readonly property bool selected:
                            root.pendingGlyph === String(modelData.code)
                        objectName: "voiceKeyBadgeGlyph_" + String(modelData.code)
                        Layout.preferredWidth: 36
                        Layout.preferredHeight: 36
                        hoverEnabled: true
                        Accessible.name: String(modelData.name)
                        onClicked: {
                            if (selected) {
                                root.pendingGlyph = ""
                                return
                            }
                            root.pendingGlyph = String(modelData.code)
                            root.pendingText = ""
                            badgeTextField.text = ""
                        }
                        contentItem: Rectangle {
                            radius: 8
                            color: glyphOption.selected
                                ? root.tokens.accentSoft
                                : glyphOption.hovered
                                    ? root.tokens.buttonHover
                                    : root.tokens.surface
                            border.width: 1
                            border.color: glyphOption.selected
                                ? root.tokens.accent : root.tokens.border

                            IconGlyph {
                                anchors.centerIn: parent
                                tokens: root.tokens
                                glyph: String.fromCharCode(
                                    parseInt(glyphOption.modelData.code, 16))
                                glyphSize: 16
                                color: glyphOption.selected
                                    ? root.tokens.accent
                                    : root.tokens.textSecondary
                            }
                        }
                        HoverHandler {
                            cursorShape: Qt.PointingHandCursor
                        }
                    }
                }
                Item { Layout.fillWidth: true }
            }

            // 顏色：只換字色，方框底色仍按深淺模式。
            UiLabel {
                tokens: root.tokens
                kind: noteKind
                Layout.preferredWidth: root.labelColumnWidth
                Layout.alignment: Qt.AlignLeft | Qt.AlignVCenter
                text: qsTr("颜色")
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                Repeater {
                    model: root.colorOptions

                    delegate: AbstractButton {
                        id: colorOption
                        required property var modelData
                        readonly property bool selected:
                            root.pendingColor === String(modelData.value)
                        objectName: "voiceKeyBadgeColor_"
                            + (String(modelData.value).length > 0
                                ? String(modelData.value) : "default")
                        Layout.preferredWidth: 28
                        Layout.preferredHeight: 28
                        hoverEnabled: true
                        Accessible.name: String(modelData.name)
                        onClicked: root.pendingColor = String(modelData.value)
                        contentItem: Rectangle {
                            radius: 14
                            color: String(colorOption.modelData.value).length > 0
                                ? String(colorOption.modelData.value)
                                : "transparent"
                            border.width: colorOption.selected ? 2 : 1
                            border.color: colorOption.selected
                                ? root.tokens.accent : root.tokens.border

                            IconGlyph {
                                anchors.centerIn: parent
                                visible: colorOption.selected
                                tokens: root.tokens
                                glyph: "\uE73E"
                                glyphSize: 12
                                color: colorOption.modelData.value.length > 0
                                    ? "#ffffff" : root.tokens.accent
                            }
                        }
                        HoverHandler {
                            cursorShape: Qt.PointingHandCursor
                        }
                    }
                }
                Item { Layout.fillWidth: true }
            }

            // 底色：強制方框深淺；「跟系統」隨 Windows 深淺模式自動切換。
            // 切黑底時預設黑字自動變白字，所選彩字不變。
            UiLabel {
                tokens: root.tokens
                kind: noteKind
                Layout.preferredWidth: root.labelColumnWidth
                Layout.alignment: Qt.AlignLeft | Qt.AlignVCenter
                text: qsTr("底色")
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                Repeater {
                    model: root.bgOptions

                    delegate: AbstractButton {
                        id: bgOption
                        required property var modelData
                        readonly property bool isSystem:
                            String(modelData.value).length === 0
                        readonly property bool selected:
                            root.pendingBg === String(modelData.value)
                        objectName: "voiceKeyBadgeBg_"
                            + (isSystem ? "system" : String(modelData.value))
                        Layout.preferredWidth: 28
                        Layout.preferredHeight: 28
                        hoverEnabled: true
                        Accessible.name: String(modelData.name)
                        onClicked: root.pendingBg = String(modelData.value)
                        contentItem: Rectangle {
                            radius: 8
                            color: bgOption.isSystem ? "transparent" : (
                                String(bgOption.modelData.value) === "dark"
                                    ? "#18181b" : "#ffffff")
                            gradient: bgOption.isSystem ? bgSystemGradient : null
                            border.width: bgOption.selected ? 2 : 1
                            border.color: bgOption.selected
                                ? root.tokens.accent : root.tokens.border

                            IconGlyph {
                                anchors.centerIn: parent
                                visible: bgOption.selected
                                tokens: root.tokens
                                glyph: "\uE73E"
                                glyphSize: 12
                                color: bgOption.isSystem
                                    ? root.tokens.accent
                                    : (String(bgOption.modelData.value) === "dark"
                                        ? "#ffffff" : "#121214")
                            }
                        }
                        HoverHandler {
                            cursorShape: Qt.PointingHandCursor
                        }
                    }
                }
                Item { Layout.fillWidth: true }
            }
        }
    }
}
