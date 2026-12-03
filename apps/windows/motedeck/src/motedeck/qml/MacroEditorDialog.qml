// 可編輯的鍵盤巨集管理器與動作選擇器：支援新建、改名、增刪改排步驟
// （按鍵組合、輸入文字、延遲毫秒）並在按鍵頁一鍵綁定到任意遙控器手勢。
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import MoteDeckSettings 1.0

SettingsDialog {
    id: root
    objectName: "macroEditorDialog"
    title: qsTr("键盘宏")
    titleNote: qsTr("按顺序执行多个按键组合、输入文字与延迟停顿；修改宏后已绑定的按键会立即生效。")
    preferredWidth: 740
    closeButtonObjectName: "macroEditorCloseButton"
    standardButtons: Dialog.NoButton

    // pickerMode=true 時從按鍵動作面板開啟，底部顯示「儲存並綁定到此按鍵」。
    property bool pickerMode: false
    property string initialMacroId: ""
    property string editingMacroId: ""
    property string editingName: ""
    // 目前正在編輯的步驟數組：[{type: "key"|"text"|"delay", hotkey, text, ms}]
    property var editingSteps: []
    property string errorText: ""
    signal macroSelected(string macroId)

    ShortcutRecorderDialog {
        id: macroKeyRecorder
        tokens: root.tokens
        onChordAccepted: function(chord) {
            root.appendKeyStep(chord)
        }
    }

    function openManager() {
        pickerMode = false
        initialMacroId = ""
        open()
    }

    function openPicker(currentMacroId) {
        pickerMode = true
        initialMacroId = String(currentMacroId || "")
        open()
    }

    function loadMacroById(macroId) {
        errorText = ""
        const macros = SettingsController.keyboardMacros
        for (let i = 0; i < macros.length; ++i) {
            if (String(macros[i].id) === String(macroId)) {
                editingMacroId = String(macros[i].id)
                editingName = String(macros[i].name || "")
                const copied = []
                const rawSteps = macros[i].steps || []
                for (let j = 0; j < rawSteps.length; ++j) {
                    copied.push({
                        type: String(rawSteps[j].type || "key"),
                        hotkey: String(rawSteps[j].hotkey || ""),
                        text: String(rawSteps[j].text || ""),
                        ms: Number(rawSteps[j].ms || 100)
                    })
                }
                editingSteps = copied
                nameField.text = editingName
                return true
            }
        }
        return false
    }

    function startNewMacro() {
        errorText = ""
        editingMacroId = ""
        editingName = ""
        editingSteps = []
        nameField.text = ""
        nameField.forceActiveFocus()
    }

    function appendKeyStep(chord) {
        errorText = ""
        const normalized = SettingsController.normalizeMacroHotkey(String(chord || ""))
        if (!normalized) {
            errorText = qsTr("按键格式无效，请输入或录入有效的快捷键")
            return false
        }
        const next = editingSteps.slice()
        next.push({ type: "key", hotkey: normalized, text: "", ms: 0 })
        editingSteps = next
        keyInputField.text = ""
        return true
    }

    function appendTextStep(value) {
        errorText = ""
        const raw = String(value || "")
        if (raw.length === 0) {
            errorText = qsTr("请输入要输出的文字内容")
            return false
        }
        const next = editingSteps.slice()
        next.push({ type: "text", hotkey: "", text: raw, ms: 0 })
        editingSteps = next
        textInputField.text = ""
        return true
    }

    function appendDelayStep(msText) {
        errorText = ""
        const ms = parseInt(String(msText || "").trim(), 10)
        if (isNaN(ms) || ms < 10 || ms > 10000) {
            errorText = qsTr("延迟时间需为 10 ~ 10000 之间的整数毫秒")
            return false
        }
        const next = editingSteps.slice()
        next.push({ type: "delay", hotkey: "", text: "", ms: ms })
        editingSteps = next
        return true
    }

    function moveStep(index, delta) {
        const target = index + delta
        if (index < 0 || target < 0 || index >= editingSteps.length || target >= editingSteps.length)
            return
        const next = editingSteps.slice()
        const item = next.splice(index, 1)[0]
        next.splice(target, 0, item)
        editingSteps = next
    }

    function removeStep(index) {
        if (index < 0 || index >= editingSteps.length)
            return
        const next = editingSteps.slice()
        next.splice(index, 1)
        editingSteps = next
    }

    function stepBadgeLabel(step) {
        if (step.type === "key")
            return qsTr("按键")
        if (step.type === "text")
            return qsTr("文字")
        return qsTr("延迟")
    }

    function stepDisplayValue(step) {
        if (step.type === "key")
            return SettingsController.formatMacroHotkey(step.hotkey)
        if (step.type === "text")
            return step.text
        return String(step.ms) + " ms"
    }

    function saveCurrentMacro(bindAfterSave) {
        errorText = ""
        const trimmedName = nameField.text.trim()
        if (trimmedName.length === 0) {
            errorText = qsTr("请先填写宏名称")
            nameField.forceActiveFocus()
            return false
        }
        if (editingSteps.length === 0) {
            errorText = qsTr("请至少添加一个宏步骤（按键、文字或延迟）")
            return false
        }
        const savedId = SettingsController.saveKeyboardMacro(
            editingMacroId,
            trimmedName,
            JSON.stringify(editingSteps)
        )
        if (!savedId) {
            errorText = qsTr("保存失败，请检查宏名称与步骤内容")
            return false
        }
        editingMacroId = savedId
        editingName = trimmedName
        if (bindAfterSave) {
            root.macroSelected(savedId)
            root.close()
        }
        return true
    }

    onAboutToShow: {
        errorText = ""
        if (initialMacroId.length > 0 && loadMacroById(initialMacroId))
            return
        const macros = SettingsController.keyboardMacros
        if (macros.length > 0)
            loadMacroById(macros[0].id)
        else
            startNewMacro()
    }

    contentItem: ColumnLayout {
        spacing: root.tokens.spacingMedium

        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 370
            spacing: root.tokens.spacingMedium

            // 左側：已儲存的宏清單
            Rectangle {
                Layout.preferredWidth: 220
                Layout.fillHeight: true
                radius: root.tokens.cornerRadiusCard
                color: root.tokens.surfaceMuted
                border.width: root.tokens.hairlineWidth
                border.color: root.tokens.border

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        UiLabel {
                            tokens: root.tokens
                            kind: noteKind
                            text: qsTr("已保存的宏 (%1)").arg(SettingsController.keyboardMacroCount)
                            Layout.fillWidth: true
                        }
                        CompactButton {
                            objectName: "newMacroButton"
                            tokens: root.tokens
                            text: qsTr("+ 新建")
                            onClicked: root.startNewMacro()
                        }
                    }

                    ListView {
                        id: macroListView
                        objectName: "macroListView"
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        spacing: 4
                        model: SettingsController.keyboardMacros
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        delegate: Rectangle {
                            required property var modelData
                            required property int index
                            width: ListView.view ? ListView.view.width : 196
                            height: macroRowCol.implicitHeight + 14
                            radius: root.tokens.cornerRadiusControl
                            readonly property bool selected:
                                String(modelData.id) === root.editingMacroId
                            color: selected
                                ? root.tokens.accentSoft
                                : macroMouse.containsMouse
                                    ? root.tokens.buttonHover
                                    : root.tokens.surface
                            border.width: root.tokens.hairlineWidth
                            border.color: selected
                                ? root.tokens.accent : root.tokens.border

                            MouseArea {
                                id: macroMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.loadMacroById(modelData.id)
                            }

                            ColumnLayout {
                                id: macroRowCol
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.verticalCenter: parent.verticalCenter
                                anchors.leftMargin: 10
                                anchors.rightMargin: 10
                                spacing: 2

                                UiLabel {
                                    tokens: root.tokens
                                    text: String(modelData.name || "")
                                    font.weight: Font.Medium
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }
                                UiLabel {
                                    tokens: root.tokens
                                    kind: noteKind
                                    text: String(modelData.summary || "")
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }
                            }
                        }

                        UiLabel {
                            anchors.centerIn: parent
                            width: parent.width - 16
                            visible: macroListView.count === 0
                            tokens: root.tokens
                            kind: noteKind
                            wrapMode: Text.WordWrap
                            horizontalAlignment: Text.AlignHCenter
                            text: qsTr("还没有键盘宏，请在右侧编辑后点击保存。")
                        }
                    }
                }
            }

            // 右側：宏名稱與步驟編輯器
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10

                RowLayout {
                    Layout.fillWidth: true
                    spacing: root.tokens.spacingSmall

                    UiLabel {
                        tokens: root.tokens
                        text: qsTr("宏名称")
                    }
                    CompactTextField {
                        id: nameField
                        objectName: "macroNameField"
                        tokens: root.tokens
                        Layout.fillWidth: true
                        maximumLength: 40
                        placeholderText: qsTr("例如：复制并粘贴、输入邮箱、一键存盘")
                    }
                    CompactButton {
                        objectName: "deleteMacroButton"
                        tokens: root.tokens
                        flat: true
                        visible: root.editingMacroId.length > 0
                        text: qsTr("删除")
                        onClicked: {
                            const idToDelete = root.editingMacroId
                            if (SettingsController.deleteKeyboardMacro(idToDelete)) {
                                const macros = SettingsController.keyboardMacros
                                if (macros.length > 0)
                                    root.loadMacroById(macros[0].id)
                                else
                                    root.startNewMacro()
                            }
                        }
                    }
                }

                // 步驟清單
                Rectangle {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    radius: root.tokens.cornerRadiusCard
                    color: root.tokens.surfaceMuted
                    border.width: root.tokens.hairlineWidth
                    border.color: root.tokens.border

                    ListView {
                        id: stepListView
                        objectName: "macroStepListView"
                        anchors.fill: parent
                        anchors.margins: 8
                        clip: true
                        spacing: 6
                        model: root.editingSteps
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        delegate: Rectangle {
                            required property var modelData
                            required property int index
                            width: ListView.view ? ListView.view.width : 420
                            height: 36
                            radius: root.tokens.cornerRadiusControl
                            color: root.tokens.surface
                            border.width: root.tokens.hairlineWidth
                            border.color: root.tokens.border

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 10
                                anchors.rightMargin: 6
                                spacing: 8

                                UiLabel {
                                    tokens: root.tokens
                                    kind: noteKind
                                    text: String(index + 1) + "."
                                    Layout.preferredWidth: 20
                                }

                                Rectangle {
                                    radius: 4
                                    color: root.tokens.accentSoft
                                    implicitWidth: badgeText.implicitWidth + 12
                                    implicitHeight: 20
                                    UiLabel {
                                        id: badgeText
                                        anchors.centerIn: parent
                                        tokens: root.tokens
                                        kind: noteKind
                                        color: root.tokens.accent
                                        text: root.stepBadgeLabel(modelData)
                                    }
                                }

                                UiLabel {
                                    tokens: root.tokens
                                    Layout.fillWidth: true
                                    Layout.minimumWidth: 0
                                    elide: Text.ElideRight
                                    text: root.stepDisplayValue(modelData)
                                }

                                CompactButton {
                                    tokens: root.tokens
                                    flat: true
                                    compactMinimumWidth: 26
                                    text: "↑"
                                    enabled: index > 0
                                    onClicked: root.moveStep(index, -1)
                                }
                                CompactButton {
                                    tokens: root.tokens
                                    flat: true
                                    compactMinimumWidth: 26
                                    text: "↓"
                                    enabled: index + 1 < root.editingSteps.length
                                    onClicked: root.moveStep(index, 1)
                                }
                                CompactButton {
                                    tokens: root.tokens
                                    flat: true
                                    compactMinimumWidth: 28
                                    text: "×"
                                    onClicked: root.removeStep(index)
                                }
                            }
                        }

                        UiLabel {
                            anchors.centerIn: parent
                            width: parent.width - 24
                            visible: stepListView.count === 0
                            tokens: root.tokens
                            kind: noteKind
                            wrapMode: Text.WordWrap
                            horizontalAlignment: Text.AlignHCenter
                            text: qsTr("尚未添加步骤。请在下方录入按键、输入文字或加入延迟。")
                        }
                    }
                }

                // 添加步驟區（按鍵 / 文字 / 延遲）
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        CompactButton {
                            objectName: "recordMacroKeyButton"
                            tokens: root.tokens
                            text: qsTr("录入按键…")
                            onClicked: macroKeyRecorder.openRecorder()
                        }
                        CompactTextField {
                            id: keyInputField
                            objectName: "macroKeyInputField"
                            tokens: root.tokens
                            Layout.fillWidth: true
                            placeholderText: qsTr("或手动输入快捷键，如 ctrl+c、alt+tab、enter")
                            onAccepted: root.appendKeyStep(text)
                        }
                        CompactButton {
                            objectName: "addMacroKeyButton"
                            tokens: root.tokens
                            text: qsTr("+ 按键")
                            enabled: keyInputField.text.trim().length > 0
                            onClicked: root.appendKeyStep(keyInputField.text)
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        CompactTextField {
                            id: textInputField
                            objectName: "macroTextInputField"
                            tokens: root.tokens
                            Layout.fillWidth: true
                            placeholderText: qsTr("输入要自动打出的文字（支持中英文）")
                            onAccepted: root.appendTextStep(text)
                        }
                        CompactButton {
                            objectName: "addMacroTextButton"
                            tokens: root.tokens
                            text: qsTr("+ 文字")
                            enabled: textInputField.text.length > 0
                            onClicked: root.appendTextStep(textInputField.text)
                        }
                        CompactTextField {
                            id: delayInputField
                            objectName: "macroDelayInputField"
                            tokens: root.tokens
                            Layout.preferredWidth: 74
                            text: "100"
                            placeholderText: "ms"
                            onAccepted: root.appendDelayStep(text)
                        }
                        CompactButton {
                            objectName: "addMacroDelayButton"
                            tokens: root.tokens
                            text: qsTr("+ 延迟")
                            onClicked: root.appendDelayStep(delayInputField.text)
                        }
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: root.tokens.spacingSmall

            UiLabel {
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                visible: root.errorText.length > 0
                color: root.tokens.errorColor
                elide: Text.ElideRight
                text: root.errorText
            }

            Item { Layout.fillWidth: true; visible: root.errorText.length === 0 }

            CompactButton {
                objectName: "saveMacroButton"
                tokens: root.tokens
                highlighted: !root.pickerMode
                text: qsTr("保存宏")
                onClicked: root.saveCurrentMacro(false)
            }

            CompactButton {
                objectName: "saveAndBindMacroButton"
                tokens: root.tokens
                visible: root.pickerMode
                highlighted: true
                text: qsTr("保存并绑定此按键")
                onClicked: root.saveCurrentMacro(true)
            }

            CompactButton {
                objectName: "closeMacroEditorButton"
                tokens: root.tokens
                text: qsTr("关闭")
                onClicked: root.close()
            }
        }
    }
}
