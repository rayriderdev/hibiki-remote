import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import QtQuick.Window
import HibikiSettings 1.0

Item {
    id: root
    signal openDeviceRequested()
    signal openButtonsRequested()
    property var tokens
    VoiceDictionaryDialog {
        id: voiceDictionaryDialog
        tokens: root.tokens
    }
    property var backTabTarget: null
    property var tabTarget: null
    readonly property var firstFocusItem: installVirtualAudioButton
    readonly property var lastFocusItem: testVbCableChannelButton
    // 虛擬音效卡裝好後「安裝」變「解除安裝」：只認端點自檢通過，啟動安裝程式本身不算裝好。
    readonly property bool virtualAudioInstalled: {
        const row = root.checkResult("vb_cable_endpoints")
        return !!row && String(row.status) === "pass"
    }
    // 語音快捷鍵只在語音頁錄入：這個槽號指向正在錄入的那條語音鍵。
    property int voiceRecorderSlot: 1
    // 錄音增益彈出視窗目前編輯的那條語音鍵。
    property int voiceGainSlot: 0
    property string voiceGainKeyName: ""
    // TSF 切換彈出視窗目前編輯的那條語音鍵。
    property int voiceTsfSlot: 0
    // 拖曳排序：正在拖的那條、它原來的位置、放開後要落到的位置，
    // 以及它占的高度（其它行讓位時按這個高度騰空）。
    property int dragVoiceSlot: -1
    property int dragVoiceFromIndex: -1
    property int dragVoiceTargetIndex: -1
    property real dragVoiceRowHeight: 0
    // 彈出視窗自己的「自動」狀態：開關只改這裡，再寫回設定，避免綁定被點擊打斷。
    property bool voiceGainAuto: false
    // Status line of the saved-profile list; the C++ actions return {ok,message}.
    property string voiceProfileMessage: ""
    // Name of the profile currently applied, shown by the compact section row.
    readonly property string activeVoiceProfileName: {
        const rows = SettingsController.voiceProfiles
        for (var i = 0; i < rows.length; i++) {
            if (rows[i].applied)
                return String(rows[i].name || "")
        }
        return ""
    }
    readonly property int settingsStateColumnWidth: 96
    readonly property int settingsActionColumnWidth: tokens.buttonWidth6Chars
    readonly property bool voiceHotkeyBusy: SettingsController.voiceHotkeyBusy
    readonly property bool configurationWriteBusy:
        DiagnosticsController.driverActionRunning
        || DiagnosticsController.vbCableTestRunning
        || SettingsController.bridgeLaunchBusy
        || SettingsController.endpointPreflightBusy
    readonly property bool voiceHotkeyRuntimeBusy:
        String(SettingsController.voiceRuntimeState) === "active"
        || String(SettingsController.voiceRuntimeState) === "mic_confirmed"
        || String(SettingsController.voiceRuntimeState) === "receiving_audio"
        || String(SettingsController.voiceRuntimeState) === "finishing"
    // 頁面在 StackLayout 裡常駐，切走再切回來不會重建；只要警告狀態還在，
    // 每次切回語音頁都要把提醒膠囊重新彈一次。
    onVisibleChanged: {
        if (visible && SettingsController.voiceMicBlockedReason !== "") {
            voiceMicBlockedBubble.dismissed = false
            voiceMicBlockedDismissTimer.restart()
        }
    }

    function checkResult(checkId) {
        const rows = DiagnosticsController.checkResults
        for (var i = 0; i < rows.length; i++) {
            if (String(rows[i].checkId) === checkId)
                return rows[i]
        }
        return null
    }

    function checkState(checkId) {
        if (DiagnosticsController.isRefreshing)
            return qsTr("正在检查")
        const row = checkResult(checkId)
        if (!row)
            return qsTr("未检查")
        if (row.status === "pass")
            return qsTr("正常")
        if (row.status === "manual")
            return qsTr("请手动验证")
        if (checkId === "vb_cable_endpoints")
            return (String(row.detail || "").indexOf("缺少") >= 0
                    || String(row.detail || "").indexOf(qsTr("缺少")) >= 0)
                ? qsTr("点击“安装”") : qsTr("点击“重新检查”")
        if (checkId === "output_endpoint")
            return qsTr("请重新选择端点")
        return qsTr("点击“重新检查”")
    }

    function checkColor(checkId) {
        const state = checkState(checkId)
        if (state === "正常" || state === qsTr("正常"))
            return tokens.successColor
        if (state === "点击“安装”" || state === qsTr("点击“安装”")
                || state === "点击“重新检查”" || state === qsTr("点击“重新检查”")
                || state === "请重新选择端点" || state === qsTr("请重新选择端点"))
            return tokens.errorColor
        if (state === "正在检查" || state === qsTr("正在检查")
                || state === "请手动验证" || state === qsTr("请手动验证"))
            return tokens.voiceAccent
        return tokens.disabledText
    }

    function checkDetail(checkId, fallback) {
        const row = checkResult(checkId)
        return row && String(row.detail).length > 0
            ? qsTr(String(row.detail).trim().replace(/[。；;]+$/, "")) : fallback
    }

    // One entry point for every saved-profile action so the status line and the
    // error reporting stay identical across buttons and dialogs.
    function runVoiceProfileAction(operation, identity, text) {
        const result = SettingsController.mappingPresetAction(
            operation, identity || "", text || "")
        voiceProfileMessage = String(result.message || "")
        return result
    }

    // 輸入名稱會打斷 QML 綁定，儲存後用它把值重新掛回模型。
    function voiceKeyConfigNameText(slotId) {
        const rows = SettingsController.voiceKeyConfigs
        for (var i = 0; i < rows.length; i++) {
            if (Number(rows[i].id) === Number(slotId))
                return String(rows[i].name || "")
        }
        return ""
    }

    // 拖曳排序用：一條語音鍵在清單裡的位置。
    function voiceKeyConfigIndex(slotId) {
        const rows = SettingsController.voiceKeyConfigs
        for (var i = 0; i < rows.length; i++) {
            if (Number(rows[i].id) === Number(slotId))
                return i
        }
        return -1
    }

    SettingsDialog {
        id: driverConfirmDialog
        tokens: root.tokens
        preferredWidth: 390
        objectName: "driverConfirmDialog"
        title: root.virtualAudioInstalled ? qsTr("卸载虚拟音频？") : qsTr("安装虚拟音频？")
        modal: true
        standardButtons: Dialog.Ok | Dialog.Cancel
        onAccepted: DiagnosticsController.launchVbCableSetup()

        contentItem: UiLabel {
            tokens: root.tokens
            kind: bodyKind
            wrapMode: Text.WordWrap
            text: root.virtualAudioInstalled
                ? qsTr("将启动 VB-Audio 官方 VB-CABLE 程序并请求管理员权限；检测到已安装时，请在程序里点击“Remove Driver”完成卸载。卸载后需要重启电脑。")
                : qsTr("将启动 VB-Audio 官方 VB-CABLE 安装程序并请求管理员权限。完成安装后需要重启电脑，再回到这里在“输出端点”里选择 CABLE Input。")
        }
    }

    SettingsDialog {
        id: bridgeTestConfirmDialog
        tokens: root.tokens
        preferredWidth: 390
        objectName: "bridgeTestConfirmDialog"
        title: qsTr("临时停止遥控器服务？")
        modal: true
        standardButtons: Dialog.Ok | Dialog.Cancel
        onAccepted: DiagnosticsController.testVbCableChannelWithBridgeRestart()

        contentItem: UiLabel {
            tokens: root.tokens
            kind: bodyKind
            wrapMode: Text.WordWrap
            text: qsTr("检查虚拟声卡时会发送一小段测试音，并临时停止遥控器服务，结束后自动恢复。此检查不测试语音识别，平时说话不用先点它。")
        }
    }

    // "儲存 / 重新命名 / 複製" all collect one name; the automatic mode tag is
    // appended by the store, so the field never asks for it.
    SettingsDialog {
        id: voiceProfileNameDialog
        objectName: "voiceProfileNameDialog"
        tokens: root.tokens
        preferredWidth: 420
        modal: true
        standardButtons: Dialog.Ok | Dialog.Cancel
        property string operation: "save"
        property string targetId: ""
        property string suggestedName: ""
        title: operation === "rename"
            ? qsTr("重命名配置")
            : operation === "copy"
                ? qsTr("复制配置") : qsTr("保存为配置")
        onAboutToShow: {
            voiceProfileNameField.text = suggestedName
            Qt.callLater(voiceProfileNameField.forceActiveFocus)
        }
        onAccepted: root.runVoiceProfileAction(
            voiceProfileNameDialog.operation,
            voiceProfileNameDialog.targetId,
            voiceProfileNameField.text)

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingSmall
            UiLabel {
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("名字后面会自动加上模式标签：模式1，或模式2 + 麦克风名字。")
            }
            CompactTextField {
                id: voiceProfileNameField
                objectName: "voiceProfileNameField"
                tokens: root.tokens
                Layout.fillWidth: true
                placeholderText: qsTr("配置名称")
                Accessible.name: qsTr("配置名称")
                onAccepted: voiceProfileNameDialog.accept()
            }
        }
    }

    SettingsDialog {
        id: voiceProfileDeleteDialog
        objectName: "voiceProfileDeleteDialog"
        tokens: root.tokens
        preferredWidth: 420
        modal: true
        standardButtons: Dialog.Ok | Dialog.Cancel
        title: qsTr("删除配置？")
        property string pendingProfileId: ""
        property string pendingProfileLabel: ""
        onAccepted: root.runVoiceProfileAction(
            "delete", voiceProfileDeleteDialog.pendingProfileId, "")

        contentItem: UiLabel {
            tokens: root.tokens
            kind: bodyKind
            wrapMode: Text.WordWrap
            text: qsTr("这会删除配置“%1”，删除后无法撤销。当前按键设置和其他配置不受影响。")
                .arg(voiceProfileDeleteDialog.pendingProfileLabel)
        }
    }

    FileDialog {
        id: voiceProfileExportDialog
        objectName: "voiceProfileExportFileDialog"
        title: qsTr("导出配置")
        fileMode: FileDialog.SaveFile
        defaultSuffix: "json"
        nameFilters: [qsTr("配置文件 (*.json)")]
        property string pendingProfileId: ""
        onAccepted: root.runVoiceProfileAction(
            "export", voiceProfileExportDialog.pendingProfileId, selectedFile.toString())
    }

    FileDialog {
        id: voiceProfileImportDialog
        objectName: "voiceProfileImportFileDialog"
        title: qsTr("导入配置")
        fileMode: FileDialog.OpenFile
        nameFilters: [qsTr("配置文件 (*.json)")]
        onAccepted: root.runVoiceProfileAction("import", "", selectedFile.toString())
    }

    FileDialog {
        id: voiceProfileExportAllDialog
        objectName: "voiceProfileExportAllFileDialog"
        title: qsTr("导出全部配置")
        fileMode: FileDialog.SaveFile
        defaultSuffix: "json"
        nameFilters: [qsTr("配置档案 (*.json)")]
        onAccepted: {
            const result = SettingsController.exportAllMappingPresets(
                selectedFile.toString())
            root.voiceProfileMessage = String(result.message || "")
        }
    }

    // One place to browse, apply and maintain every saved profile. Keeping the
    // cards here (instead of inline on the voice page) gives the row actions
    // enough width and keeps the settings page scannable.
    SettingsDialog {
        id: voiceProfileManagerDialog
        objectName: "voiceProfileManagerDialog"
        tokens: root.tokens
        preferredWidth: 680
        title: qsTr("配置档案")
        titleNote: qsTr("切换配置会同时切换按键映射、全部语音键（含顺序与开关）和语音模式")
        closeButtonObjectName: "voiceProfileManagerCloseButton"
        dismissalEnabled: !root.configurationWriteBusy
        // 每次開啟都按磁盤上的最新狀態重建清單，避免拿到啟動時的空快取。
        onOpened: SettingsController.refreshVoiceProfiles()

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingMedium

            ScrollView {
                id: voiceProfileScroll
                objectName: "voiceProfileListScroll"
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(360,
                    Math.max(76, voiceProfileList.implicitHeight))
                clip: true
                contentWidth: availableWidth
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ScrollBar.vertical.policy: ScrollBar.AsNeeded

                ColumnLayout {
                    id: voiceProfileList
                    objectName: "voiceProfileList"
                    width: voiceProfileScroll.availableWidth
                    spacing: 0

                    Repeater {
                        objectName: "voiceProfileRepeater"
                        model: SettingsController.voiceProfiles

                        Rectangle {
                            id: profileRow
                            required property var modelData
                            required property int index
                            readonly property bool automatic:
                                Boolean(modelData.automatic)
                            readonly property bool applied:
                                Boolean(modelData.applied)
                            readonly property string profileId: String(modelData.id)
                            readonly property string conflictText:
                                String(modelData.voice_conflict_text || "")
                            objectName: "voiceProfileRow_"
                                + (automatic ? "global" : String(index))
                            Layout.fillWidth: true
                            implicitHeight: profileColumn.implicitHeight + 12
                            radius: root.tokens.cornerRadiusControl
                            color: applied ? root.tokens.accentSoft : "transparent"

                            ColumnLayout {
                                id: profileColumn
                                anchors.fill: parent
                                anchors.leftMargin: 10
                                anchors.rightMargin: 10
                                anchors.topMargin: 6
                                anchors.bottomMargin: 6
                                spacing: root.tokens.spacingTiny

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: root.tokens.spacingSmall

                                    UiLabel {
                                        id: profileLabel
                                        objectName: "voiceProfileLabel"
                                        tokens: root.tokens
                                        kind: bodyKind
                                        Layout.fillWidth: true
                                        Layout.minimumWidth: 0
                                        text: qsTr(String(profileRow.modelData.label || ""))
                                        font.weight: Font.Normal
                                        elide: Text.ElideRight
                                        HoverHandler { id: profileLabelHover }
                                        CompactToolTip {
                                            tokens: root.tokens
                                            active: profileLabelHover.hovered
                                                && profileLabel.truncated
                                            text: qsTr(String(profileRow.modelData.label || ""))
                                        }
                                    }
                                    UiLabel {
                                        tokens: root.tokens
                                        kind: noteKind
                                        visible: profileRow.applied
                                        text: qsTr("当前使用")
                                        color: root.tokens.successColor
                                        font.weight: Font.Normal
                                    }
                                }

                                UiLabel {
                                    objectName: "voiceProfileConflictLabel"
                                    tokens: root.tokens
                                    kind: noteKind
                                    Layout.fillWidth: true
                                    Layout.minimumWidth: 0
                                    visible: profileRow.conflictText.length > 0
                                    text: qsTr(profileRow.conflictText)
                                    color: root.tokens.errorColor
                                    wrapMode: Text.WordWrap
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: root.tokens.spacingSmall

                                    CompactButton {
                                        objectName: "applyVoiceProfileButton"
                                        tokens: root.tokens
                                        compactMinimumWidth: tokens.buttonWidth4Chars
                                        text: qsTr("应用此配置")
                                        enabled: !root.configurationWriteBusy
                                        onClicked: root.runVoiceProfileAction(
                                            "apply", profileRow.profileId, "")
                                    }
                                    CompactButton {
                                        objectName: "updateVoiceProfileButton"
                                        tokens: root.tokens
                                        compactMinimumWidth: tokens.buttonWidth4Chars
                                        visible: !profileRow.automatic
                                        text: qsTr("更新")
                                        enabled: !root.configurationWriteBusy
                                        onClicked: root.runVoiceProfileAction(
                                            "update", profileRow.profileId, "")
                                    }
                                    Item { Layout.fillWidth: true }
                                    CompactButton {
                                        objectName: "renameVoiceProfileButton"
                                        tokens: root.tokens
                                        compactMinimumWidth: tokens.buttonWidth4Chars
                                        visible: !profileRow.automatic
                                        text: qsTr("重命名")
                                        enabled: !root.configurationWriteBusy
                                        onClicked: {
                                            voiceProfileNameDialog.operation = "rename"
                                            voiceProfileNameDialog.targetId =
                                                profileRow.profileId
                                            voiceProfileNameDialog.suggestedName =
                                                String(profileRow.modelData.name || "")
                                            voiceProfileNameDialog.open()
                                        }
                                    }
                                    CompactButton {
                                        objectName: "copyVoiceProfileButton"
                                        tokens: root.tokens
                                        compactMinimumWidth: tokens.buttonWidth4Chars
                                        text: qsTr("复制")
                                        enabled: !root.configurationWriteBusy
                                        onClicked: {
                                            voiceProfileNameDialog.operation = "copy"
                                            voiceProfileNameDialog.targetId =
                                                profileRow.profileId
                                            voiceProfileNameDialog.suggestedName =
                                                profileRow.automatic
                                                    ? qsTr("全局配置副本")
                                                    : String(profileRow.modelData.name || "")
                                                        + qsTr(" 副本")
                                            voiceProfileNameDialog.open()
                                        }
                                    }
                                    CompactButton {
                                        objectName: "exportVoiceProfileButton"
                                        tokens: root.tokens
                                        compactMinimumWidth: tokens.buttonWidth4Chars
                                        text: qsTr("导出")
                                        enabled: !root.configurationWriteBusy
                                        onClicked: {
                                            voiceProfileExportDialog.pendingProfileId =
                                                profileRow.profileId
                                            voiceProfileExportDialog.open()
                                        }
                                    }
                                    CompactButton {
                                        objectName: "deleteVoiceProfileButton"
                                        tokens: root.tokens
                                        compactMinimumWidth: tokens.buttonWidth4Chars
                                        visible: !profileRow.automatic
                                        text: qsTr("删除")
                                        enabled: !root.configurationWriteBusy
                                        onClicked: {
                                            voiceProfileDeleteDialog.pendingProfileId =
                                                profileRow.profileId
                                            voiceProfileDeleteDialog.pendingProfileLabel =
                                                String(profileRow.modelData.label || "")
                                            voiceProfileDeleteDialog.open()
                                        }
                                    }
                                }
                            }

                            SettingsRowDivider {
                                tokens: root.tokens
                            }
                        }
                    }
                }
            }

            UiLabel {
                objectName: "voiceProfileDialogMessage"
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                visible: text.length > 0
                text: qsTr(root.voiceProfileMessage)
                textFormat: Text.PlainText
                wrapMode: Text.WrapAnywhere
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                CompactButton {
                    objectName: "saveVoiceProfileButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("保存当前为配置")
                    enabled: !root.configurationWriteBusy
                    onClicked: {
                        voiceProfileNameDialog.operation = "save"
                        voiceProfileNameDialog.targetId = ""
                        voiceProfileNameDialog.suggestedName = ""
                        voiceProfileNameDialog.open()
                    }
                }
                CompactButton {
                    objectName: "exportAllVoiceProfilesButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("导出全部")
                    enabled: !root.configurationWriteBusy
                    onClicked: voiceProfileExportAllDialog.open()
                }
                CompactButton {
                    objectName: "importVoiceProfileButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("导入配置")
                    enabled: !root.configurationWriteBusy
                    onClicked: voiceProfileImportDialog.open()
                }
                Item { Layout.fillWidth: true }
                CompactButton {
                    objectName: "closeVoiceProfileManagerButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("关闭")
                    onClicked: voiceProfileManagerDialog.reject()
                }
            }
        }
    }

    // TSF 切換的輸入法選擇視窗：選取後寫回目前編輯的那條語音鍵。
    TsfInputMethodDialog {
        id: tsfInputMethodDialog
        tokens: root.tokens
        onProfileSelected: function(profile) {
            SettingsController.setVoiceKeyConfigTsf(root.voiceTsfSlot, profile)
        }
    }

    // 語音鍵徽章視窗：自訂方框裡的單字/圖示和字色。
    VoiceKeyBadgeDialog {
        id: voiceKeyBadgeDialog
        tokens: root.tokens
    }

    // 語音鍵清單：預設一條，可繼續添加。每條都有自己的名稱、快捷鍵和
    // 麥克風來源；命名會同步到按鍵頁的動作清單。
    SettingsDialog {
        id: voiceKeyManagerDialog
        objectName: "voiceKeyManagerDialog"
        tokens: root.tokens
        preferredWidth: 880
        title: qsTr("语音键配置")
        titleNote: qsTr("可调整顺序、单独停用；插件提供的语音键只能改名")
        helpText: qsTr("录音增益：为当前语音键设置录音增益，仅对当前语音键生效，不同语音键需分别设置。\n\n延迟发送：延迟0.18s触发，用于屏蔽部分输入法（如chatterfly）的短按触发，以实现短按切换模式；可以直接在输入法设置中取消短按触发的输入法（豆包输入法等），无需开启此项。\n\nTSF 切换：按下这条语音键前先切换到所选输入法，用于必须成为当前 TSF 才响应语音的输入法；如果能在输入法自己的设置里把语音设为全局触发，则不需要开启此项。")
        closeButtonObjectName: "voiceKeyManagerCloseButton"
        dismissalEnabled: !root.configurationWriteBusy

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingMedium

            ScrollView {
                id: voiceKeyScroll
                objectName: "voiceKeyListScroll"
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(380,
                    Math.max(96, voiceKeyList.implicitHeight))
                clip: true
                contentWidth: availableWidth
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ScrollBar.vertical.policy: ScrollBar.AsNeeded

                Item {
                    id: voiceKeyHost
                    width: voiceKeyScroll.availableWidth
                    implicitHeight: voiceKeyList.implicitHeight
                    height: implicitHeight

                    ColumnLayout {
                        id: voiceKeyList
                        objectName: "voiceKeyList"
                        width: voiceKeyHost.width
                        spacing: 0

                        Repeater {
                            id: voiceSlotRepeater
                            objectName: "voiceSlotHotkeyRepeater"
                            model: SettingsController.voiceKeyConfigs

                        Rectangle {
                            id: keyCard
                            required property var modelData
                            readonly property int slot: Number(modelData.id)
                            readonly property bool localSource:
                                String(modelData.source) === "local"
                            readonly property bool entryEnabled:
                                modelData.enabled !== false
                            // 外掛程式帶來的語音鍵固定由外掛程式維護：快捷鍵不能改、也不能刪。
                            readonly property bool pluginLocked:
                                Boolean(modelData.locked)
                            readonly property string pluginId:
                                String(modelData.plugin || "")
                            readonly property bool openMexiaKey:
                                pluginId === "openmexia"
                            readonly property bool localAsrKey:
                                pluginId === "local_asr"
                            readonly property bool cloudAsrKey:
                                pluginId === "cloud_asr"
                            readonly property bool directAsrKey:
                                localAsrKey || cloudAsrKey
                            readonly property bool shortcutManaged:
                                Boolean(modelData.shortcutManaged) || pluginLocked || directAsrKey
                            readonly property bool shortPressResend:
                                modelData.shortPressResend === true
                            readonly property bool toggleMode:
                                modelData.toggleMode === true
                            readonly property bool tsfSwitch:
                                modelData.tsfSwitch === true
                            // 拖曳時整行跟着指針走，放開後由後端重排清單。
                            property real dragOffset: 0
                            readonly property bool dragging:
                                root.dragVoiceSlot === slot
                            readonly property int listIndex:
                                root.voiceKeyConfigIndex(slot)
                            // 拖曳時其它行實時讓位，落點那一格空出來當佔位符。
                            readonly property real shiftOffset: {
                                if (root.dragVoiceSlot < 0 || dragging)
                                    return 0
                                const from = root.dragVoiceFromIndex
                                const to = root.dragVoiceTargetIndex
                                if (from < 0 || to < 0 || listIndex < 0)
                                    return 0
                                if (from < to && listIndex > from && listIndex <= to)
                                    return -root.dragVoiceRowHeight
                                if (from > to && listIndex >= to && listIndex < from)
                                    return root.dragVoiceRowHeight
                                return 0
                            }
                            readonly property string slotHotkey: {
                                const entries = SettingsController.voiceSlotHotkeys
                                const value = entries[slot]
                                return value === undefined ? "" : String(value)
                            }

                            objectName: "voiceKeyConfigItem_" + slot
                            Layout.fillWidth: true
                            implicitHeight: keyCardColumn.implicitHeight + 20
                            radius: root.tokens.cornerRadiusControl
                            // 底色跟隨主題：不寫就是預設純白，深色模式下會亮成白塊。
                            color: root.tokens.surface
                            // 拖曳中的那一行浮到其它行上面。
                            z: keyCard.dragging ? 1 : 0
                            transform: Translate {
                                y: keyCard.dragging ? keyCard.dragOffset : keyCard.shiftOffset
                                Behavior on y {
                                    enabled: !keyCard.dragging
                                    NumberAnimation { duration: 140; easing.type: Easing.OutCubic }
                                }
                            }

                            ColumnLayout {
                                id: keyCardColumn
                                anchors.fill: parent
                                anchors.leftMargin: 10
                                anchors.rightMargin: 10
                                anchors.topMargin: 10
                                anchors.bottomMargin: 10
                                spacing: root.tokens.spacingSmall
                                // 停用的語音鍵整條變淡，一眼能看出這台遙控器不會觸發它。
                                opacity: keyCard.entryEnabled ? 1 : 0.5

                                // 預設只占一行；只有選了「本機麥克風」才多出一行錄音裝置。
                                RowLayout {
                                    Layout.fillWidth: true
                                    spacing: root.tokens.spacingSmall

                                    CompactSwitch {
                                        objectName: "voiceKeyEnabledSwitch"
                                        tokens: root.tokens
                                        Layout.alignment: Qt.AlignVCenter
                                        checked: keyCard.entryEnabled
                                        enabled: !root.configurationWriteBusy
                                        Accessible.name: qsTr("启用这条语音键")
                                        onToggled: {
                                            if (checked !== keyCard.entryEnabled)
                                                SettingsController.setVoiceKeyConfigEnabled(
                                                    keyCard.slot, checked)
                                        }
                                    }

                                    // 徽章：方框裡的單字/圖示，系統匣指示目前
                                    // 語音模式也用同一份；點開可自訂字和顏色。
                                    AbstractButton {
                                        id: voiceKeyBadgeButton
                                        objectName: "voiceKeyBadgeButton_" + keyCard.slot
                                        Layout.alignment: Qt.AlignVCenter
                                        Layout.preferredWidth: 26
                                        Layout.preferredHeight: 26
                                        hoverEnabled: true
                                        enabled: !root.configurationWriteBusy
                                        Accessible.name:
                                            qsTr("语音键徽章：%1")
                                                .arg(String(keyCard.modelData.badgeDisplay || ""))
                                        onClicked: voiceKeyBadgeDialog.openForSlot(
                                            keyCard.slot)
                                        contentItem: Rectangle {
                                            radius: 6
                                            color: voiceKeyBadgeButton.hovered
                                                ? root.tokens.buttonHover
                                                : root.tokens.surface
                                            border.width: 1
                                            border.color:
                                                voiceKeyBadgeButton.hovered
                                                    ? root.tokens.accent
                                                    : root.tokens.border

                                            Label {
                                                anchors.centerIn: parent
                                                visible:
                                                    String(keyCard.modelData.badgeDisplay || "").length > 0
                                                text: String(
                                                    keyCard.modelData.badgeDisplay || "")
                                                font.family:
                                                    String(keyCard.modelData.badgeGlyph || "").length > 0
                                                        ? (Qt.fontFamilies().indexOf(
                                                               "Segoe Fluent Icons") >= 0
                                                            ? "Segoe Fluent Icons"
                                                            : "Segoe MDL2 Assets")
                                                        : root.tokens.fontFamily
                                                font.pixelSize:
                                                    String(keyCard.modelData.badgeGlyph || "").length > 0
                                                        ? 13 : 12
                                                font.bold:
                                                    String(keyCard.modelData.badgeGlyph || "").length === 0
                                                renderType: Text.QtRendering
                                                color:
                                                    String(keyCard.modelData.badgeColor || "").length > 0
                                                        ? keyCard.modelData.badgeColor
                                                        : root.tokens.textPrimary
                                                horizontalAlignment: Text.AlignHCenter
                                                verticalAlignment: Text.AlignVCenter
                                            }
                                        }
                                        HoverHandler {
                                            cursorShape: Qt.PointingHandCursor
                                        }
                                    }

                                    CompactTextField {
                                        id: keyNameField
                                        objectName: "voiceKeyNameField"
                                        tokens: root.tokens
                                        Layout.fillWidth: true
                                        Layout.minimumWidth: 96
                                        placeholderText: qsTr("留空为 %1")
                                            .arg(qsTr(String(keyCard.modelData.displayName)))
                                        text: String(keyCard.modelData.name || "")
                                        enabled: !root.configurationWriteBusy
                                        Accessible.name: qsTr("语音键名称")
                                        onEditingFinished: {
                                            SettingsController.setVoiceKeyConfigName(
                                                keyCard.slot, text)
                                            text = Qt.binding(function() {
                                                return root.voiceKeyConfigNameText(
                                                    keyCard.slot)
                                            })
                                        }
                                    }

                                    CompactTextField {
                                        id: keyHotkeyField
                                        objectName: "voiceKeyHotkeyField"
                                        tokens: root.tokens
                                        Layout.preferredWidth: 140
                                        readOnly: true
                                        selectByMouse: false
                                        enabled: !root.voiceHotkeyBusy
                                            && !root.configurationWriteBusy
                                            && !keyCard.shortcutManaged
                                        text: keyCard.slotHotkey.length > 0
                                            ? SettingsController.formatHotkeyText(
                                                keyCard.slotHotkey)
                                            : ""
                                        placeholderText: keyCard.localAsrKey
                                            ? qsTr("本机离线直出")
                                            : keyCard.cloudAsrKey
                                                ? qsTr("云端 AI 直出")
                                                : keyCard.pluginLocked
                                                    ? qsTr("由插件提供")
                                                    : qsTr("尚未录入")
                                        Accessible.name: qsTr("录入语音快捷键")

                                        UiLabel {
                                            objectName: "voiceKeyPluginNote"
                                            tokens: root.tokens
                                            kind: noteKind
                                            visible: keyCard.shortcutManaged
                                            readonly property real noteLeft:
                                                keyHotkeyField.width
                                                    + root.tokens.spacingSmall
                                            readonly property real noteRight:
                                                Math.max(noteLeft,
                                                    voiceKeyGainButton.x
                                                        - keyHotkeyField.x
                                                        - root.tokens.spacingSmall)
                                            x: noteLeft
                                            width: Math.max(0, noteRight - noteLeft)
                                            horizontalAlignment: Text.AlignHCenter
                                            elide: Text.ElideRight
                                            maximumLineCount: 1
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: keyCard.localAsrKey
                                                ? qsTr("离线 Breeze-ASR-26 辨识并直接输入（免虚拟声卡）")
                                                : keyCard.cloudAsrKey
                                                    ? qsTr("云端 AI 语音辨识并直接输入（免虚拟声卡）")
                                                    : keyCard.openMexiaKey
                                                        ? qsTr("来自 OpenMexia 插件，快捷键由插件提供")
                                                        : qsTr("来自 Vokie 插件，快捷键由插件提供")
                                        }
                                    }

                                    CompactButton {
                                        objectName: "recordVoiceHotkeyButton"
                                        tokens: root.tokens
                                        flat: true
                                        compactMinimumWidth: tokens.buttonWidth2Chars
                                        text: qsTr("录入")
                                        opacity: keyCard.shortcutManaged ? 0 : 1
                                        enabled: !keyCard.shortcutManaged
                                        onClicked: {
                                            root.voiceRecorderSlot = keyCard.slot
                                            voiceShortcutRecorder.openRecorder()
                                        }
                                    }

                                    UiLabel {
                                        tokens: root.tokens
                                        kind: noteKind
                                        // 佔位保留，名稱框寬度和其他行保持一致。
                                        opacity: keyCard.pluginLocked ? 0 : 1
                                        text: qsTr("麦克风")
                                    }

                                    SelectionComboBox {
                                        objectName: "voiceKeySourceCombo"
                                        tokens: root.tokens
                                        Layout.preferredWidth: 120
                                        opacity: keyCard.pluginLocked ? 0 : 1
                                        model: SettingsController.voiceSourceOptions
                                        currentIndex: Number(keyCard.modelData.sourceIndex)
                                        onActivated: SettingsController.setVoiceKeyConfigSourceIndex(
                                            keyCard.slot, index)
                                        enabled: !keyCard.pluginLocked
                                            && !root.configurationWriteBusy
                                            && !root.voiceHotkeyBusy
                                        Accessible.name: qsTr("麦克风来源")
                                    }

                                    CompactButton {
                                        objectName: "removeVoiceKeyButton"
                                        tokens: root.tokens
                                        compactMinimumWidth: tokens.buttonWidth4Chars
                                        text: qsTr("删除")
                                        // 外掛程式語音鍵不能刪：隱藏按鈕但保留佔位。
                                        opacity: keyCard.pluginLocked ? 0 : 1
                                        enabled: !keyCard.pluginLocked
                                            && SettingsController.voiceKeyConfigs.length > 1
                                            && !root.configurationWriteBusy
                                        onClicked: SettingsController.removeVoiceKeyConfig(
                                            keyCard.slot)
                                    }

                                    CompactButton {
                                        id: voiceKeyGainButton
                                        objectName: "voiceKeyGainButton"
                                        tokens: root.tokens
                                        // 和「延遲傳送」一樣的固定小方塊，整行不位移。
                                        implicitWidth: 32
                                        Layout.preferredWidth: 32
                                        compactMinimumWidth: 32
                                        leftPadding: 4
                                        rightPadding: 4
                                        flat: !(keyCard.modelData.gainAuto === true
                                            || Number(keyCard.modelData.gainSteps || 0) !== 0)
                                        highlighted: keyCard.modelData.gainAuto === true
                                            || Number(keyCard.modelData.gainSteps || 0) !== 0
                                        enabled: !root.configurationWriteBusy
                                        Accessible.name: qsTr("录音增益")
                                        onClicked: {
                                            root.voiceGainSlot = keyCard.slot
                                            root.voiceGainKeyName = String(
                                                keyCard.modelData.displayName || "")
                                            root.voiceGainAuto =
                                                keyCard.modelData.gainAuto === true
                                            voiceGainSlider.value = root.voiceGainAuto
                                                ? 0
                                                : Number(keyCard.modelData.gainSteps || 0)
                                            voiceGainDialog.open()
                                        }

                                        contentItem: Label {
                                            text: qsTr("录音\n增益")
                                            textFormat: Text.PlainText
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                            color: keyCard.modelData.gainAuto === true
                                                || Number(keyCard.modelData.gainSteps || 0) !== 0
                                                ? root.tokens.accentText
                                                : root.tokens.textSecondary
                                            font.family: root.tokens.fontFamily
                                            font.pixelSize: root.tokens.fontSizeTiny
                                            font.weight: Font.Normal
                                        }
                                    }

                                    CompactButton {
                                        objectName: "voiceKeyShortPressResendButton"
                                        tokens: root.tokens
                                        implicitWidth: 32
                                        Layout.preferredWidth: 32
                                        compactMinimumWidth: 32
                                        leftPadding: 4
                                        rightPadding: 4
                                        opacity: keyCard.shortcutManaged ? 0 : 1
                                        flat: !keyCard.shortPressResend
                                        highlighted: keyCard.shortPressResend
                                        enabled: !keyCard.shortcutManaged
                                            && !root.configurationWriteBusy
                                            && !root.voiceHotkeyBusy
                                        Accessible.name: qsTr("短按延迟发送")
                                        onClicked: SettingsController.setVoiceKeyConfigShortPressResend(
                                            keyCard.slot, !keyCard.shortPressResend)

                                        contentItem: Label {
                                            text: qsTr("延迟\n发送")
                                            textFormat: Text.PlainText
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                            color: keyCard.shortPressResend
                                                ? root.tokens.accentText
                                                : root.tokens.textSecondary
                                            font.family: root.tokens.fontFamily
                                            font.pixelSize: root.tokens.fontSizeTiny
                                            font.weight: Font.Normal
                                        }
                                    }

                                    // 切換模式（例如 Windows Win+H）：按住時點按一次開始，放開時再點按一次結束。
                                    CompactButton {
                                        objectName: "voiceKeyToggleModeButton"
                                        tokens: root.tokens
                                        implicitWidth: 32
                                        Layout.preferredWidth: 32
                                        compactMinimumWidth: 32
                                        leftPadding: 4
                                        rightPadding: 4
                                        opacity: keyCard.shortcutManaged ? 0 : 1
                                        flat: !keyCard.toggleMode
                                        highlighted: keyCard.toggleMode
                                        enabled: !keyCard.shortcutManaged
                                            && !root.configurationWriteBusy
                                            && !root.voiceHotkeyBusy
                                        Accessible.name: qsTr("切换模式（适用 Win+H 等按一下开关的语音输入）")
                                        onClicked: SettingsController.setVoiceKeyConfigToggleMode(
                                            keyCard.slot, !keyCard.toggleMode)

                                        contentItem: Label {
                                            text: qsTr("切换\n模式")
                                            textFormat: Text.PlainText
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                            color: keyCard.toggleMode
                                                ? root.tokens.accentText
                                                : root.tokens.textSecondary
                                            font.family: root.tokens.fontFamily
                                            font.pixelSize: root.tokens.fontSizeTiny
                                            font.weight: Font.Normal
                                        }
                                    }

                                    CompactButton {
                                        objectName: "voiceKeyTsfSwitchButton"
                                        tokens: root.tokens
                                        opacity: keyCard.shortcutManaged ? 0 : 1
                                        implicitWidth: 32
                                        Layout.preferredWidth: 32
                                        compactMinimumWidth: 32
                                        leftPadding: 4
                                        rightPadding: 4
                                        flat: !keyCard.tsfSwitch
                                        highlighted: keyCard.tsfSwitch
                                        enabled: !keyCard.shortcutManaged
                                            && !root.configurationWriteBusy
                                            && !root.voiceHotkeyBusy
                                        Accessible.name: qsTr("TSF 切换")
                                        onClicked: {
                                            root.voiceTsfSlot = keyCard.slot
                                            tsfInputMethodDialog.selectedProfile =
                                                String(keyCard.modelData.tsfProfile || "")
                                            tsfInputMethodDialog.open()
                                        }

                                        contentItem: Label {
                                            text: qsTr("TSF\n切换")
                                            textFormat: Text.PlainText
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                            color: keyCard.tsfSwitch
                                                ? root.tokens.accentText
                                                : root.tokens.textSecondary
                                            font.family: root.tokens.fontFamily
                                            font.pixelSize: root.tokens.fontSizeTiny
                                            font.weight: Font.Normal
                                        }
                                    }

                                    // 拖曳排序手柄：按住上下拖，放開按落點重排。
                                    Item {
                                        objectName: "voiceKeyDragHandle"
                                        implicitWidth: 24
                                        implicitHeight: 24
                                        Layout.alignment: Qt.AlignVCenter
                                        enabled: !root.configurationWriteBusy
                                        opacity: enabled ? 1 : 0.4
                                        Accessible.name: qsTr("拖动排序")

                                        // 懸停就變手型，按住拖曳時握拳。
                                        HoverHandler {
                                            id: keyDragHandleHover
                                            enabled: parent.enabled
                                            cursorShape: keyDragHandler.active
                                                ? Qt.ClosedHandCursor
                                                : Qt.OpenHandCursor
                                        }

                                        // 懸停時給一塊底色，讓手柄的熱區可見。
                                        Rectangle {
                                            anchors.fill: parent
                                            radius: root.tokens.cornerRadiusControl
                                            color: keyDragHandleHover.hovered
                                                ? root.tokens.buttonHover : "transparent"
                                        }

                                        SvgIcon {
                                            anchors.centerIn: parent
                                            name: "dragHandle"
                                            size: 16
                                            strokeWidth: 2
                                            color: keyCard.dragging
                                                || keyDragHandleHover.hovered
                                                ? root.tokens.textPrimary
                                                : root.tokens.textSecondary
                                        }

                                        DragHandler {
                                            id: keyDragHandler
                                            target: null
                                            xAxis.enabled: false
                                            cursorShape: Qt.OpenHandCursor
                                            onActiveChanged: {
                                                if (active) {
                                                    root.dragVoiceFromIndex =
                                                        root.voiceKeyConfigIndex(keyCard.slot)
                                                    root.dragVoiceRowHeight = keyCard.height
                                                    root.dragVoiceSlot = keyCard.slot
                                                    root.dragVoiceTargetIndex =
                                                        root.dragVoiceFromIndex
                                                    keyCard.dragOffset = 0
                                                    return
                                                }
                                                const target = root.dragVoiceTargetIndex
                                                keyCard.dragOffset = 0
                                                root.dragVoiceSlot = -1
                                                root.dragVoiceFromIndex = -1
                                                root.dragVoiceTargetIndex = -1
                                                if (target >= 0)
                                                    SettingsController.moveVoiceKeyConfigTo(
                                                        keyCard.slot, target)
                                            }
                                            onTranslationChanged: {
                                                if (!active)
                                                    return
                                                keyCard.dragOffset = translation.y
                                                // 落點取中心點最近的兄弟行。
                                                const center = keyCard.y
                                                    + keyCard.height / 2 + translation.y
                                                let best = -1
                                                let bestDistance = Infinity
                                                for (let i = 0; i < voiceSlotRepeater.count; ++i) {
                                                    const item = voiceSlotRepeater.itemAt(i)
                                                    if (!item)
                                                        continue
                                                    const distance = Math.abs(
                                                        center - (item.y + item.height / 2))
                                                    if (distance < bestDistance) {
                                                        bestDistance = distance
                                                        best = i
                                                    }
                                                }
                                                if (best >= 0)
                                                    root.dragVoiceTargetIndex = best
                                            }
                                        }
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    visible: keyCard.localSource
                                    spacing: root.tokens.spacingSmall

                                    UiLabel {
                                        tokens: root.tokens
                                        kind: noteKind
                                        text: qsTr("录音设备")
                                    }

                                    SelectionComboBox {
                                        objectName: "voiceKeyDeviceCombo"
                                        tokens: root.tokens
                                        Layout.fillWidth: true
                                        Layout.minimumWidth: 0
                                        visible: SettingsController.localMicrophoneOptions.length > 0
                                        model: SettingsController.localMicrophoneOptions
                                        currentIndex: Number(keyCard.modelData.deviceIndex)
                                        onActivated: SettingsController.setVoiceKeyConfigDeviceIndex(
                                            keyCard.slot, index)
                                        enabled: !root.configurationWriteBusy
                                            && !root.voiceHotkeyBusy
                                        Accessible.name: qsTr("录音设备")
                                    }

                                    UiLabel {
                                        tokens: root.tokens
                                        kind: noteKind
                                        Layout.fillWidth: true
                                        Layout.minimumWidth: 0
                                        visible: SettingsController.localMicrophoneOptions.length === 0
                                        color: root.tokens.errorColor
                                        text: qsTr("未找到录音设备，插好后点“刷新”")
                                    }

                                    CompactButton {
                                        objectName: "refreshVoiceKeyDevicesButton"
                                        tokens: root.tokens
                                        flat: true
                                        text: qsTr("刷新")
                                        enabled: !root.configurationWriteBusy
                                        onClicked: SettingsController.refreshLocalMicrophones()
                                    }
                                }
                            }

                            SettingsRowDivider {
                                tokens: root.tokens
                            }

                            // 抬起時描一圈深色邊框。單獨一層蓋在最上面，
                            // 否則底邊會被卡片裡的分割線壓住。
                            Rectangle {
                                anchors.fill: parent
                                visible: keyCard.dragging
                                radius: keyCard.radius
                                color: "transparent"
                                border.width: 1
                                border.color: root.tokens.textPrimary
                                z: 100
                            }
                        }
                    }
                    }

                    // 拖曳落點的佔位符：其它行讓開的位置畫一塊淺色空位，
                    // 放開就落在這一格，拖曳過程中能馬上看到結果。
                    Rectangle {
                        objectName: "voiceKeyDropPlaceholder"
                        visible: root.dragVoiceSlot >= 0
                        readonly property var fromRow: voiceSlotRepeater.itemAt(
                            Math.max(0, root.dragVoiceFromIndex))
                        readonly property var toRow: voiceSlotRepeater.itemAt(
                            Math.max(0, root.dragVoiceTargetIndex))
                        z: -1
                        x: 0
                        width: parent ? parent.width : 0
                        height: fromRow ? fromRow.height : 0
                        radius: root.tokens.cornerRadiusControl
                        color: root.tokens.surfaceMuted
                        border.width: 1
                        border.color: root.tokens.borderStrong
                        opacity: 0.6
                        // 往下拖時落點在目標行的下方，往上拖時在目標行的上方。
                        y: {
                            if (!toRow)
                                return 0
                            if (root.dragVoiceFromIndex < root.dragVoiceTargetIndex)
                                return toRow.y + toRow.height - height
                            return toRow.y
                        }
                        Behavior on y {
                            NumberAnimation { duration: 140; easing.type: Easing.OutCubic }
                        }
                    }
                }
            }

            UiLabel {
                objectName: "voiceKeyHotkeyUniqueNote"
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("同时使用多个输入法时，快捷键不要有任何重复。")
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                CompactButton {
                    objectName: "addVoiceKeyConfigButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("添加语音键")
                    enabled: SettingsController.canAddVoiceKeyConfig()
                        && !root.configurationWriteBusy
                    onClicked: SettingsController.addVoiceKeyConfig()
                }

                UiLabel {
                    objectName: "voiceKeyDialogMessage"
                    tokens: root.tokens
                    kind: noteKind
                    Layout.fillWidth: true
                    Layout.minimumWidth: 0
                    visible: text.length > 0
                    color: root.tokens.errorColor
                    text: ""
                    elide: Text.ElideRight
                }

                Item { Layout.fillWidth: true }

                CompactButton {
                    objectName: "openSpeechRecognitionButton"
                    tokens: root.tokens
                    flat: true
                    radiusless: true
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("语音识别…")
                    onClicked: asrSettingsDialog.open()
                }

                CompactButton {
                    objectName: "closeVoiceKeyManagerButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("关闭")
                    onClicked: voiceKeyManagerDialog.reject()
                }
            }
        }
    }

    // 每條語音鍵單獨調錄音增益：-3 ~ +3 共 7 檔，放開自動儲存。
    SettingsDialog {
        id: voiceGainDialog
        objectName: "voiceGainDialog"
        tokens: root.tokens
        preferredWidth: 460
        title: qsTr("录音增益")
        titleNote: root.voiceGainKeyName
        closeButtonObjectName: "closeVoiceGainButton"

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingMedium

            UiLabel {
                objectName: "voiceGainNote"
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("只调整这条语音键的录音音量：−3 ~ +3 共七档，0 为不调整；勾选「自动」后按峰值自动拉齐，滑块不再生效。拖动后自动保存。")
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    text: qsTr("−3")
                }

                Slider {
                    id: voiceGainSlider
                    objectName: "voiceGainSlider"
                    Layout.fillWidth: true
                    from: -3
                    to: 3
                    stepSize: 1
                    snapMode: Slider.SnapAlways
                    enabled: !root.voiceGainAuto
                    Accessible.name: qsTr("录音增益")
                    onMoved: SettingsController.setVoiceKeyConfigGain(
                        root.voiceGainSlot, Math.round(value), false)

                    background: Rectangle {
                        x: voiceGainSlider.leftPadding
                        y: voiceGainSlider.topPadding
                            + voiceGainSlider.availableHeight / 2 - height / 2
                        width: voiceGainSlider.availableWidth
                        height: 4
                        radius: 2
                        color: root.tokens.line

                        Rectangle {
                            width: voiceGainSlider.visualPosition * parent.width
                            height: parent.height
                            radius: 2
                            color: root.tokens.accent
                        }
                    }

                    handle: Rectangle {
                        x: voiceGainSlider.leftPadding
                            + voiceGainSlider.visualPosition
                                * (voiceGainSlider.availableWidth - width)
                        y: voiceGainSlider.topPadding
                            + voiceGainSlider.availableHeight / 2 - height / 2
                        width: 16
                        height: 16
                        radius: 8
                        color: root.tokens.accent
                        border.color: root.tokens.borderStrong
                    }
                }

                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    text: qsTr("+3")
                }

                UiLabel {
                    objectName: "voiceGainValue"
                    tokens: root.tokens
                    Layout.preferredWidth: 32
                    horizontalAlignment: Text.AlignHCenter
                    text: {
                        const value = Math.round(voiceGainSlider.value)
                        if (value === 0)
                            return "0"
                        return (value > 0 ? "+" : "−") + Math.abs(value)
                    }
                }

                CompactSwitch {
                    id: voiceGainAutoSwitch
                    objectName: "voiceGainAutoSwitch"
                    tokens: root.tokens
                    // 用 Binding 保持同步：點擊後開關自己也會改 checked，
                    // 直接寫 checked 綁定會被點擊打斷，進度就停在上一條語音鍵上。
                    Binding {
                        target: voiceGainAutoSwitch
                        property: "checked"
                        value: root.voiceGainAuto
                        restoreMode: Binding.RestoreNone
                    }
                    enabled: !root.configurationWriteBusy
                    Accessible.name: qsTr("自动增益")
                    onToggled: {
                        root.voiceGainAuto = checked
                        SettingsController.setVoiceKeyConfigGain(
                            root.voiceGainSlot,
                            Math.round(voiceGainSlider.value),
                            checked)
                    }
                }

                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    text: qsTr("自动")
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                CompactButton {
                    objectName: "resetVoiceGainButton"
                    tokens: root.tokens
                    flat: true
                    radiusless: true
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("还原")
                    enabled: root.voiceGainSlot > 0
                        && (root.voiceGainAuto
                            || Math.round(voiceGainSlider.value) !== 0)
                    onClicked: {
                        root.voiceGainAuto = false
                        voiceGainSlider.value = 0
                        SettingsController.setVoiceKeyConfigGain(
                            root.voiceGainSlot, 0, false)
                    }
                }

                Item { Layout.fillWidth: true }

                CompactButton {
                    objectName: "closeVoiceGainButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("关闭")
                    onClicked: voiceGainDialog.reject()
                }
            }
        }
    }

    // 電視風格語音字幕設定彈窗：支援位置、大小、字型、黑框、陰影、邊線、文字與邊線顏色，以及即時預覽。
    SettingsDialog {
        id: subtitleSettingsDialog
        objectName: "subtitleSettingsDialog"
        tokens: root.tokens
        preferredWidth: 560
        title: qsTr("字幕设置")
        titleNote: qsTr("自定义电视风格大字字幕的位置、字型、颜色、黑框、阴影与边线")
        closeButtonObjectName: "closeSubtitleSettingsButton"

        onClosed: SettingsController.hideSubtitlePreview()

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingMedium

            // ── 即時模擬預覽畫布 ──
            Rectangle {
                objectName: "subtitleLivePreviewCanvas"
                Layout.fillWidth: true
                implicitHeight: SettingsController.subtitleShowComparison ? 116 : 92
                radius: root.tokens.cornerRadiusControl
                gradient: Gradient {
                    GradientStop { position: 0.0; color: "#141024" }
                    GradientStop { position: 1.0; color: "#271B4A" }
                }
                border.width: 1
                border.color: root.tokens.borderStrong
                clip: true

                Rectangle {
                    anchors.centerIn: parent
                    width: Math.min(parent.width - 24, previewCol.implicitWidth + 28)
                    height: Math.min(parent.height - 14, previewCol.implicitHeight + 16)
                    radius: 10
                    color: SettingsController.subtitleBoxEnabled
                        ? Qt.rgba(0, 0, 0, SettingsController.subtitleBoxOpacity / 100.0)
                        : "transparent"

                    Column {
                        id: previewCol
                        anchors.centerIn: parent
                        spacing: 4

                        Item {
                            visible: SettingsController.subtitleShowComparison
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: previewOrigText.implicitWidth
                            height: previewOrigText.implicitHeight

                            Text {
                                visible: SettingsController.subtitleShadowEnabled
                                x: 1
                                y: 2
                                text: previewOrigText.text
                                font.family: previewOrigText.font.family
                                font.pixelSize: previewOrigText.font.pixelSize
                                font.weight: Font.Normal
                                color: "#AA000000"
                            }
                            Text {
                                id: previewOrigText
                                objectName: "subtitlePreviewOrigText"
                                text: qsTr("原文示例：今天天气真好")
                                font.family: SettingsController.subtitleFontFamily
                                font.pixelSize: Math.max(12, Math.min(20, Math.round(previewText.font.pixelSize * 0.62)))
                                font.weight: Font.Normal
                                color: "#D6E4FF"
                                style: SettingsController.subtitleOutlineEnabled ? Text.Outline : Text.Normal
                                styleColor: SettingsController.subtitleOutlineColor
                            }
                        }

                        Rectangle {
                            visible: SettingsController.subtitleShowComparison
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: Math.max(previewText.implicitWidth, previewOrigText.implicitWidth)
                            height: 1
                            color: "#44E2E8F0"
                        }

                        Item {
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: previewText.implicitWidth
                            height: previewText.implicitHeight

                            Text {
                                visible: SettingsController.subtitleShadowEnabled
                                x: 2
                                y: 3
                                text: previewText.text
                                font.family: previewText.font.family
                                font.pixelSize: previewText.font.pixelSize
                                font.weight: Font.Normal
                                color: "#AA000000"
                            }

                            Text {
                                id: previewText
                                objectName: "subtitlePreviewSampleText"
                                text: qsTr("HiBiKi AI 电视字幕样式预览")
                                font.family: SettingsController.subtitleFontFamily
                                font.pixelSize: Math.max(16, Math.min(36, Math.round(SettingsController.subtitleFontSize * 0.36)))
                                font.weight: Font.Normal
                                color: SettingsController.subtitleTextColor
                                style: SettingsController.subtitleOutlineEnabled ? Text.Outline : Text.Normal
                                styleColor: SettingsController.subtitleOutlineColor
                            }
                        }
                    }
                }
            }

            // ── 可捲動偏好設定列表 ──
            ScrollView {
                Layout.fillWidth: true
                Layout.preferredHeight: 300
                clip: true
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

                ColumnLayout {
                    id: subtitlePrefsCol
                    width: parent.width - 8
                    spacing: 8

                    InlineSettingsRow {
                        tokens: root.tokens
                        Layout.fillWidth: true
                        titleText: qsTr("触发时机")
                        descriptionText: qsTr("无游标时自动转为屏幕字幕，或任何时候都同步显示字幕")
                        showDivider: true

                        ChipGroup {
                            objectName: "subtitleTriggerModeChips"
                            tokens: root.tokens
                            model: [qsTr("无游标时显示"), qsTr("总是显示")]
                            currentIndex: SettingsController.subtitleTriggerModeIndex
                            onActivated: function(index) {
                                SettingsController.setSubtitleTriggerModeIndex(index)
                            }
                        }
                    }

                    InlineSettingsRow {
                        tokens: root.tokens
                        Layout.fillWidth: true
                        titleText: qsTr("原文与输出对照")
                        descriptionText: qsTr("在电视字幕上方同步显示说话原文，下方显示翻译或最终输出结果")
                        showDivider: true

                        CompactSwitch {
                            id: subtitleShowComparisonSwitch
                            objectName: "subtitleShowComparisonSwitch"
                            tokens: root.tokens
                            Binding {
                                target: subtitleShowComparisonSwitch
                                property: "checked"
                                value: SettingsController.subtitleShowComparison
                                restoreMode: Binding.RestoreNone
                            }
                            onToggled: SettingsController.setSubtitleShowComparison(checked)
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 4

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 10
                            UiLabel {
                                tokens: root.tokens
                                kind: bodyKind
                                text: qsTr("字幕高度（屏幕比例）")
                            }
                            Slider {
                                objectName: "subtitleHeightPercentSlider"
                                Layout.fillWidth: true
                                from: 0
                                to: 100
                                stepSize: 5
                                snapMode: Slider.SnapAlways
                                value: SettingsController.subtitleHeightPercent
                                onMoved: SettingsController.setSubtitleHeightPercent(Math.round(value))
                            }
                            UiLabel {
                                objectName: "subtitleHeightPercentValue"
                                tokens: root.tokens
                                kind: noteKind
                                Layout.minimumWidth: 42
                                horizontalAlignment: Text.AlignRight
                                text: SettingsController.subtitleHeightPercent + "%"
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                text: qsTr("0%（底部）")
                            }
                            Item { Layout.fillWidth: true }
                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                text: qsTr("50%（中央）")
                            }
                            Item { Layout.fillWidth: true }
                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                text: qsTr("100%（顶部）")
                            }
                        }
                    }

                    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: root.tokens.border }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        UiLabel {
                            tokens: root.tokens
                            kind: bodyKind
                            text: qsTr("字体大小")
                        }
                        Slider {
                            objectName: "subtitleFontSizeSlider"
                            Layout.fillWidth: true
                            from: 20
                            to: 144
                            stepSize: 2
                            snapMode: Slider.SnapAlways
                            value: SettingsController.subtitleFontSize
                            onMoved: SettingsController.setSubtitleFontSize(Math.round(value))
                        }
                        UiLabel {
                            objectName: "subtitleFontSizeValue"
                            tokens: root.tokens
                            kind: noteKind
                            Layout.minimumWidth: 52
                            horizontalAlignment: Text.AlignRight
                            text: SettingsController.subtitleFontSize + " px"
                        }
                    }

                    InlineSettingsRow {
                        tokens: root.tokens
                        Layout.fillWidth: true
                        titleText: qsTr("字幕字型")
                        descriptionText: SettingsController.subtitleFontFamily
                        showDivider: true

                        SelectionComboBox {
                            objectName: "subtitleFontCombo"
                            tokens: root.tokens
                            Layout.preferredWidth: 210
                            model: SettingsController.subtitleFontOptions
                            currentIndex: SettingsController.subtitleFontIndex
                            onActivated: function(index) {
                                SettingsController.setSubtitleFontIndex(index)
                            }
                        }
                    }

                    InlineSettingsRow {
                        tokens: root.tokens
                        Layout.fillWidth: true
                        titleText: qsTr("黑框背景")
                        descriptionText: qsTr("透明度：%1%").arg(SettingsController.subtitleBoxOpacity)
                        showDivider: false

                        CompactSwitch {
                            id: subtitleBoxSwitch
                            objectName: "subtitleBoxSwitch"
                            tokens: root.tokens
                            Binding {
                                target: subtitleBoxSwitch
                                property: "checked"
                                value: SettingsController.subtitleBoxEnabled
                                restoreMode: Binding.RestoreNone
                            }
                            onToggled: SettingsController.setSubtitleBoxEnabled(checked)
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        visible: SettingsController.subtitleBoxEnabled
                        spacing: 10
                        UiLabel {
                            tokens: root.tokens
                            kind: noteKind
                            text: qsTr("黑框不透明度")
                        }
                        Slider {
                            objectName: "subtitleBoxOpacitySlider"
                            Layout.fillWidth: true
                            from: 10
                            to: 95
                            stepSize: 5
                            value: SettingsController.subtitleBoxOpacity
                            onMoved: SettingsController.setSubtitleBoxOpacity(Math.round(value))
                        }
                        UiLabel {
                            tokens: root.tokens
                            kind: noteKind
                            text: SettingsController.subtitleBoxOpacity + "%"
                        }
                    }

                    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: root.tokens.border }

                    InlineSettingsRow {
                        tokens: root.tokens
                        Layout.fillWidth: true
                        titleText: qsTr("文字阴影")
                        descriptionText: qsTr("在字幕下方加入柔和立体阴影")
                        showDivider: true

                        CompactSwitch {
                            id: subtitleShadowSwitch
                            objectName: "subtitleShadowSwitch"
                            tokens: root.tokens
                            Binding {
                                target: subtitleShadowSwitch
                                property: "checked"
                                value: SettingsController.subtitleShadowEnabled
                                restoreMode: Binding.RestoreNone
                            }
                            onToggled: SettingsController.setSubtitleShadowEnabled(checked)
                        }
                    }

                    InlineSettingsRow {
                        tokens: root.tokens
                        Layout.fillWidth: true
                        titleText: qsTr("文字边线（描边）")
                        descriptionText: qsTr("粗细：%1 px").arg(SettingsController.subtitleOutlineWidth)
                        showDivider: false

                        CompactSwitch {
                            id: subtitleOutlineSwitch
                            objectName: "subtitleOutlineSwitch"
                            tokens: root.tokens
                            Binding {
                                target: subtitleOutlineSwitch
                                property: "checked"
                                value: SettingsController.subtitleOutlineEnabled
                                restoreMode: Binding.RestoreNone
                            }
                            onToggled: SettingsController.setSubtitleOutlineEnabled(checked)
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        visible: SettingsController.subtitleOutlineEnabled
                        spacing: 10
                        UiLabel {
                            tokens: root.tokens
                            kind: noteKind
                            text: qsTr("边线粗细")
                        }
                        Slider {
                            objectName: "subtitleOutlineWidthSlider"
                            Layout.fillWidth: true
                            from: 1
                            to: 8
                            stepSize: 1
                            value: SettingsController.subtitleOutlineWidth
                            onMoved: SettingsController.setSubtitleOutlineWidth(Math.round(value))
                        }
                        UiLabel {
                            tokens: root.tokens
                            kind: noteKind
                            text: SettingsController.subtitleOutlineWidth + " px"
                        }
                    }

                    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: root.tokens.border }

                    // 字幕文字顏色色票
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        UiLabel {
                            tokens: root.tokens
                            kind: bodyKind
                            text: qsTr("字幕颜色")
                        }
                        Item { Layout.fillWidth: true }
                        Repeater {
                            model: ["#FFFFFF", "#FDE047", "#38BDF8", "#4ADE80", "#F472B6", "#E9D5FF"]
                            delegate: Rectangle {
                                required property string modelData
                                width: 24
                                height: 24
                                radius: 12
                                color: modelData
                                border.width: SettingsController.subtitleTextColor.toUpperCase() === modelData ? 3 : 1
                                border.color: SettingsController.subtitleTextColor.toUpperCase() === modelData
                                    ? root.tokens.accent : root.tokens.borderStrong
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: SettingsController.setSubtitleTextColor(modelData)
                                }
                            }
                        }
                    }

                    // 邊線顏色色票
                    RowLayout {
                        Layout.fillWidth: true
                        visible: SettingsController.subtitleOutlineEnabled
                        spacing: 8
                        UiLabel {
                            tokens: root.tokens
                            kind: bodyKind
                            text: qsTr("边线颜色")
                        }
                        Item { Layout.fillWidth: true }
                        Repeater {
                            model: ["#000000", "#1E1B4B", "#581C87", "#7F1D1D", "#0F172A", "#FFFFFF"]
                            delegate: Rectangle {
                                required property string modelData
                                width: 24
                                height: 24
                                radius: 12
                                color: modelData
                                border.width: SettingsController.subtitleOutlineColor.toUpperCase() === modelData ? 3 : 1
                                border.color: SettingsController.subtitleOutlineColor.toUpperCase() === modelData
                                    ? root.tokens.accent : root.tokens.borderStrong
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: SettingsController.setSubtitleOutlineColor(modelData)
                                }
                            }
                        }
                    }

                    Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: root.tokens.border }

                    InlineSettingsRow {
                        tokens: root.tokens
                        Layout.fillWidth: true
                        titleText: qsTr("显示时长")
                        descriptionText: qsTr("字幕在屏幕上保留的时间")
                        showDivider: false

                        ChipGroup {
                            objectName: "subtitleDurationChips"
                            tokens: root.tokens
                            readonly property var values: [4000, 6000, 10000, 0]
                            model: ["4s", "6s", "10s", qsTr("常驻")]
                            currentIndex: {
                                const idx = values.indexOf(SettingsController.subtitleDurationMs)
                                return idx >= 0 ? idx : 1
                            }
                            onActivated: function(index) {
                                if (index >= 0 && index < values.length)
                                    SettingsController.setSubtitleDurationMs(values[index])
                            }
                        }
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                CompactButton {
                    objectName: "previewSubtitleScreenButton"
                    tokens: root.tokens
                    text: qsTr("屏幕实景预览")
                    onClicked: SettingsController.previewSubtitleOnScreen()
                }

                CompactButton {
                    objectName: "resetSubtitleSettingsButton"
                    tokens: root.tokens
                    flat: true
                    text: qsTr("恢复默认")
                    onClicked: SettingsController.resetSubtitleSettings()
                }

                Item { Layout.fillWidth: true }

                CompactButton {
                    objectName: "doneSubtitleSettingsButton"
                    tokens: root.tokens
                    text: qsTr("完成")
                    onClicked: subtitleSettingsDialog.close()
                }
            }
        }
    }

    // 語種輸出切換順序與啟用清單設定彈窗
    SettingsDialog {
        id: asrOutputCycleDialog
        objectName: "asrOutputCycleDialog"
        tokens: root.tokens
        preferredWidth: 500
        title: qsTr("语种输出切换")
        titleNote: qsTr("勾选要参与切换的语种，并用上下按钮调整轮流切换顺序")
        closeButtonObjectName: "closeAsrOutputCycleButton"

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingMedium

            Rectangle {
                Layout.fillWidth: true
                radius: root.tokens.cornerRadiusControl
                color: root.tokens.accentSoft
                border.width: 1
                border.color: root.tokens.accentLine
                implicitHeight: cyclePreviewLabel.implicitHeight + 16

                UiLabel {
                    id: cyclePreviewLabel
                    objectName: "asrOutputCyclePreviewLabel"
                    anchors.fill: parent
                    anchors.margins: 8
                    anchors.leftMargin: 12
                    anchors.rightMargin: 12
                    tokens: root.tokens
                    kind: bodyKind
                    font.weight: Font.Normal
                    color: root.tokens.textPrimary
                    wrapMode: Text.WordWrap
                    text: qsTr("轮换顺序：%1").arg(SettingsController.asrOutputCycleSummary)
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6

                Repeater {
                    id: asrOutputCycleRepeater
                    objectName: "asrOutputCycleRepeater"
                    model: SettingsController.asrOutputCycle

                    delegate: Rectangle {
                        required property int index
                        required property var modelData
                        readonly property bool itemEnabled: Boolean(modelData.enabled)
                        readonly property bool isLastEnabled: itemEnabled
                            && SettingsController.asrOutputCycleEnabledCount <= 1

                        Layout.fillWidth: true
                        implicitHeight: 46
                        radius: root.tokens.cornerRadiusControl
                        color: itemEnabled ? root.tokens.surface : root.tokens.surfaceMuted
                        border.width: 1
                        border.color: itemEnabled ? root.tokens.borderStrong : root.tokens.border

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 12
                            anchors.rightMargin: 10
                            spacing: 10

                            Rectangle {
                                width: 22
                                height: 22
                                radius: 11
                                color: itemEnabled ? root.tokens.accent : root.tokens.line

                                Text {
                                    anchors.centerIn: parent
                                    text: String(index + 1)
                                    font.family: root.tokens.fontFamily
                                    font.pixelSize: 12
                                    font.weight: Font.Normal
                                    color: itemEnabled ? root.tokens.accentText : root.tokens.textTertiary
                                }
                            }

                            CompactSwitch {
                                objectName: "asrCycleToggle_" + String(modelData.code)
                                tokens: root.tokens
                                checked: itemEnabled
                                enabled: !root.configurationWriteBusy && !isLastEnabled
                                Accessible.name: String(modelData.label)
                                onToggled: SettingsController.setAsrOutputCycleEnabled(
                                    String(modelData.code), checked
                                )
                            }

                            UiLabel {
                                tokens: root.tokens
                                kind: bodyKind
                                font.weight: Font.Normal
                                color: itemEnabled ? root.tokens.textPrimary : root.tokens.textTertiary
                                text: String(modelData.label)
                            }

                            Rectangle {
                                radius: 6
                                color: itemEnabled ? root.tokens.accentSoft : root.tokens.background
                                border.width: 1
                                border.color: itemEnabled ? root.tokens.accentLine : root.tokens.border
                                implicitWidth: badgeChipText.implicitWidth + 12
                                implicitHeight: 22

                                Text {
                                    id: badgeChipText
                                    anchors.centerIn: parent
                                    text: String(modelData.badge)
                                    font.family: root.tokens.fontFamily
                                    font.pixelSize: 11
                                    color: itemEnabled ? root.tokens.accent : root.tokens.textTertiary
                                }
                            }

                            Item { Layout.fillWidth: true }

                            CompactButton {
                                objectName: "asrCycleMoveUp_" + String(modelData.code)
                                tokens: root.tokens
                                flat: true
                                text: "↑"
                                compactMinimumWidth: 32
                                enabled: !root.configurationWriteBusy && index > 0
                                Accessible.name: qsTr("上移")
                                onClicked: SettingsController.moveAsrOutputCycleItem(
                                    String(modelData.code), -1
                                )
                            }

                            CompactButton {
                                objectName: "asrCycleMoveDown_" + String(modelData.code)
                                tokens: root.tokens
                                flat: true
                                text: "↓"
                                compactMinimumWidth: 32
                                enabled: !root.configurationWriteBusy
                                    && index < (asrOutputCycleRepeater.count - 1)
                                Accessible.name: qsTr("下移")
                                onClicked: SettingsController.moveAsrOutputCycleItem(
                                    String(modelData.code), 1
                                )
                            }
                        }
                    }
                }
            }

            UiLabel {
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("可在「按键」页将任意遥控器按键设为「语种输出切换」，每按一次即按此顺序切换。")
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                CompactButton {
                    objectName: "resetAsrOutputCycleButton"
                    tokens: root.tokens
                    flat: true
                    text: qsTr("恢复默认")
                    enabled: !root.configurationWriteBusy
                    onClicked: SettingsController.resetAsrOutputCycle()
                }

                Item { Layout.fillWidth: true }

                CompactButton {
                    objectName: "doneAsrOutputCycleButton"
                    tokens: root.tokens
                    text: qsTr("完成")
                    onClicked: asrOutputCycleDialog.close()
                }
            }
        }
    }

    // 語音辨識：免虛擬音效卡直出繁體語音打字（本機 SenseVoice 離線模型 + 雲端 AI API）。
    SettingsDialog {
        id: asrSettingsDialog
        objectName: "asrSettingsDialog"
        tokens: root.tokens
        preferredWidth: 660
        title: qsTr("语音识别")
        titleNote: qsTr("免虚拟声卡直出语音打字（离线繁体／云端 AI）与 OpenMexia 语音识别")
        closeButtonObjectName: "closeAsrSettingsButton"

        onAboutToShow: {
            asrCloudApiKeyField.text = ""
            asrCloudModelField.text = SettingsController.cloudAsrModel
            asrCloudEndpointField.text = SettingsController.cloudAsrEndpoint
            asrLiveLanguageField.text = SettingsController.cloudAsrLiveLanguageCodes
        }

        onAboutToHide: {
            if (asrCloudModelField.text.trim() !== SettingsController.cloudAsrModel)
                SettingsController.setCloudAsrModel(asrCloudModelField.text)
            if (asrCloudEndpointField.text.trim() !== SettingsController.cloudAsrEndpoint)
                SettingsController.setCloudAsrEndpoint(asrCloudEndpointField.text)
            if (asrLiveLanguageField.text.trim() !== SettingsController.cloudAsrLiveLanguageCodes)
                SettingsController.setCloudAsrLiveLanguageCodes(asrLiveLanguageField.text)
        }

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingMedium

            Connections {
                target: SettingsController
                function onDirectAsrSettingsChanged() {
                    if (!asrCloudModelField.activeFocus)
                        asrCloudModelField.text = SettingsController.cloudAsrModel
                    if (!asrCloudEndpointField.activeFocus)
                        asrCloudEndpointField.text = SettingsController.cloudAsrEndpoint
                    if (!asrLiveLanguageField.activeFocus)
                        asrLiveLanguageField.text = SettingsController.cloudAsrLiveLanguageCodes
                }
            }

            ScrollView {
                id: asrSettingsScrollView
                objectName: "asrSettingsScrollView"
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(
                    asrSettingsScrollContent.implicitHeight,
                    Math.max(240, (asrSettingsDialog.parent ? asrSettingsDialog.parent.height : 640) - 180)
                )
                clip: true
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ScrollBar.vertical.policy: ScrollBar.AsNeeded
                contentWidth: availableWidth

                ColumnLayout {
                    id: asrSettingsScrollContent
                    width: asrSettingsScrollView.availableWidth - 8
                    spacing: root.tokens.spacingMedium

            InlineSettingsRow {
                objectName: "asrOutputScriptRow"
                tokens: root.tokens
                Layout.fillWidth: true
                titleText: qsTr("输出语言")
                descriptionText: qsTr("支持跨语言翻译：说中文可输出英文/日文，说日文可输出中文/英文")
                showDivider: true

                ChipGroup {
                    objectName: "asrOutputScriptChips"
                    tokens: root.tokens
                    model: ["繁體中文", "简体中文", "English", "日本語", qsTr("原文")]
                    currentIndex: SettingsController.asrOutputScriptIndex
                    onActivated: function(index) {
                        SettingsController.setAsrOutputScriptIndex(index)
                    }
                }
            }

            InlineSettingsRow {
                objectName: "asrOutputCycleDialogRow"
                tokens: root.tokens
                Layout.fillWidth: true
                titleText: qsTr("语种输出切换")
                descriptionText: qsTr("当前轮换顺序：%1").arg(SettingsController.asrOutputCycleSummary)
                alwaysShowDescription: true
                showDivider: true

                CompactButton {
                    objectName: "openAsrOutputCycleFromAsrDialogButton"
                    tokens: root.tokens
                    text: qsTr("设置切换顺序…")
                    enabled: !root.configurationWriteBusy
                    onClicked: asrOutputCycleDialog.open()
                }
            }

            InlineSettingsRow {
                objectName: "directTextInputModeRow"
                tokens: root.tokens
                Layout.fillWidth: true
                titleText: qsTr("文字输入方式")
                descriptionText: qsTr("Unicode 不碰剪贴板；剪贴板粘贴适合长句或部分网页应用")
                showDivider: true

                ChipGroup {
                    objectName: "directTextInputModeChips"
                    tokens: root.tokens
                    model: [qsTr("直接输入"), qsTr("剪贴板粘贴")]
                    currentIndex: SettingsController.directTextInputModeIndex
                    onActivated: function(index) {
                        SettingsController.setDirectTextInputModeIndex(index)
                    }
                }
            }

            InlineSettingsRow {
                objectName: "offlineAsrAddonRow"
                tokens: root.tokens
                Layout.fillWidth: true
                titleText: qsTr("离线语音引擎插件（升级为完整版）")
                descriptionText: qsTr("开启后将从 GitHub 自动下载离线语音引擎插件并启用本地模型（无需重新下载完整版）")
                stateText: SettingsController.offlineAsrAddonStatusText
                stateColor: SettingsController.offlineAsrEngineReady
                    ? tokens.successColor
                    : SettingsController.offlineAsrAddonBusy
                        ? tokens.voiceAccent : tokens.textSecondary
                showDivider: true

                RowLayout {
                    spacing: root.tokens.spacingSmall

                    CompactButton {
                        objectName: "offlineAsrAddonSecondaryButton"
                        tokens: root.tokens
                        flat: true
                        visible: SettingsController.offlineAsrAddonBusy
                            || (!SettingsController.offlineAsrEngineBundled
                                && SettingsController.offlineAsrAddonInstalled)
                        text: SettingsController.offlineAsrAddonBusy
                            ? qsTr("取消下载") : qsTr("卸载插件")
                        onClicked: SettingsController.offlineAsrAddonBusy
                            ? SettingsController.cancelOfflineAsrAddonDownload()
                            : SettingsController.uninstallOfflineAsrAddon()
                    }

                    CompactSwitch {
                        id: offlineAsrAddonSwitch
                        objectName: "offlineAsrAddonSwitch"
                        tokens: root.tokens
                        Binding {
                            target: offlineAsrAddonSwitch
                            property: "checked"
                            value: SettingsController.offlineAsrAddonEnabled
                            restoreMode: Binding.RestoreNone
                        }
                        enabled: !root.configurationWriteBusy
                            && !SettingsController.offlineAsrEngineBundled
                            && !SettingsController.offlineAsrAddonBusy
                        Accessible.name: qsTr("离线语音引擎插件（升级为完整版）")
                        onToggled: SettingsController.setOfflineAsrAddonEnabled(checked)
                    }
                }
            }

            InlineSettingsRow {
                objectName: "asrModelRow"
                tokens: root.tokens
                Layout.fillWidth: true
                actionColumnWidth: root.settingsActionColumnWidth
                titleText: qsTr("本地离线模型")
                descriptionText: qsTr("Breeze-ASR-26 离线识别（约 1.56GB，支持国语、台语与中英夹杂，不联网、不限次数）")
                stateText: SettingsController.asrModelStatusText
                stateColor: SettingsController.asrModelReady
                    ? tokens.successColor : tokens.textSecondary
                showDivider: true

                CompactButton {
                    objectName: "asrModelActionButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: SettingsController.asrModelReady
                        ? qsTr("卸载") : qsTr("安装")
                    enabled: !SettingsController.asrModelBusy
                        && (SettingsController.asrModelReady
                            || SettingsController.offlineAsrEngineReady)
                    onClicked: SettingsController.asrModelReady
                        ? SettingsController.uninstallAsrModel()
                        : SettingsController.installAsrModel()
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 8

                InlineSettingsRow {
                    objectName: "cloudAsrProviderRow"
                    tokens: root.tokens
                    Layout.fillWidth: true
                    titleText: qsTr("云端 AI 语音打字")
                    descriptionText: qsTr("对台湾口音与中英夹杂最精准，密钥仅加密保存于本机")
                    stateText: SettingsController.cloudAsrReady
                        ? qsTr("已就绪") : qsTr("未设置")
                    stateColor: SettingsController.cloudAsrReady
                        ? tokens.successColor : tokens.textSecondary
                    showDivider: false

                    ChipGroup {
                        objectName: "cloudAsrProviderChips"
                        tokens: root.tokens
                        model: ["Gemini", "Groq", "OpenAI", qsTr("自定义")]
                        currentIndex: SettingsController.cloudAsrProviderIndex
                        onActivated: function(index) {
                            SettingsController.setCloudAsrProviderIndex(index)
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: root.tokens.spacingSmall

                    CompactTextField {
                        id: asrCloudApiKeyField
                        objectName: "asrCloudApiKeyField"
                        tokens: root.tokens
                        Layout.fillWidth: true
                        echoMode: TextInput.Password
                        placeholderText: SettingsController.cloudAsrKeyConfigured
                            ? qsTr("已保存 API 密钥（输入新密钥可覆盖）")
                            : qsTr("输入 API 密钥")
                    }

                    CompactButton {
                        objectName: "saveCloudApiKeyButton"
                        tokens: root.tokens
                        compactMinimumWidth: tokens.buttonWidth4Chars
                        text: qsTr("保存")
                        enabled: asrCloudApiKeyField.text.trim().length > 0
                        onClicked: {
                            if (SettingsController.saveCloudAsrApiKey(asrCloudApiKeyField.text))
                                asrCloudApiKeyField.text = ""
                        }
                    }

                    CompactButton {
                        objectName: "clearCloudApiKeyButton"
                        tokens: root.tokens
                        flat: true
                        text: qsTr("清除")
                        visible: SettingsController.cloudAsrKeyConfigured
                        onClicked: SettingsController.clearCloudAsrApiKey()
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: root.tokens.spacingSmall

                    SelectionComboBox {
                        id: asrCloudModelPresetCombo
                        objectName: "asrCloudModelPresetCombo"
                        tokens: root.tokens
                        Layout.preferredWidth: 230
                        recommendedIndex: 0
                        model: SettingsController.cloudAsrModelPresets
                        currentIndex: SettingsController.cloudAsrModelPresetIndex
                        onActivated: function(index) {
                            if (index < SettingsController.cloudAsrModelPresets.length - 1) {
                                SettingsController.setCloudAsrModelPresetIndex(index)
                            } else {
                                asrCloudModelField.forceActiveFocus()
                                asrCloudModelField.selectAll()
                            }
                        }
                    }

                    CompactTextField {
                        id: asrCloudModelField
                        objectName: "asrCloudModelField"
                        tokens: root.tokens
                        Layout.fillWidth: true
                        placeholderText: qsTr("模型（留空使用默认：%1）").arg(SettingsController.cloudAsrDefaultModel)
                        onEditingFinished: SettingsController.setCloudAsrModel(text)
                    }
                }

                CompactTextField {
                    id: asrCloudEndpointField
                    objectName: "asrCloudEndpointField"
                    tokens: root.tokens
                    Layout.fillWidth: true
                    visible: SettingsController.cloudAsrProvider === "custom"
                    placeholderText: "https://example.com/v1/audio/transcriptions"
                    onEditingFinished: SettingsController.setCloudAsrEndpoint(text)
                }

                // Gemini Live WebSocket 串流專屬設定與雙軌備份引擎
                Rectangle {
                    id: geminiLiveSettingsCard
                    objectName: "geminiLiveSettingsCard"
                    visible: SettingsController.cloudAsrIsLiveModel
                    Layout.fillWidth: true
                    Layout.topMargin: 4
                    radius: root.tokens.cornerRadiusControl
                    color: root.tokens.surfaceMuted
                    border.width: 1
                    border.color: root.tokens.border
                    implicitHeight: geminiLiveSettingsCol.implicitHeight + 22

                    ColumnLayout {
                        id: geminiLiveSettingsCol
                        anchors.fill: parent
                        anchors.margins: 11
                        spacing: 10

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            UiLabel {
                                tokens: root.tokens
                                kind: bodyKind
                                text: qsTr("Gemini Live 串流设置与备份引擎")
                                Layout.fillWidth: true
                            }
                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                color: root.tokens.accent
                                text: qsTr("全程本地双轨录音保底")
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                text: qsTr("转录模式")
                                Layout.preferredWidth: 92
                            }
                            ChipGroup {
                                objectName: "asrLiveModeChips"
                                tokens: root.tokens
                                model: [qsTr("SMART 智慧润饰"), qsTr("VERBATIM 逐字原样")]
                                currentIndex: SettingsController.cloudAsrLiveModeIndex
                                onActivated: function(index) {
                                    SettingsController.setCloudAsrLiveModeIndex(index)
                                }
                            }
                            Item { Layout.fillWidth: true }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                text: qsTr("语言提示")
                                Layout.preferredWidth: 92
                            }
                            SelectionComboBox {
                                id: asrLiveLanguagePresetCombo
                                objectName: "asrLiveLanguagePresetCombo"
                                tokens: root.tokens
                                Layout.preferredWidth: 190
                                recommendedIndex: 0
                                model: SettingsController.cloudAsrLiveLanguagePresets
                                currentIndex: SettingsController.cloudAsrLiveLanguagePresetIndex
                                onActivated: function(index) {
                                    if (index < SettingsController.cloudAsrLiveLanguagePresets.length - 1) {
                                        SettingsController.setCloudAsrLiveLanguagePresetIndex(index)
                                    } else {
                                        asrLiveLanguageField.forceActiveFocus()
                                        asrLiveLanguageField.selectAll()
                                    }
                                }
                            }
                            CompactTextField {
                                id: asrLiveLanguageField
                                objectName: "asrLiveLanguageField"
                                tokens: root.tokens
                                Layout.fillWidth: true
                                placeholderText: qsTr("留空自动侦测，如 zh-TW,en-US")
                                onEditingFinished: SettingsController.setCloudAsrLiveLanguageCodes(text)
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                text: qsTr("Live 实时字幕预览")
                                Layout.preferredWidth: 120
                            }
                            CompactSwitch {
                                id: asrLiveInterimSubtitleSwitch
                                objectName: "asrLiveInterimSubtitleSwitch"
                                tokens: root.tokens
                                checked: SettingsController.cloudAsrLiveInterimSubtitle
                                onToggled: SettingsController.setCloudAsrLiveInterimSubtitle(checked)
                            }
                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                color: root.tokens.textSecondary
                                text: qsTr("录音中将暂定文字显示于字幕浮层，游标仅输入最终定稿")
                                wrapMode: Text.WordWrap
                                Layout.fillWidth: true
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                text: qsTr("备份引擎")
                                Layout.preferredWidth: 92
                            }
                            SelectionComboBox {
                                id: asrLiveFallbackCombo
                                objectName: "asrLiveFallbackCombo"
                                tokens: root.tokens
                                Layout.fillWidth: true
                                recommendedIndex: 0
                                model: SettingsController.cloudAsrLiveFallbackLabels
                                currentIndex: SettingsController.cloudAsrLiveFallbackIndex
                                onActivated: function(index) {
                                    SettingsController.setCloudAsrLiveFallbackIndex(index)
                                }
                            }
                        }

                        UiLabel {
                            tokens: root.tokens
                            kind: noteKind
                            color: root.tokens.textSecondary
                            wrapMode: Text.WordWrap
                            Layout.fillWidth: true
                            text: qsTr("若 Live 握手失败或中途断线，录音不会中断；松手后自动以全程完整录音交由备份引擎完成转录。")
                        }
                    }
                }

                UiLabel {
                    objectName: "asrCloudDialectHint"
                    tokens: root.tokens
                    kind: noteKind
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    color: root.tokens.textSecondary
                    text: SettingsController.cloudAsrProvider === "gemini"
                        ? qsTr("方言说明：Google 模型中文以标准国语为主（尤其专用转录模型），广东话／台语较弱；讲广东话建议改用 Groq，讲台语建议用本机 Breeze-ASR-26。")
                        : (SettingsController.cloudAsrProvider === "custom"
                            ? qsTr("方言说明：国语、广东话与台语支持度取决于自定义端点所用的模型。")
                            : qsTr("方言说明：Whisper 引擎支持国语、广东话及多语辨识并转繁体输出；讲台语建议搭配本机 Breeze-ASR-26 效果最佳。"))
                }

                // Google Gemini / Groq 免費 API 金鑰申請教學（可展開／切換）
                Rectangle {
                    id: voiceApiGuideCard
                    objectName: "voiceCloudApiGuideCard"
                    property bool expanded: false
                    property int guideTab: SettingsController.cloudAsrProvider === "groq" ? 1 : 0
                    Layout.fillWidth: true
                    Layout.topMargin: 4
                    radius: root.tokens.cornerRadiusControl
                    color: root.tokens.surfaceMuted
                    border.width: 1
                    border.color: root.tokens.border
                    implicitHeight: voiceApiGuideCol.implicitHeight + 18

                    ColumnLayout {
                        id: voiceApiGuideCol
                        anchors.fill: parent
                        anchors.margins: 9
                        anchors.leftMargin: 12
                        anchors.rightMargin: 12
                        spacing: 8

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            CompactButton {
                                objectName: "toggleVoiceApiGuideButton"
                                tokens: root.tokens
                                flat: true
                                text: voiceApiGuideCard.expanded
                                    ? qsTr("▾ 收起免费 API 密钥申请教学（Google Gemini / Groq）")
                                    : qsTr("▸ 如何申请免费 API 密钥？（Google Gemini / Groq）")
                                onClicked: voiceApiGuideCard.expanded = !voiceApiGuideCard.expanded
                            }

                            Item { Layout.fillWidth: true }

                            ChipGroup {
                                objectName: "voiceApiGuideTabs"
                                visible: voiceApiGuideCard.expanded
                                tokens: root.tokens
                                model: ["Google Gemini", "Groq"]
                                currentIndex: voiceApiGuideCard.guideTab
                                onActivated: function(index) {
                                    voiceApiGuideCard.guideTab = index
                                }
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            visible: voiceApiGuideCard.expanded && voiceApiGuideCard.guideTab === 0
                            spacing: 6

                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                text: qsTr("Google Gemini（推荐：单次请求即可跨语言翻译，免费额度高）：\n1. 点击下方按钮前往 Google AI Studio，使用 Google 账号登录。\n2. 点击「Create API key」创建密钥，复制以 AIza 开头的字符串。\n3. 回到上方将供应商选为 Gemini，粘贴密钥并点击「保存」即可开始说话。")
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                CompactButton {
                                    objectName: "voiceOpenGeminiGuideButton"
                                    tokens: root.tokens
                                    trailingIcon: "external"
                                    text: qsTr("前往 Google AI Studio 申请")
                                    onClicked: SettingsController.openGeminiApiKeyPage()
                                }
                                Item { Layout.fillWidth: true }
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            visible: voiceApiGuideCard.expanded && voiceApiGuideCard.guideTab === 1
                            spacing: 6

                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                text: qsTr("Groq（推荐：Whisper-large-v3-turbo 识别极快，提供免费额度）：\n1. 点击下方按钮前往 Groq Console，使用 Google 或 GitHub 账号登录。\n2. 点击「Create API Key」，输入名称（如 Hibiki）后复制以 gsk_ 开头的密钥。\n3. 回到上方将供应商选为 Groq，粘贴密钥并点击「保存」即可开始说话。")
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                CompactButton {
                                    objectName: "voiceOpenGroqGuideButton"
                                    tokens: root.tokens
                                    trailingIcon: "external"
                                    text: qsTr("前往 Groq Console 申请")
                                    onClicked: SettingsController.openGroqApiKeyPage()
                                }
                                Item { Layout.fillWidth: true }
                            }
                        }
                    }
                }
            }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                CompactButton {
                    objectName: "addLocalAsrKeyButton"
                    tokens: root.tokens
                    flat: true
                    text: SettingsController.localAsrVoiceKeyCreated
                        ? qsTr("已建立离线繁体语音键") : qsTr("+ 建立离线繁体语音键")
                    enabled: !SettingsController.localAsrVoiceKeyCreated
                    onClicked: SettingsController.createLocalAsrVoiceKey()
                }

                CompactButton {
                    objectName: "addCloudAsrKeyButton"
                    tokens: root.tokens
                    flat: true
                    text: SettingsController.cloudAsrVoiceKeyCreated
                        ? qsTr("已建立云端 AI 语音键") : qsTr("+ 建立云端 AI 语音键")
                    enabled: !SettingsController.cloudAsrVoiceKeyCreated
                    onClicked: SettingsController.createCloudAsrVoiceKey()
                }

                Item { Layout.fillWidth: true }

                CompactButton {
                    objectName: "openVoiceDictionaryFromAsrButton"
                    tokens: root.tokens
                    flat: true
                    text: qsTr("常用字字典…")
                    onClicked: voiceDictionaryDialog.open()
                }

                CompactButton {
                    objectName: "closeAsrSettingsButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("关闭")
                    onClicked: asrSettingsDialog.reject()
                }
            }
        }
    }

    // 外部應用程式支援：兩張卡片豎排、各占一整行，卡片右側是官網 / 下載 / 連線三個操作。
    // 「造訪官網」「下載外掛程式」用直角弱化樣式，「連線外掛程式」才是圓角主按鈕。
    SettingsDialog {
        id: externalAppsDialog
        objectName: "externalAppsDialog"
        tokens: root.tokens
        preferredWidth: 720
        title: qsTr("外部应用程序支持")
        titleNote: qsTr("连接后语音键会改用插件提供的语音模式")
        closeButtonObjectName: "closeExternalAppsButton"

        component PluginCard: Rectangle {
            id: card
            property string objectPrefix: ""
            property string appName: ""
            property string tagline: ""
            property string description: ""
            property string logoSource: ""
            property string statusText: ""
            property bool statusOk: false
            property color statusColor: root.tokens.textSecondary
            property string connectText: qsTr("连接插件")
            property string downloadText: qsTr("下载插件")
            property bool connectEnabled: true
            signal openWebsiteRequested()
            signal downloadRequested()
            signal connectRequested()

            implicitHeight: cardRow.implicitHeight + 28
            radius: root.tokens.cornerRadiusCard
            color: root.tokens.surfaceMuted
            border.width: root.tokens.hairlineWidth
            border.color: cardHover.containsMouse
                ? root.tokens.borderStrong : root.tokens.border
            Behavior on border.color { ColorAnimation { duration: 80 } }

            // 卡片本身只做懸停意見回饋，點擊不跳官網；跳轉必須點「造訪官網」。
            MouseArea {
                id: cardHover
                anchors.fill: parent
                hoverEnabled: true
            }

            RowLayout {
                id: cardRow
                anchors.fill: parent
                anchors.margins: 14
                spacing: 12

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.alignment: Qt.AlignTop
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10

                        // 深色模式下圖示與底色一起反色。
                        Rectangle {
                            Layout.alignment: Qt.AlignTop
                            width: 40
                            height: 40
                            radius: 10
                            color: root.tokens.darkMode ? "#EBEBEB" : "#141414"

                            Image {
                                anchors.centerIn: parent
                                source: root.tokens.darkMode
                                    ? card.logoSource.toString().replace("-mark.svg", "-mark-dark.png")
                                    : card.logoSource
                                sourceSize.width: 24
                                sourceSize.height: 24
                                width: 22
                                height: 22
                                smooth: true
                                fillMode: Image.PreserveAspectFit
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            Layout.alignment: Qt.AlignVCenter
                            spacing: 2

                            Label {
                                text: card.appName
                                font.family: root.tokens.fontFamily
                                font.pixelSize: root.tokens.fontSizeSection
                                font.weight: Font.Normal
                                color: root.tokens.textPrimary
                            }

                            Label {
                                Layout.fillWidth: true
                                text: card.tagline
                                font.family: root.tokens.fontFamily
                                font.pixelSize: root.tokens.fontSizeSmall
                                color: root.tokens.textTertiary
                                elide: Text.ElideRight
                            }
                        }
                    }

                    Label {
                        Layout.fillWidth: true
                        text: card.description
                        font.family: root.tokens.fontFamily
                        font.pixelSize: root.tokens.fontSizeControl
                        lineHeight: 1.35
                        lineHeightMode: Text.ProportionalHeight
                        color: root.tokens.textSecondary
                        wrapMode: Text.WordWrap
                    }

                    StatusPill {
                        tokens: root.tokens
                        label: card.statusText
                        ok: card.statusOk
                        dotColor: card.statusOk ? "transparent" : card.statusColor
                    }
                }

                ColumnLayout {
                    Layout.alignment: Qt.AlignTop
                    // 三個動作按鈕固定寬度：版面配置擠壓時也不讓文字被截成省略號。
                    Layout.minimumWidth: 140
                    Layout.preferredWidth: 140
                    Layout.maximumWidth: 140
                    spacing: 4

                    // 三個動作按鈕靠右對齊，寬度按文字自適應，不鋪滿整列。
                    CompactButton {
                        objectName: card.objectPrefix + "WebsiteButton"
                        Layout.alignment: Qt.AlignRight
                        tokens: root.tokens
                        flat: true
                        radiusless: true
                        trailingIcon: "external"
                        text: qsTr("访问官网")
                        Accessible.name: card.appName + " " + qsTr("官网")
                        onClicked: card.openWebsiteRequested()
                    }

                    CompactButton {
                        objectName: card.objectPrefix + "DownloadButton"
                        Layout.alignment: Qt.AlignRight
                        tokens: root.tokens
                        flat: true
                        radiusless: true
                        text: card.downloadText
                        Accessible.name: card.appName + " " + card.downloadText
                        onClicked: card.downloadRequested()
                    }

                    CompactButton {
                        objectName: card.objectPrefix + "ConnectButton"
                        Layout.alignment: Qt.AlignRight
                        tokens: root.tokens
                        text: card.connectText
                        highlighted: true
                        enabled: card.connectEnabled
                        Accessible.name: card.appName + " " + card.connectText
                        onClicked: card.connectRequested()
                    }
                }
            }
        }

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingMedium

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 12

                PluginCard {
                    objectName: "vokiePluginCard"
                    Layout.fillWidth: true
                    objectPrefix: "vokie"
                    appName: "Vokie"
                    tagline: qsTr("AI 语音输入")
                    description: SettingsController.voicePluginConnected
                        ? qsTr("已接收 %1 个语音模式，语音键已由插件接管")
                            .arg(SettingsController.voicePluginModeCount)
                        : qsTr("语音输入、闪记、翻译输入与指令，都能用遥控器语音键触发")
                    logoSource: Qt.resolvedUrl("assets/vokie-mark.svg")
                    statusText: SettingsController.voicePluginConnected
                        ? qsTr("已连接")
                        : String(SettingsController.voicePluginState) === "listening"
                            ? qsTr("等待连接") : qsTr("未连接")
                    statusOk: SettingsController.voicePluginConnected
                    statusColor: SettingsController.voicePluginConnected
                        ? tokens.successColor
                        : String(SettingsController.voicePluginState) === "listening"
                            ? tokens.voiceAccent : tokens.textSecondary
                    connectText: SettingsController.voicePluginConnected
                        ? qsTr("断开连接")
                        : String(SettingsController.voicePluginState) === "listening"
                            ? qsTr("取消连接") : qsTr("连接插件")
                    onOpenWebsiteRequested: SettingsController.openVokieWebsite()
                    onDownloadRequested: SettingsController.openVokiePluginDownload()
                    onConnectRequested: {
                        if (SettingsController.voicePluginConnected
                                || String(SettingsController.voicePluginState) === "listening") {
                            SettingsController.disconnectVoicePlugin()
                        } else {
                            SettingsController.connectVoicePlugin()
                        }
                    }
                }

                PluginCard {
                    objectName: "openmexiaPluginCard"
                    Layout.fillWidth: true
                    objectPrefix: "openmexia"
                    appName: "OpenMexia"
                    tagline: qsTr("开源智能家居控制中枢")
                    description: qsTr("把遥控器变成家里的控制面板，目前支持米家设备")
                    logoSource: Qt.resolvedUrl("assets/openmexia-mark.svg")
                    statusText: SettingsController.openMexiaConnected
                        ? qsTr("已连接 · %1 台设备").arg(SettingsController.openMexiaDeviceCount)
                        : qsTr("未连接")
                    statusOk: SettingsController.openMexiaConnected
                    statusColor: SettingsController.openMexiaConnected
                        ? tokens.successColor : tokens.textSecondary
                    downloadText: qsTr("下载软件")
                    connectText: SettingsController.openMexiaConnected
                        ? qsTr("断开连接") : qsTr("连接软件")
                    onOpenWebsiteRequested: SettingsController.openOpenMexiaWebsite()
                    onDownloadRequested: SettingsController.openOpenMexiaDownload()
                    onConnectRequested: {
                        if (SettingsController.openMexiaConnected) {
                            SettingsController.disconnectOpenMexia()
                        } else {
                            SettingsController.connectOpenMexia()
                        }
                    }
                }
            }

            UiLabel {
                objectName: "externalAppsNote"
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("连接后，当前语音键会替换为插件提供的语音模式；插件语音键的快捷键由插件自带，只能改名，不能删除也不能改快捷键。")
            }

            RowLayout {
                Layout.fillWidth: true

                Item { Layout.fillWidth: true }

                CompactButton {
                    objectName: "closeExternalAppsDialogButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    text: qsTr("关闭")
                    onClicked: externalAppsDialog.reject()
                }
            }
        }
    }

    // 語音快捷鍵復用按鍵頁的二級錄入彈出視窗：只有這裡能把快捷鍵寫給語音鍵。
    ShortcutRecorderDialog {
        id: voiceShortcutRecorder
        objectName: "voiceShortcutRecorderDialog"
        tokens: root.tokens
        onChordAccepted: function(chord) {
            SettingsController.setVoiceSlotHotkey(root.voiceRecorderSlot, chord)
        }
    }

    function settleInputUiAfterStop() {
        if (voiceShortcutRecorder.visible && !SettingsController.hotkeyCaptureActive)
            voiceShortcutRecorder.finishClose()
    }

    ScrollView {
        id: voiceScroll
        objectName: "voiceScroll"
        anchors.fill: parent
        anchors.bottomMargin: 48
        clip: true
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        ScrollBar.vertical.policy: ScrollBar.AsNeeded

        ColumnLayout {
            id: voicePageContent
            objectName: "voicePageContent"
            width: Math.max(0, voiceScroll.availableWidth)
            x: 0
            y: 0
            spacing: 0

            // ── 頁面標題（稿裡的 .head：40 高 + 20 下邊距）──
            Item {
                id: voicePageHeader
                objectName: "voicePageHeader"
                Layout.fillWidth: true
                Layout.preferredHeight: 60

                RowLayout {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    height: 40
                    spacing: 12

                    Label {
                        objectName: "voicePageTitle"
                        text: qsTr("语音")
                        font.family: tokens.fontFamilyDisplay
                        font.pixelSize: tokens.fontSizePageTitle
                        font.weight: Font.Normal
                        color: tokens.textPrimary
                        Layout.alignment: Qt.AlignVCenter
                        HoverHandler { id: voiceTitleHover }
                    }
                    InfoBubbleBadge {
                        objectName: "voicePageSubtitleBubble"
                        tokens: root.tokens
                        text: qsTr("音频通路与语音键")
                        externalHovered: voiceTitleHover.hovered
                        Layout.alignment: Qt.AlignVCenter
                    }
                    Label {
                        objectName: "voicePageSubtitle"
                        visible: false
                        text: qsTr("音频通路与语音键")
                    }
                    Item { Layout.fillWidth: true }
                }
            }

            // ── 稿裡的 .cols：兩列 1fr 1fr，gap 16，頂部對齊 ──
            RowLayout {
                Layout.fillWidth: true
                spacing: 16

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 0
                    Layout.alignment: Qt.AlignTop
                    spacing: 16

                    SectionFrame {
                        objectName: "audioPrerequisiteSection"
                        tokens: root.tokens
                        Layout.fillWidth: true
                        titleText: qsTr("音频前置")
                        titleObjectName: "audioPrerequisiteSectionTitle"

                        InlineSettingsRow {
                            objectName: "virtualAudioRow"
                            tokens: root.tokens
                            stateColumnWidth: root.settingsStateColumnWidth
                            actionColumnWidth: root.settingsActionColumnWidth
                            titleText: qsTr("虚拟音频")
                            alwaysShowDescription: DiagnosticsController.vbCableTestMessage.length > 0
                                || DiagnosticsController.driverErrorMessage.length > 0
                                || DiagnosticsController.driverInfoMessage.length > 0
                            descriptionText: DiagnosticsController.vbCableTestMessage.length > 0
                                ? qsTr(DiagnosticsController.vbCableTestMessage)
                                : DiagnosticsController.driverErrorMessage.length > 0
                                    ? qsTr(DiagnosticsController.driverErrorMessage)
                                    : DiagnosticsController.driverInfoMessage.length > 0
                                        ? qsTr(DiagnosticsController.driverInfoMessage)
                                        : qsTr("安装后提供虚拟声卡")
                            stateText: DiagnosticsController.driverErrorMessage.length > 0
                                ? qsTr("点击“安装”")
                                : DiagnosticsController.driverStatusMessage.length > 0
                                    ? qsTr("已安装")
                                    : DiagnosticsController.driverInfoMessage.length > 0
                                        ? ((DiagnosticsController.driverInfoMessage.indexOf("正在") >= 0
                                            || DiagnosticsController.driverInfoMessage.indexOf(
                                                qsTr("正在")) >= 0)
                                            ? qsTr("正在处理")
                                            : (DiagnosticsController.driverInfoMessage.indexOf("重启电脑") >= 0
                                                || DiagnosticsController.driverInfoMessage.indexOf(
                                                    qsTr("重启电脑")) >= 0)
                                                ? qsTr("请重启电脑")
                                                : qsTr("点击“安装”"))
                                        : (root.checkState("vb_cable_endpoints") === "正常"
                                            || root.checkState("vb_cable_endpoints") === qsTr("正常"))
                                            ? qsTr("已安装")
                                            : root.checkState("vb_cable_endpoints")
                            stateColor: DiagnosticsController.driverErrorMessage.length > 0
                                ? tokens.errorColor
                                : DiagnosticsController.driverStatusMessage.length > 0
                                    ? tokens.successColor
                                    : DiagnosticsController.driverInfoMessage.length > 0
                                        ? tokens.voiceAccent
                                        : root.checkColor("vb_cable_endpoints")

                            editorData: [
                                CompactButton {
                                    id: installVirtualAudioButton
                                    objectName: "installVirtualAudioButton"
                                    tokens: root.tokens
                                    flat: true
                                    text: root.virtualAudioInstalled
                                        ? qsTr("卸载") : qsTr("安装")
                                    enabled: !root.configurationWriteBusy
                                        && !root.voiceHotkeyBusy
                                    onClicked: driverConfirmDialog.open()
                                    KeyNavigation.backtab: root.backTabTarget
                                },
                                CompactButton {
                                    id: testVbCableChannelButton
                                    objectName: "testVbCableChannelButton"
                                    tokens: root.tokens
                                    flat: true
                                    text: qsTr("测试")
                                    enabled: !DiagnosticsController.isRefreshing
                                        && !root.configurationWriteBusy
                                        && !root.voiceHotkeyBusy
                                    onClicked: SettingsController.bridgeRunning
                                        ? bridgeTestConfirmDialog.open()
                                        : DiagnosticsController.testVbCableChannel()
                                    KeyNavigation.tab: root.tabTarget
                                }
                            ]
                            CompactButton {
                                objectName: "recoverBridgeButton"
                                tokens: root.tokens
                                text: qsTr("启动服务")
                                highlighted: true
                                visible: DiagnosticsController.vbCableBridgeRecoveryNeeded
                                enabled: !root.configurationWriteBusy
                                    && !root.voiceHotkeyBusy
                                onClicked: SettingsController.startBridge()
                            }
                        }

                        InlineSettingsRow {
                            objectName: "outputEndpointRow"
                            tokens: root.tokens
                            stateColumnWidth: root.settingsStateColumnWidth
                            actionColumnWidth: root.settingsActionColumnWidth
                            titleText: qsTr("输出端点")
                            descriptionText: qsTr("选择虚拟声卡输出")
                            // 稿裡端點正常時不顯示狀態，只有出問題才亮 pill
                            statePillVisible: Qt.colorEqual(stateColor, tokens.errorColor)
                            stateText: root.checkState("output_endpoint")
                            stateColor: root.checkColor("output_endpoint")

                            editorData: [
                                SelectionComboBox {
                                    id: endpointCombo
                                    objectName: "endpointCombo"
                                    tokens: root.tokens
                                    recommendedIndex: SettingsController.recommendedEndpointIndex
                                    Layout.preferredWidth: 168
                                    model: SettingsController.endpointOptions
                                    currentIndex: SettingsController.selectedEndpointIndex
                                    onActivated: SettingsController.selectAndPersistOutputEndpointIndex(index)
                                    enabled: !root.configurationWriteBusy
                                        && !root.voiceHotkeyBusy
                                    Accessible.name: qsTr("输出端点")
                                }
                            ]
                        }

                        InlineSettingsRow {
                            objectName: "microphonePrivacyRow"
                            tokens: root.tokens
                            actionColumnWidth: root.settingsActionColumnWidth
                            titleText: qsTr("麦克风权限")
                            descriptionText: qsTr("允许语音程序访问麦克风")

                            CompactButton {
                                objectName: "openMicrophonePrivacyButton"
                                tokens: root.tokens
                                flat: true
                                trailingIcon: "external"
                                text: qsTr("麦克风隐私")
                                onClicked: SettingsController.openMicrophonePrivacySettings()
                            }
                        }
                    }

                    SectionFrame {
                        objectName: "voiceProfileSection"
                        tokens: root.tokens
                        Layout.fillWidth: true
                        titleText: qsTr("配置档案")
                        titleObjectName: "voiceProfileSectionTitle"

                        InlineSettingsRow {
                            objectName: "voiceProfileHintRow"
                            tokens: root.tokens
                            stateColumnWidth: 0
                            actionColumnWidth: root.settingsActionColumnWidth
                            titleText: qsTr("已保存配置")
                            alwaysShowDescription: root.activeVoiceProfileName.length > 0
                            descriptionText: root.activeVoiceProfileName.length > 0
                                ? qsTr("当前使用「%1」").arg(qsTr(root.activeVoiceProfileName))
                                : qsTr("切换按键映射与语音模式")
                            showDivider: false

                            CompactButton {
                                objectName: "manageVoiceProfilesButton"
                                tokens: root.tokens
                                text: qsTr("管理配置…")
                                enabled: !root.configurationWriteBusy
                                onClicked: voiceProfileManagerDialog.open()
                            }
                        }

                        UiLabel {
                            objectName: "voiceProfileMessage"
                            tokens: root.tokens
                            kind: noteKind
                            Layout.fillWidth: true
                            Layout.bottomMargin: 12
                            visible: text.length > 0 && !voiceProfileManagerDialog.visible
                            text: qsTr(root.voiceProfileMessage)
                            textFormat: Text.PlainText
                            wrapMode: Text.WrapAnywhere
                        }
                    }

                }

                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.preferredWidth: 0
                    Layout.alignment: Qt.AlignTop
                    spacing: 16

                    SectionFrame {
                        objectName: "voiceKeySection"
                        tokens: root.tokens
                        Layout.fillWidth: true
                        titleText: qsTr("语音键")
                        titleObjectName: "voiceKeySectionTitle"

                        // 兩個短按行為可以同時開啟：切換模式換槽位，每條語音鍵的
                        // 「短按延遲傳送」把唯一那一次按鍵推遲下發，避開輸入法的
                        // 短按/長按競爭。
                        InlineSettingsRow {
                            objectName: "voiceCycleShortPressRow"
                            tokens: root.tokens
                            titleText: qsTr("短按切换模式")
                            descriptionText: qsTr("可适配部分输入法的双模式或多个输入法")
                            showDivider: true

                            CompactSwitch {
                                objectName: "voiceCycleShortPressSwitch"
                                tokens: root.tokens
                                checked: SettingsController.voiceCycleShortPress
                                enabled: !root.configurationWriteBusy
                                    && !root.voiceHotkeyBusy
                                Accessible.name: qsTr("短按切换模式")
                                onToggled: {
                                    if (checked !== SettingsController.voiceCycleShortPress)
                                        SettingsController.setVoiceCycleShortPress(checked)
                                }
                            }
                        }

                        InlineSettingsRow {
                            objectName: "longSpeechToggleModeRow"
                            tokens: root.tokens
                            titleText: qsTr("长语音模式（开关型 / >15秒自动续录）")
                            descriptionText: qsTr("按一下开始录音，满 15 秒自动续接下一段音频，再按一下结束并转文字")
                            showDivider: true

                            RowLayout {
                                spacing: 8

                                ComboBox {
                                    objectName: "longSpeechLimitCombo"
                                    visible: SettingsController.longSpeechToggleMode
                                    model: SettingsController.remoteRecordingLimitOptions
                                    currentIndex: SettingsController.remoteRecordingLimitIndex
                                    enabled: !root.configurationWriteBusy && !root.voiceHotkeyBusy
                                    implicitWidth: 96
                                    font.family: root.tokens.fontFamily
                                    font.pixelSize: root.tokens.fontSizeSmall
                                    onActivated: function(index) {
                                        if (index !== SettingsController.remoteRecordingLimitIndex)
                                            SettingsController.setRemoteRecordingLimit(index)
                                    }
                                }

                                CompactSwitch {
                                    objectName: "longSpeechToggleModeSwitch"
                                    tokens: root.tokens
                                    checked: SettingsController.longSpeechToggleMode
                                    enabled: !root.configurationWriteBusy
                                        && !root.voiceHotkeyBusy
                                    Accessible.name: qsTr("长语音模式（开关型 / >15秒自动续录）")
                                    onToggled: {
                                        if (checked !== SettingsController.longSpeechToggleMode)
                                            SettingsController.setLongSpeechToggleMode(checked)
                                    }
                                }
                            }
                        }

                        InlineSettingsRow {
                            objectName: "voiceTrayBadgeRow"
                            tokens: root.tokens
                            titleText: qsTr("托盘指示当前模式")
                            descriptionText: qsTr("托盘图标实时显示当前语音键徽章")
                            showDivider: true

                            CompactSwitch {
                                objectName: "voiceTrayBadgeSwitch"
                                tokens: root.tokens
                                checked: SettingsController.voiceTrayBadgeEnabled
                                enabled: !root.configurationWriteBusy
                                Accessible.name: qsTr("在托盘指示当前语音模式")
                                onToggled: {
                                    if (checked !== SettingsController.voiceTrayBadgeEnabled)
                                        SettingsController.setVoiceTrayBadgeEnabled(checked)
                                }
                            }
                        }

                        InlineSettingsRow {
                            objectName: "voiceKeyTutorialRow"
                            tokens: root.tokens
                            actionColumnWidth: root.settingsActionColumnWidth
                            titleText: qsTr("语音键帮助")
                            descriptionText: qsTr("查看语音键录入、模式切换与延迟发送说明")
                            showDivider: true

                            // 與「麥克風隱私權」入口保持同樣的文字連結樣式。
                            CompactButton {
                                objectName: "voiceKeyTutorialButton"
                                tokens: root.tokens
                                flat: true
                                trailingIcon: "external"
                                text: qsTr("查看教程")
                                Accessible.name: qsTr("打开语音键帮助")
                                onClicked: SettingsController.openVoiceKeyTutorial()
                            }
                        }

                        InlineSettingsRow {
                            objectName: "voiceCycleToastRow"
                            tokens: root.tokens
                            titleText: qsTr("模式切换气泡")
                            descriptionText: qsTr("切换时显示模式名称")
                            showDivider: true

                            editorData: [
                                IconButton {
                                    objectName: "voiceCycleToastAdjustButton"
                                    tokens: root.tokens
                                    iconName: "moveVertical"
                                    iconColor: root.tokens.darkMode
                                        ? root.tokens.textSecondary
                                        : "#9a9a9a"
                                    // 關閉提示氣泡時沒有可調的位置。
                                    enabled: SettingsController.voiceCycleToastThemeIndex
                                        !== SettingsController.voiceCycleToastOffIndex
                                    Accessible.name: qsTr("调整气泡位置")
                                    onClicked: voiceToastTuner.open()
                                },
                                ChipGroup {
                                    objectName: "voiceCycleToastChips"
                                    tokens: root.tokens
                                    model: [qsTr("深色"), qsTr("浅色"), qsTr("关闭")]
                                    currentIndex: SettingsController.voiceCycleToastThemeIndex
                                    onActivated: SettingsController.setVoiceCycleToastThemeIndex(index)
                                }
                            ]
                        }

                        InlineSettingsRow {
                            objectName: "voiceKeyConfigRow"
                            tokens: root.tokens
                            titleText: qsTr("语音键配置")
                            alwaysShowDescription: true
                            descriptionText: qsTr("已配置 %1 个语音键")
                                .arg(SettingsController.voiceKeyConfigs.length)
                            showDivider: false

                            CompactButton {
                                objectName: "manageVoiceKeysButton"
                                tokens: root.tokens
                                text: qsTr("管理配置…")
                                enabled: !root.configurationWriteBusy
                                onClicked: voiceKeyManagerDialog.open()
                            }
                        }
                    }
                }
            }

            // 直出語音打字（免虛擬音效卡）：本機離線 Breeze-ASR-26 繁體中文 + 雲端 AI API。
            SectionFrame {
                objectName: "directAsrSection"
                tokens: root.tokens
                Layout.fillWidth: true
                Layout.topMargin: 16
                titleText: qsTr("免虚拟声卡直出语音打字")
                titleObjectName: "directAsrSectionTitle"

                InlineSettingsRow {
                    objectName: "directAsrSummaryRow"
                    tokens: root.tokens
                    titleText: qsTr("离线繁体 / 云端 AI 语音识别")
                    descriptionText: qsTr("按住遥控器麦克风说话，自动转台湾繁体并直接输入当前窗口")
                    stateText: (SettingsController.asrModelReady || SettingsController.cloudAsrReady)
                        ? qsTr("已就绪") : qsTr("未设置")
                    stateColor: (SettingsController.asrModelReady || SettingsController.cloudAsrReady)
                        ? tokens.successColor : tokens.textSecondary
                    showDivider: true

                    CompactButton {
                        objectName: "openDirectAsrSettingsButton"
                        tokens: root.tokens
                        text: qsTr("语音识别设置…")
                        enabled: !root.configurationWriteBusy
                        onClicked: asrSettingsDialog.open()
                    }
                }

                InlineSettingsRow {
                    objectName: "directAsrOutputLanguageRow"
                    tokens: root.tokens
                    titleText: qsTr("输出语言")
                    descriptionText: qsTr("支持跨语言翻译：说中文可输出英文/日文，说日文可输出中文/英文")
                    showDivider: true

                    ChipGroup {
                        objectName: "directAsrOutputLanguageChips"
                        tokens: root.tokens
                        model: ["繁體中文", "简体中文", "English", "日本語", qsTr("原文")]
                        currentIndex: SettingsController.asrOutputScriptIndex
                        onActivated: function(index) {
                            SettingsController.setAsrOutputScriptIndex(index)
                        }
                    }
                }

                InlineSettingsRow {
                    objectName: "directAsrOutputCycleRow"
                    tokens: root.tokens
                    titleText: qsTr("语种输出切换")
                    alwaysShowDescription: true
                    descriptionText: qsTr("当前轮换顺序：%1").arg(SettingsController.asrOutputCycleSummary)
                    showDivider: true

                    CompactButton {
                        objectName: "openAsrOutputCycleButton"
                        tokens: root.tokens
                        text: qsTr("设置切换顺序…")
                        enabled: !root.configurationWriteBusy
                        onClicked: asrOutputCycleDialog.open()
                    }
                }

                InlineSettingsRow {
                    objectName: "directAsrAddonRow"
                    tokens: root.tokens
                    titleText: qsTr("离线语音引擎插件（升级为完整版）")
                    alwaysShowDescription: SettingsController.offlineAsrAddonBusy
                    descriptionText: SettingsController.offlineAsrAddonStatusText
                    stateText: SettingsController.offlineAsrEngineReady
                        ? qsTr("已就绪") : qsTr("未安装")
                    stateColor: SettingsController.offlineAsrEngineReady
                        ? tokens.successColor : tokens.textSecondary
                    showDivider: true

                    RowLayout {
                        spacing: root.tokens.spacingSmall

                        CompactButton {
                            objectName: "directAsrAddonActionButton"
                            tokens: root.tokens
                            flat: true
                            visible: SettingsController.offlineAsrAddonBusy
                            text: qsTr("取消下载")
                            onClicked: SettingsController.cancelOfflineAsrAddonDownload()
                        }

                        CompactSwitch {
                            id: directAsrAddonSwitch
                            objectName: "directAsrAddonSwitch"
                            tokens: root.tokens
                            Binding {
                                target: directAsrAddonSwitch
                                property: "checked"
                                value: SettingsController.offlineAsrAddonEnabled
                                restoreMode: Binding.RestoreNone
                            }
                            enabled: !root.configurationWriteBusy
                                && !SettingsController.offlineAsrEngineBundled
                                && !SettingsController.offlineAsrAddonBusy
                            Accessible.name: qsTr("离线语音引擎插件（升级为完整版）")
                            onToggled: SettingsController.setOfflineAsrAddonEnabled(checked)
                        }
                    }
                }

                InlineSettingsRow {
                    objectName: "voiceDictionarySummaryRow"
                    tokens: root.tokens
                    titleText: qsTr("常用字字典")
                    descriptionText: qsTr("编辑专有名词提示与错字自动修正，避免语音乱出字")
                    stateText: SettingsController.voiceDictionaryCount > 0
                        ? qsTr("已启用 %1 笔").arg(SettingsController.voiceDictionaryCount)
                        : qsTr("未设置")
                    stateColor: SettingsController.voiceDictionaryCount > 0
                        ? tokens.successColor : tokens.textSecondary
                    showDivider: true

                    CompactButton {
                        objectName: "openVoiceDictionaryButton"
                        tokens: root.tokens
                        text: qsTr("编辑字典…")
                        enabled: !root.configurationWriteBusy
                        onClicked: voiceDictionaryDialog.open()
                    }
                }

                InlineSettingsRow {
                    objectName: "voiceEditLastRow"
                    tokens: root.tokens
                    titleText: qsTr("连按语音键修改上一句")
                    descriptionText: qsTr("短按后长按或连按两下语音键进入修正；也可在「按键」页将静音键等任意键设为「语音修改上一句」")
                    showDivider: true

                    CompactSwitch {
                        id: voiceEditLastSwitch
                        objectName: "voiceEditLastSwitch"
                        tokens: root.tokens
                        Binding {
                            target: voiceEditLastSwitch
                            property: "checked"
                            value: SettingsController.voiceEditLastEnabled
                            restoreMode: Binding.RestoreNone
                        }
                        enabled: !root.configurationWriteBusy
                        Accessible.name: qsTr("连按语音键修改上一句")
                        onToggled: SettingsController.setVoiceEditLastEnabled(checked)
                    }
                }

                InlineSettingsRow {
                    objectName: "subtitleSummaryRow"
                    tokens: root.tokens
                    titleText: qsTr("打开字幕")
                    descriptionText: qsTr("无游标输入时在屏幕底部以电视大字显示刚说出的语音内容（可于「按键」页绑定快捷键开关）")
                    showDivider: subtitleComparisonPanel.visible

                    RowLayout {
                        spacing: root.tokens.spacingSmall

                        CompactButton {
                            objectName: "openSubtitleSettingsButton"
                            tokens: root.tokens
                            flat: true
                            text: qsTr("字幕设置…")
                            enabled: !root.configurationWriteBusy
                            onClicked: subtitleSettingsDialog.open()
                        }

                        CompactSwitch {
                            id: subtitleEnabledSwitch
                            objectName: "subtitleEnabledSwitch"
                            tokens: root.tokens
                            Binding {
                                target: subtitleEnabledSwitch
                                property: "checked"
                                value: SettingsController.subtitleEnabled
                                restoreMode: Binding.RestoreNone
                            }
                            enabled: !root.configurationWriteBusy
                            Accessible.name: qsTr("打开字幕")
                            onToggled: SettingsController.setSubtitleEnabled(checked)
                        }
                    }
                }

                // ── 字幕「原文與輸出結果對照表」──
                ColumnLayout {
                    id: subtitleComparisonPanel
                    objectName: "subtitleComparisonTable"
                    Layout.fillWidth: true
                    Layout.topMargin: 8
                    spacing: 6
                    visible: SettingsController.subtitleEnabled
                        || SettingsController.subtitleComparisonHistory.length > 0

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        UiLabel {
                            tokens: root.tokens
                            kind: bodyKind
                            text: qsTr("原文与输出结果对照表")
                        }

                        InfoBubbleBadge {
                            tokens: root.tokens
                            text: qsTr("实时记录每次语音识别的说话原文与最终翻译／输出结果，点击任一行可复制输出结果")
                        }

                        Item { Layout.fillWidth: true }

                        CompactButton {
                            objectName: "clearSubtitleComparisonButton"
                            tokens: root.tokens
                            flat: true
                            text: qsTr("清空")
                            enabled: SettingsController.subtitleComparisonHistory.length > 0
                            onClicked: SettingsController.clearSubtitleComparisonHistory()
                        }
                    }

                    // 雙欄表頭（原文 | 輸出結果）
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 32
                        radius: root.tokens.cornerRadiusSmall
                        color: root.tokens.surfaceMuted
                        border.width: 1
                        border.color: root.tokens.border

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 10
                            anchors.rightMargin: 10
                            spacing: 10

                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                text: qsTr("原文")
                            }

                            Rectangle {
                                width: 1
                                Layout.fillHeight: true
                                Layout.topMargin: 5
                                Layout.bottomMargin: 5
                                color: root.tokens.border
                            }

                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                Layout.fillWidth: true
                                Layout.preferredWidth: 1
                                text: qsTr("输出结果")
                            }
                        }
                    }

                    // 空白提示
                    Rectangle {
                        Layout.fillWidth: true
                        visible: SettingsController.subtitleComparisonHistory.length === 0
                        implicitHeight: 46
                        radius: root.tokens.cornerRadiusSmall
                        color: "transparent"
                        border.width: 1
                        border.color: root.tokens.border

                        UiLabel {
                            anchors.centerIn: parent
                            tokens: root.tokens
                            kind: noteKind
                            text: qsTr("尚无字幕对照记录；按住遥控器语音键说话后将自动显示在此")
                        }
                    }

                    // 可捲動對照列表（最新一筆在最上方）
                    ScrollView {
                        Layout.fillWidth: true
                        Layout.preferredHeight: Math.min(
                            220,
                            Math.max(54, SettingsController.subtitleComparisonHistory.length * 56)
                        )
                        visible: SettingsController.subtitleComparisonHistory.length > 0
                        clip: true
                        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

                        ColumnLayout {
                            width: parent.width - 8
                            spacing: 4

                            Repeater {
                                model: SettingsController.subtitleComparisonHistory
                                delegate: Rectangle {
                                    required property var modelData
                                    Layout.fillWidth: true
                                    implicitHeight: Math.max(44, compRowLayout.implicitHeight + 14)
                                    radius: root.tokens.cornerRadiusSmall
                                    color: compRowMouse.containsMouse
                                        ? root.tokens.surfaceHover
                                        : root.tokens.surface
                                    border.width: 1
                                    border.color: root.tokens.border

                                    RowLayout {
                                        id: compRowLayout
                                        anchors.fill: parent
                                        anchors.margins: 8
                                        spacing: 10

                                        ColumnLayout {
                                            Layout.fillWidth: true
                                            Layout.preferredWidth: 1
                                            spacing: 2

                                            UiLabel {
                                                tokens: root.tokens
                                                kind: bodyKind
                                                Layout.fillWidth: true
                                                wrapMode: Text.Wrap
                                                text: String(modelData.original || "")
                                            }
                                            UiLabel {
                                                tokens: root.tokens
                                                kind: noteKind
                                                visible: String(modelData.timestamp || "").length > 0
                                                text: String(modelData.timestamp || "")
                                            }
                                        }

                                        Rectangle {
                                            width: 1
                                            Layout.fillHeight: true
                                            color: root.tokens.border
                                        }

                                        ColumnLayout {
                                            Layout.fillWidth: true
                                            Layout.preferredWidth: 1
                                            spacing: 2

                                            UiLabel {
                                                tokens: root.tokens
                                                kind: bodyKind
                                                Layout.fillWidth: true
                                                wrapMode: Text.Wrap
                                                text: String(modelData.output || "")
                                            }
                                            UiLabel {
                                                tokens: root.tokens
                                                kind: noteKind
                                                visible: String(modelData.language || "").length > 0
                                                text: String(modelData.language || "")
                                            }
                                        }
                                    }

                                    MouseArea {
                                        id: compRowMouse
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: SettingsController.copySubtitleComparisonText(
                                            String(modelData.output || "")
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // 進階／其他地區外掛支援（Vokie / OpenMexia）：預設收合，已連線或點擊展開時顯示。
            ColumnLayout {
                Layout.fillWidth: true
                Layout.topMargin: 12
                spacing: 6
                property bool expanded: SettingsController.voicePluginConnected
                    || SettingsController.openMexiaConnected
                    || String(SettingsController.voicePluginState) === "listening"

                CompactButton {
                    objectName: "toggleExternalAppsSectionButton"
                    tokens: root.tokens
                    flat: true
                    text: parent.expanded
                        ? qsTr("▾ 收起进阶外挂与联动（OpenMexia 米家 / Vokie）")
                        : qsTr("▸ 展开进阶外挂与联动（OpenMexia 米家 / Vokie）")
                    onClicked: parent.expanded = !parent.expanded
                }

                SectionFrame {
                    objectName: "externalAppsSection"
                    visible: parent.expanded
                    tokens: root.tokens
                    Layout.fillWidth: true
                    titleText: qsTr("外部应用程序支持")
                    titleObjectName: "externalAppsSectionTitle"

                    InlineSettingsRow {
                        objectName: "externalAppsRow"
                        tokens: root.tokens
                        titleText: qsTr("语音插件")
                        alwaysShowDescription: SettingsController.voicePluginConnected
                            || SettingsController.openMexiaConnected
                        descriptionText: SettingsController.voicePluginConnected
                            ? qsTr("已接收 %1 个语音模式")
                                .arg(SettingsController.voicePluginModeCount)
                            : SettingsController.openMexiaConnected
                                ? qsTr("已连接 OpenMexia · %1 台设备")
                                    .arg(SettingsController.openMexiaDeviceCount)
                                : String(SettingsController.voicePluginState) === "listening"
                                    ? qsTr("等待 MoteDeck2Vokie 插件连接")
                                    : qsTr("接入第三方语音工具")
                        stateText: (SettingsController.voicePluginConnected
                                || SettingsController.openMexiaConnected)
                            ? qsTr("已连接")
                            : String(SettingsController.voicePluginState) === "listening"
                                ? qsTr("等待连接") : qsTr("未连接")
                        stateColor: (SettingsController.voicePluginConnected
                                || SettingsController.openMexiaConnected)
                            ? tokens.successColor
                            : String(SettingsController.voicePluginState) === "listening"
                                ? tokens.voiceAccent : tokens.textSecondary
                        showDivider: false

                        CompactButton {
                            objectName: "manageExternalAppsButton"
                            tokens: root.tokens
                            text: qsTr("管理插件")
                            enabled: !root.configurationWriteBusy
                            onClicked: externalAppsDialog.open()
                        }
                    }
                }
            }
        }
    }

    // ── 提示氣泡位置微調：覆蓋整個螢幕的遮罩視窗 + 可拖曳的膠囊預覽 ──
    Window {
        id: voiceToastTunerWindow
        objectName: "voiceToastTunerWindow"
        visible: false
        flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        color: "transparent"

        onVisibleChanged: {
            if (visible) {
                requestActivate()
                voiceToastTuner.forceActiveFocus()
            }
        }

        Item {
            id: voiceToastTuner
            objectName: "voiceToastTuner"
            anchors.fill: parent
            focus: true
            // 本次調整的偏移量，點「儲存」後才寫入設定。
            property int draftOffset: 0
            // 已生效的偏移量，用來判斷是否有未儲存的調整。
            property int savedOffset: 0
            readonly property bool dirty: draftOffset !== savedOffset
            // 確認彈出視窗對應的操作：儲存前確認為 "save"，未儲存結束為 "exit"。
            property string pendingAction: ""
            readonly property int maxOffset: SettingsController.voiceCycleToastOffsetMax
            // 膠囊預覽跟隨所選提示氣泡配色（1 = 淺色）。
            readonly property bool lightToast:
                SettingsController.voiceCycleToastThemeIndex === 1

            function open() {
                savedOffset = SettingsController.voiceCycleToastOffset
                draftOffset = savedOffset
                cancelConfirm()
                // 只鋪設定視窗所在螢幕的可用區域，工作列保持可見。
                SettingsController.placeVoiceToastTuner()
                voiceToastTunerWindow.visible = true
            }

            // 點「儲存」先彈確認。
            function requestSave() {
                pendingAction = "save"
                voiceToastTunerConfirmLabel.text = qsTr("保存当前气泡位置？")
                voiceToastTunerConfirm.visible = true
            }

            // 有未儲存的調整時，結束前先彈確認。
            function requestExit() {
                if (!dirty) {
                    closeTuner()
                    return
                }
                pendingAction = "exit"
                voiceToastTunerConfirmLabel.text = qsTr("调整尚未保存，是否保存？")
                voiceToastTunerConfirm.visible = true
            }

            function cancelConfirm() {
                pendingAction = ""
                voiceToastTunerConfirm.visible = false
                voiceToastTuner.forceActiveFocus()
            }

            function saveAndClose() {
                SettingsController.setVoiceCycleToastOffset(draftOffset)
                savedOffset = draftOffset
                closeTuner()
            }

            function closeTuner() {
                pendingAction = ""
                voiceToastTunerConfirm.visible = false
                voiceToastTunerWindow.visible = false
            }

            function applyOffset(value) {
                draftOffset = Math.max(0, Math.min(maxOffset, Math.round(value)))
            }

            Keys.onUpPressed: function(event) {
                applyOffset(draftOffset + 2)
                event.accepted = true
            }
            Keys.onDownPressed: function(event) {
                applyOffset(draftOffset - 2)
                event.accepted = true
            }
            Keys.onEscapePressed: function(event) {
                if (voiceToastTunerConfirm.visible) {
                    cancelConfirm()
                } else {
                    requestExit()
                }
                event.accepted = true
            }

            Rectangle {
                anchors.fill: parent
                color: Qt.rgba(0, 0, 0, 0.45)

                // 擋住遮罩上的點擊，避免誤觸下面的視窗。
                MouseArea {
                    anchors.fill: parent
                    acceptedButtons: Qt.AllButtons
                    onWheel: function(wheel) { wheel.accepted = true }
                }
            }

            Rectangle {
                id: voiceToastTunerBar
                anchors.top: parent.top
                anchors.topMargin: 24
                anchors.horizontalCenter: parent.horizontalCenter
                width: voiceToastTunerBarRow.implicitWidth + 32
                height: 48
                radius: 12
                color: root.tokens.surface
                border.width: 1
                border.color: root.tokens.cardBorder

                RowLayout {
                    id: voiceToastTunerBarRow
                    anchors.centerIn: parent
                    spacing: 12

                    Label {
                        text: qsTr("拖动气泡，或用 ↑ ↓ 微调")
                        color: root.tokens.textSecondary
                        font.family: root.tokens.fontFamily
                        font.pixelSize: root.tokens.fontSizeBody
                    }
                    CompactButton {
                        objectName: "voiceToastTunerResetButton"
                        tokens: root.tokens
                        text: qsTr("恢复默认")
                        onClicked: {
                            voiceToastTuner.applyOffset(0)
                            voiceToastTuner.forceActiveFocus()
                        }
                    }
                    CompactButton {
                        objectName: "voiceToastTunerSaveButton"
                        tokens: root.tokens
                        text: qsTr("保存")
                        onClicked: voiceToastTuner.requestSave()
                    }
                    CompactButton {
                        objectName: "voiceToastTunerExitButton"
                        tokens: root.tokens
                        text: qsTr("退出")
                        onClicked: voiceToastTuner.requestExit()
                    }
                }
            }

            // 儲存、未儲存結束前的確認彈出視窗。
            Rectangle {
                id: voiceToastTunerConfirm
                objectName: "voiceToastTunerConfirm"
                z: 10
                anchors.centerIn: parent
                visible: false
                width: voiceToastTunerConfirmColumn.implicitWidth + 48
                height: voiceToastTunerConfirmColumn.implicitHeight + 40
                radius: 12
                color: root.tokens.surface
                border.width: 1
                border.color: root.tokens.cardBorder

                ColumnLayout {
                    id: voiceToastTunerConfirmColumn
                    anchors.centerIn: parent
                    spacing: 16

                    Label {
                        id: voiceToastTunerConfirmLabel
                        Layout.maximumWidth: 420
                        wrapMode: Text.WordWrap
                        text: ""
                        color: root.tokens.textPrimary
                        font.family: root.tokens.fontFamily
                        font.pixelSize: root.tokens.fontSizeBody
                    }

                    RowLayout {
                        Layout.alignment: Qt.AlignRight
                        spacing: 8

                        CompactButton {
                            objectName: "voiceToastTunerConfirmCancelButton"
                            tokens: root.tokens
                            text: qsTr("取消")
                            onClicked: voiceToastTuner.cancelConfirm()
                        }
                        CompactButton {
                            objectName: "voiceToastTunerConfirmDiscardButton"
                            tokens: root.tokens
                            text: qsTr("放弃修改")
                            visible: voiceToastTuner.pendingAction === "exit"
                            onClicked: voiceToastTuner.closeTuner()
                        }
                        CompactButton {
                            objectName: "voiceToastTunerConfirmSaveButton"
                            tokens: root.tokens
                            text: qsTr("保存")
                            onClicked: voiceToastTuner.saveAndClose()
                        }
                    }
                }
            }

            Rectangle {
                id: voiceToastTunerPreview
                objectName: "voiceToastTunerPreview"
                anchors.horizontalCenter: parent.horizontalCenter
                // 與真實提示氣泡一致：貼着螢幕底部，再按偏移量上移。
                y: voiceToastTuner.height - height - 10 - voiceToastTuner.draftOffset
                width: voiceToastTunerPreviewLabel.implicitWidth + 32
                height: 36
                radius: height / 2
                // 與真實提示氣泡一致：淺色主題用白底深字，深色主題用深底白字。
                color: voiceToastTuner.lightToast ? "#ffffff" : "#121214"
                border.width: 1
                border.color: voiceToastTuner.lightToast ? "#dadade" : "#5c5c62"

                Label {
                    id: voiceToastTunerPreviewLabel
                    anchors.centerIn: parent
                    text: qsTr("语音模式")
                    color: voiceToastTuner.lightToast ? "#141416" : "#ffffff"
                    font.family: root.tokens.fontFamily
                    font.pixelSize: 16
                    font.weight: Font.Normal
                }

                MouseArea {
                    id: voiceToastTunerDragArea
                    anchors.fill: parent
                    cursorShape: Qt.SizeVerCursor
                    property real pressY: 0
                    property int pressOffset: 0

                    function positionInTuner(mouse) {
                        return voiceToastTunerDragArea.mapToItem(
                            voiceToastTuner, mouse.x, mouse.y).y
                    }

                    onPressed: function(mouse) {
                        pressY = positionInTuner(mouse)
                        pressOffset = voiceToastTuner.draftOffset
                        voiceToastTuner.forceActiveFocus()
                    }
                    onPositionChanged: function(mouse) {
                        voiceToastTuner.applyOffset(
                            pressOffset - (positionInTuner(mouse) - pressY))
                    }
                }
            }
        }
    }

    // 麥克風鍵綁了普通動作的提醒膠囊：浮在頁面底部，不參與版面配置、不擠占卡片。
    // 與按鍵頁的操作意見回饋提示氣泡同一水平線（中線距頁面底 16），5 秒自動收起。
    Rectangle {
        id: voiceMicBlockedBubble
        objectName: "voiceMicBlockedBubble"
        property bool dismissed: false
        anchors.horizontalCenter: parent.horizontalCenter
        y: root.height - 16 - height / 2
        z: 20
        width: Math.min(parent.width - 40, voiceMicBlockedLabel.implicitWidth + 22)
        height: 26
        radius: height / 2
        visible: SettingsController.voiceMicBlockedReason !== "" && !dismissed
        color: root.tokens.surface
        border.width: 1
        border.color: root.tokens.errorColor

        onVisibleChanged: {
            if (visible) {
                dismissed = false
                voiceMicBlockedDismissTimer.restart()
            }
        }

        UiLabel {
            id: voiceMicBlockedLabel
            objectName: "voiceMicBlockedWarning"
            anchors.centerIn: parent
            tokens: root.tokens
            kind: noteKind
            width: Math.min(implicitWidth, 520)
            // 與其它頁面的提示膠囊一致：行高 1 + 垂直居中，膠囊內上下留白相同
            lineHeight: 1
            verticalAlignment: Text.AlignVCenter
            // 提示氣泡是短提示，不帶句尾句號
            text: qsTr("话筒键当前绑定了普通动作，按住说话时声音会被忽略。请到「按键」页把话筒键的动作改回语音键。").replace(/。+$/, "")
            color: root.tokens.errorColor
            elide: Text.ElideRight
            maximumLineCount: 1
        }

        Timer {
            id: voiceMicBlockedDismissTimer
            interval: 5000
            onTriggered: voiceMicBlockedBubble.dismissed = true
        }
    }
}
