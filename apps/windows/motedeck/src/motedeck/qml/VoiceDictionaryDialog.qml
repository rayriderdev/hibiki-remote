// 语音输入常用字字典编辑器：同时用于离线 Breeze-ASR-26 与云端 AI
// （Gemini / Groq / OpenAI）的词汇提示与识别后错字自动替换。
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import MoteDeckSettings 1.0

SettingsDialog {
    id: root
    objectName: "voiceDictionaryDialog"
    title: qsTr("常用字字典")
    titleNote: qsTr("添加专有名词、人名或常用术语可提升识别率；填写「常误辨为」会在识别后自动替换为正确词。")
    preferredWidth: 660
    closeButtonObjectName: "voiceDictionaryCloseButton"
    standardButtons: Dialog.NoButton

    property string editingOriginalWord: ""
    property bool bulkMode: false
    property string statusText: ""
    property bool statusIsError: false

    function resetForm() {
        editingOriginalWord = ""
        wordField.text = ""
        aliasesField.text = ""
    }

    function submitForm() {
        statusText = ""
        statusIsError = false
        const word = wordField.text.trim()
        if (word.length === 0) {
            statusText = qsTr("请先输入正确词汇")
            statusIsError = true
            wordField.forceActiveFocus()
            return
        }
        const ok = SettingsController.upsertVoiceDictionaryEntry(
            editingOriginalWord,
            word,
            aliasesField.text,
            true
        )
        if (!ok) {
            statusText = qsTr("保存失败，请检查词汇内容")
            statusIsError = true
            return
        }
        statusText = editingOriginalWord.length > 0
            ? qsTr("已更新词汇「%1」").arg(word)
            : qsTr("已添加词汇「%1」").arg(word)
        resetForm()
        wordField.forceActiveFocus()
    }

    function loadEntryForEdit(entry) {
        statusText = ""
        statusIsError = false
        bulkMode = false
        editingOriginalWord = String(entry.word || "")
        wordField.text = String(entry.word || "")
        aliasesField.text = String(entry.aliases || "")
        wordField.forceActiveFocus()
    }

    onAboutToShow: {
        statusText = ""
        statusIsError = false
        bulkMode = false
        resetForm()
    }

    contentItem: ColumnLayout {
        spacing: root.tokens.spacingMedium

        // 单笔添加／编辑区
        ColumnLayout {
            Layout.fillWidth: true
            visible: !root.bulkMode
            spacing: 8

            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                CompactTextField {
                    id: wordField
                    objectName: "voiceDictWordField"
                    tokens: root.tokens
                    Layout.preferredWidth: 190
                    maximumLength: 64
                    placeholderText: qsTr("正确词（如 響）")
                    onAccepted: root.submitForm()
                }

                CompactTextField {
                    id: aliasesField
                    objectName: "voiceDictAliasesField"
                    tokens: root.tokens
                    Layout.fillWidth: true
                    placeholderText: qsTr("常误辨为（选填，逗号分隔，如 摩特碟克, 莫特戴克）")
                    onAccepted: root.submitForm()
                }

                CompactButton {
                    objectName: "voiceDictSubmitButton"
                    tokens: root.tokens
                    highlighted: true
                    text: root.editingOriginalWord.length > 0
                        ? qsTr("保存修改") : qsTr("+ 添加")
                    enabled: wordField.text.trim().length > 0
                    onClicked: root.submitForm()
                }

                CompactButton {
                    objectName: "voiceDictCancelEditButton"
                    tokens: root.tokens
                    flat: true
                    visible: root.editingOriginalWord.length > 0
                    text: qsTr("取消")
                    onClicked: root.resetForm()
                }
            }

            // 字典条目列表
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 280
                radius: root.tokens.cornerRadiusCard
                color: root.tokens.surfaceMuted
                border.width: root.tokens.hairlineWidth
                border.color: root.tokens.border

                ListView {
                    id: dictListView
                    objectName: "voiceDictListView"
                    anchors.fill: parent
                    anchors.margins: 8
                    clip: true
                    spacing: 6
                    model: SettingsController.voiceDictionaryEntries
                    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                    delegate: Rectangle {
                        required property var modelData
                        required property int index
                        width: ListView.view ? ListView.view.width : 580
                        height: entryRow.implicitHeight + 14
                        radius: root.tokens.cornerRadiusControl
                        color: root.tokens.surface
                        border.width: root.tokens.hairlineWidth
                        border.color: String(modelData.word) === root.editingOriginalWord
                            ? root.tokens.accent : root.tokens.border

                        RowLayout {
                            id: entryRow
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.leftMargin: 10
                            anchors.rightMargin: 8
                            spacing: 10

                            CompactSwitch {
                                tokens: root.tokens
                                checked: modelData.enabled === true
                                Accessible.name: qsTr("启用词汇")
                                onToggled: SettingsController.setVoiceDictionaryEntryEnabled(
                                    String(modelData.word || ""), checked)
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                Layout.minimumWidth: 0
                                spacing: 2

                                UiLabel {
                                    tokens: root.tokens
                                    text: String(modelData.word || "")
                                    font.weight: Font.Medium
                                    opacity: modelData.enabled === true ? 1.0 : 0.5
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }

                                UiLabel {
                                    tokens: root.tokens
                                    kind: noteKind
                                    opacity: modelData.enabled === true ? 1.0 : 0.5
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                    text: String(modelData.aliases || "").length > 0
                                        ? qsTr("自动替换：%1").arg(String(modelData.aliases))
                                        : qsTr("仅词汇提示（无固定替换）")
                                }
                            }

                            CompactButton {
                                tokens: root.tokens
                                flat: true
                                text: qsTr("编辑")
                                onClicked: root.loadEntryForEdit(modelData)
                            }

                            CompactButton {
                                tokens: root.tokens
                                flat: true
                                text: qsTr("删除")
                                onClicked: {
                                    const w = String(modelData.word || "")
                                    if (SettingsController.removeVoiceDictionaryEntry(w)
                                            && root.editingOriginalWord === w) {
                                        root.resetForm()
                                    }
                                }
                            }
                        }
                    }

                    UiLabel {
                        anchors.centerIn: parent
                        width: parent.width - 32
                        visible: dictListView.count === 0
                        tokens: root.tokens
                        kind: noteKind
                        wrapMode: Text.WordWrap
                        horizontalAlignment: Text.AlignHCenter
                        text: qsTr("字典目前为空。添加人名、专业术语或常见同音错字后，离线与云端语音识别都会自动参考。")
                    }
                }
            }
        }

        // 批量导入区
        ColumnLayout {
            Layout.fillWidth: true
            visible: root.bulkMode
            spacing: 8

            UiLabel {
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("每行一笔，支持「正确词」或「正确词 = 误辨1, 误辨2」格式，导入后会自动合并到现有字典：")
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 240
                radius: root.tokens.cornerRadiusCard
                color: root.tokens.surface
                border.width: root.tokens.hairlineWidth
                border.color: root.tokens.border

                ScrollView {
                    anchors.fill: parent
                    anchors.margins: 8
                    clip: true

                    TextArea {
                        id: bulkTextArea
                        objectName: "voiceDictBulkTextArea"
                        wrapMode: TextEdit.Wrap
                        color: root.tokens.textPrimary
                        font.family: root.tokens.fontFamily
                        font.pixelSize: root.tokens.fontSizeBody
                        background: null
                        placeholderText: qsTr("例如：\n響 = 想, 享\nBreeze-ASR\n联发科")
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8

                Item { Layout.fillWidth: true }

                CompactButton {
                    objectName: "voiceDictBulkApplyButton"
                    tokens: root.tokens
                    highlighted: true
                    text: qsTr("导入并合并")
                    enabled: bulkTextArea.text.trim().length > 0
                    onClicked: {
                        const count = SettingsController.importVoiceDictionaryBulk(bulkTextArea.text)
                        if (count > 0) {
                            root.statusText = qsTr("已导入 %1 笔词汇").arg(count)
                            root.statusIsError = false
                            root.bulkMode = false
                        } else {
                            root.statusText = qsTr("没有检测到有效的词汇行")
                            root.statusIsError = true
                        }
                    }
                }
            }
        }

        // 底部栏
        RowLayout {
            Layout.fillWidth: true
            spacing: root.tokens.spacingSmall

            CompactButton {
                objectName: "voiceDictToggleBulkButton"
                tokens: root.tokens
                flat: true
                text: root.bulkMode ? qsTr("返回列表") : qsTr("批量导入…")
                onClicked: {
                    root.statusText = ""
                    root.statusIsError = false
                    if (!root.bulkMode) {
                        bulkTextArea.text = SettingsController.exportVoiceDictionaryBulk()
                    }
                    root.bulkMode = !root.bulkMode
                }
            }

            UiLabel {
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                elide: Text.ElideRight
                color: root.statusIsError ? root.tokens.errorColor : root.tokens.textSecondary
                text: root.statusText.length > 0
                    ? root.statusText
                    : qsTr("已启用 %1 / %2 笔词汇")
                        .arg(SettingsController.voiceDictionaryCount)
                        .arg(SettingsController.voiceDictionaryTotalCount)
            }

            CompactButton {
                objectName: "closeVoiceDictionaryButton"
                tokens: root.tokens
                text: qsTr("关闭")
                onClicked: root.close()
            }
        }
    }
}
