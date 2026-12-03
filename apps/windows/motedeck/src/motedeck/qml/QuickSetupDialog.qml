// 「快速設定」：預設優先顯示台灣常用語音打字方案（離線繁中、雲端 AI、Windows Win+H、Wispr Flow），
// 大陸生態工具（OpenMexia 米家、Vokie、微信輸入法、豆包輸入法、Chatterfly）收折於進階區塊。
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

import MoteDeckSettings 1.0

SettingsDialog {
    id: root
    objectName: "quickSetupDialog"
    title: qsTr("快速配置")
    titleNote: qsTr("选择要接入的语音应用，按步骤完成配置。")
    preferredWidth: 560
    standardButtons: Dialog.NoButton

    readonly property int iconSize: 28
    readonly property int iconGap: 10
    readonly property int stepTextIndent: iconSize + iconGap

    // 預設收合進階／其他地區工具，讓台灣使用者打開介面時一眼看到最常用的項目。
    property bool showAdvancedTargets: false

    // 1. 本機離線語音打字（免虛擬音效卡・自動轉台灣繁體慣用語）
    function localAsrSteps() {
        const modelReady = SettingsController.asrModelReady
        const modelBusy = SettingsController.asrModelBusy
        const keyCreated = SettingsController.localAsrVoiceKeyCreated
        return [
            {
                text: modelReady
                    ? qsTr("语音识别模型已下载")
                    : modelBusy
                        ? qsTr("正在下载语音识别模型…")
                        : qsTr("点击下载 Breeze-ASR-26 语音模型（约 1.56GB）"),
                done: modelReady,
                action: "installAsrModel"
            },
            {
                text: keyCreated
                    ? qsTr("已创建「离线繁体语音」键（免虚拟声卡，自动转台湾繁体）")
                    : qsTr("点击创建离线繁体语音打字键，并绑定到遥控器麦克风键"),
                done: keyCreated,
                action: "createLocalAsrVoiceKey"
            }
        ]
    }

    // 2. 雲端 AI 語音打字（Gemini / Groq / OpenAI・免虛擬音效卡）
    function cloudAsrSteps() {
        const apiReady = SettingsController.cloudAsrReady
        const keyCreated = SettingsController.cloudAsrVoiceKeyCreated
        return [
            {
                text: apiReady
                    ? qsTr("云端语音 API 已就绪（点击可修改供应商或密钥）")
                    : qsTr("点击设置 Gemini / Groq / OpenAI API 密钥"),
                done: apiReady,
                action: "configureCloudAsr"
            },
            {
                text: keyCreated
                    ? qsTr("已创建「云端 AI 繁体语音」键（免虚拟声卡，精准转台湾繁体）")
                    : qsTr("点击创建云端 AI 繁体语音打字键，并绑定到遥控器麦克风键"),
                done: keyCreated,
                action: "createCloudAsrVoiceKey"
            }
        ]
    }

    // 3. Windows 內建語音輸入（Win+H，自動開啟切換模式）
    function windowsVoiceTypingSteps() {
        const hotkeyText = SettingsController.windowsVoiceTypingHotkeyText
        const cableReady = SettingsController.vbCableInstalled
        return [
            {
                text: cableReady
                    ? qsTr("虚拟声卡（VB-CABLE）已安装")
                    : qsTr("点击安装虚拟声卡（若改用电脑麦克风可跳过）"),
                done: cableReady,
                action: "installVbCable"
            },
            {
                text: hotkeyText
                    ? qsTr("Windows 语音输入键已创建（%1，切换模式）").arg(hotkeyText)
                    : qsTr("点击一键创建 Windows 语音输入键（Win+H，自动启用切换模式）"),
                done: hotkeyText !== "",
                action: "createWindowsVoiceTypingKey"
            },
            {
                text: qsTr("在 Windows 声音设置将默认输入设备设为 CABLE Output（按住遥控器语音键说话，松手自动结束）"),
                done: false,
                manual: hotkeyText !== ""
            }
        ]
    }

    // 4. Wispr Flow（台灣常用繁中語音工具）
    function wisprFlowSteps() {
        const hotkeyText = SettingsController.wisprFlowVoiceKeyHotkeyText
        return [
            {
                text: SettingsController.wisprFlowInstalled
                    ? qsTr("检测 Wispr Flow 是否已安装")
                    : qsTr("点击访问官网下载安装软件"),
                done: SettingsController.wisprFlowInstalled,
                action: "openWisprFlowWebsite"
            },
            {
                text: hotkeyText
                    ? qsTr("Wispr Flow 语音键已创建（%1）").arg(hotkeyText)
                    : qsTr("点击创建 Wispr Flow 语音键，并按下它在 Wispr Flow 里的快捷键"),
                done: hotkeyText !== "",
                action: "wisprFlowVoiceKey"
            },
            {
                text: qsTr("在 Wispr Flow 里将麦克风设为 CABLE Output，并确认快捷键一致"),
                done: false,
                manual: SettingsController.wisprFlowInstalled && hotkeyText !== ""
            }
        ]
    }

    // -- 以下收折於進階／其他地區工具 ------------------------------------

    // 微信輸入法
    function wetypeSteps() {
        const hotkeyText = SettingsController.wetypeVoiceKeyHotkeyText
        return [
            {
                text: SettingsController.wetypeInstalled
                    ? qsTr("检测微信输入法是否已安装")
                    : qsTr("点击访问官网下载安装软件"),
                done: SettingsController.wetypeInstalled,
                action: "openWetypeWebsite"
            },
            {
                text: hotkeyText
                    ? qsTr("微信输入法语音键已创建（%1）").arg(hotkeyText)
                    : qsTr("点击创建微信输入法语音键，并按下微信输入法的语音快捷键"),
                done: hotkeyText !== "",
                action: "wetypeVoiceKey"
            },
            {
                text: qsTr("去微信输入法里开启“快捷键全局生效”，并取消勾选“启动语音输入”，仅保留“按住说话”，并把麦克风设置为 CABLE Output，注意快捷键要和刚才设置的快捷键一致"),
                done: false,
                manual: SettingsController.wetypeInstalled && hotkeyText !== ""
            }
        ]
    }

    // 豆包輸入法
    function doubaoSteps() {
        const hotkeyText = SettingsController.doubaoVoiceKeyHotkeyText
        const driverReady = SettingsController.inputDriverInstalled
        return [
            {
                text: SettingsController.doubaoInstalled
                    ? qsTr("检测豆包输入法是否已安装")
                    : qsTr("点击访问官网下载安装软件"),
                done: SettingsController.doubaoInstalled,
                action: "openDoubaoWebsite"
            },
            {
                text: driverReady
                    ? qsTr("驱动级按键注入已安装")
                    : qsTr("点击安装驱动"),
                done: driverReady,
                action: "installInputDriver"
            },
            {
                text: hotkeyText
                    ? qsTr("豆包输入法语音键已创建（%1）").arg(hotkeyText)
                    : qsTr("点击创建豆包输入法语音键，并按下豆包输入法的语音快捷键"),
                done: hotkeyText !== "",
                action: "doubaoVoiceKey"
            },
            {
                text: qsTr("去豆包输入法里禁用免按模式（在免按模式快捷键里点错叉），开启全局唤起语音，并把麦克风设置为 CABLE Output，注意快捷键要和刚才设置的快捷键一致"),
                done: false,
                manual: SettingsController.doubaoInstalled && driverReady
                    && hotkeyText !== ""
            }
        ]
    }

    // Chatterfly
    function chatterflySteps() {
        const labels = [qsTr("语音输入"), qsTr("指令模式"), qsTr("翻译")]
        const hotkeyTexts = SettingsController.chatterflyVoiceKeyHotkeyTexts
        const driverReady = SettingsController.inputDriverInstalled
        const steps = [
            {
                text: SettingsController.chatterflyInstalled
                    ? qsTr("检测 Chatterfly 是否已安装")
                    : qsTr("点击访问官网下载安装软件"),
                done: SettingsController.chatterflyInstalled,
                action: "openChatterflyWebsite"
            },
            {
                text: driverReady
                    ? qsTr("驱动级按键注入已安装")
                    : qsTr("点击安装驱动"),
                done: driverReady,
                action: "installInputDriver"
            }
        ]
        for (let i = 0; i < labels.length; ++i) {
            const hotkeyText = hotkeyTexts[i] || ""
            steps.push({
                text: hotkeyText
                    ? qsTr("%1语音键已创建（%2）").arg("Chatterfly" + labels[i]).arg(hotkeyText)
                    : qsTr("点击创建 %1 语音键，并按下它在 Chatterfly 里的语音快捷键").arg("Chatterfly" + labels[i]),
                done: hotkeyText !== "",
                action: "chatterflyVoiceKey",
                actionIndex: i
            })
        }
        steps.push({
            text: qsTr("去Chatterfly里开启快捷键全局可用，并把麦克风设置为 CABLE Output，注意快捷键要和刚才设置的快捷键一致"),
            done: false,
            manual: SettingsController.chatterflyInstalled && driverReady
                && hotkeyTexts.length === 3
                && hotkeyTexts[0] !== "" && hotkeyTexts[1] !== "" && hotkeyTexts[2] !== ""
        })
        return steps
    }

    // OpenMexia
    function openmexiaSteps() {
        const installed = SettingsController.openMexiaInstalled
        const modelReady = SettingsController.asrModelReady
        const modelBusy = SettingsController.asrModelBusy
        const connected = SettingsController.openMexiaConnected
        return [
            {
                text: installed
                    ? qsTr("OpenMexia 已安装")
                    : qsTr("点击访问官网下载安装软件"),
                done: installed,
                action: "openOpenMexiaWebsite"
            },
            {
                text: modelReady
                    ? qsTr("语音识别模型已下载")
                    : modelBusy
                        ? qsTr("正在下载语音识别模型…")
                        : qsTr("点击下载 Breeze-ASR-26 语音模型（约 1.56GB）"),
                done: modelReady,
                action: "installAsrModel"
            },
            {
                text: connected
                    ? qsTr("OpenMexia 已连接")
                    : qsTr("点击开启连接"),
                done: connected,
                action: "connectOpenMexia"
            }
        ]
    }

    property bool vokiePluginDownloaded: false

    function vokieSteps() {
        const installed = SettingsController.vokieInstalled
        const downloaded = root.vokiePluginDownloaded
        const connected = SettingsController.voicePluginConnected
        return [
            {
                text: installed
                    ? qsTr("Vokie 已安装")
                    : qsTr("点击访问官网下载安装软件"),
                done: installed,
                action: "openVokieWebsite"
            },
            {
                text: qsTr("点击下载插件（最新版 MoteDeck2Vokie）"),
                done: false,
                manual: true,
                action: "downloadVokiePlugin"
            },
            {
                text: qsTr("解压缩插件并放在不包含中文的目录，打开 Vokie，点击“账户与设置 > 设备实验室 > 添加更多设备 > 选择插件文件夹”，在文件浏览器中选择刚才的插件文件夹导入插件"),
                done: false,
                manual: installed && downloaded
            },
            {
                text: connected
                    ? qsTr("Vokie 已连接")
                    : qsTr("点击开启连接"),
                done: connected,
                action: "connectVokie"
            }
        ]
    }

    // 預設顯示台灣常用方案
    property var primaryTargets: [
        {
            id: "local_asr",
            name: qsTr("离线繁体语音打字（免虚拟声卡・推荐）"),
            glyph: "mic",
            steps: localAsrSteps()
        },
        {
            id: "cloud_asr",
            name: qsTr("云端 AI 语音打字（Gemini / Groq / OpenAI）"),
            glyph: "sparkle",
            steps: cloudAsrSteps()
        },
        {
            id: "windows_dictation",
            name: qsTr("Windows 内建语音输入（Win+H）"),
            glyph: "keyboard",
            steps: windowsVoiceTypingSteps()
        },
        {
            id: "wispr_flow",
            name: qsTr("Wispr Flow"),
            glyph: "mic",
            steps: wisprFlowSteps()
        }
    ]

    // 進階／其他地區工具（預設收合）
    property var advancedTargets: [
        {
            id: "openmexia",
            name: qsTr("OpenMexia（米家控制）"),
            mark: Qt.resolvedUrl(root.tokens.darkMode ? "assets/openmexia-mark-dark.png" : "assets/openmexia-mark.svg"),
            markInset: 5,
            steps: openmexiaSteps()
        },
        {
            id: "vokie",
            name: qsTr("Vokie"),
            mark: Qt.resolvedUrl(root.tokens.darkMode ? "assets/vokie-mark-dark.png" : "assets/vokie-mark.svg"),
            markInset: 5,
            steps: vokieSteps()
        },
        {
            id: "wetype",
            name: qsTr("微信输入法"),
            mark: Qt.resolvedUrl(root.tokens.darkMode ? "assets/wetype-dark.png" : "assets/wetype.png"),
            steps: wetypeSteps()
        },
        {
            id: "doubao",
            name: qsTr("豆包输入法"),
            mark: Qt.resolvedUrl(root.tokens.darkMode ? "assets/doubao-dark.png" : "assets/doubao.png"),
            markBackground: root.tokens.darkMode ? "#FFFFFF" : "#141414",
            steps: doubaoSteps()
        },
        {
            id: "chatterfly",
            name: qsTr("Chatterfly"),
            mark: Qt.resolvedUrl(root.tokens.darkMode ? "assets/chatterfly-dark.png" : "assets/chatterfly.png"),
            steps: chatterflySteps()
        }
    ]

    // 相容屬性：依展開狀態回傳目前顯示清單
    property var setupTargets: showAdvancedTargets
        ? primaryTargets.concat(advancedTargets)
        : primaryTargets

    property string expandedId: ""

    function toggleRow(rowId) {
        expandedId = expandedId === rowId ? "" : rowId
    }

    function totalStepCount(steps) {
        let total = 0
        for (let i = 0; i < steps.length; ++i) {
            if (!steps[i].manual)
                total += 1
        }
        return total
    }

    function completedCount(steps) {
        let done = 0
        for (let i = 0; i < steps.length; ++i) {
            if (steps[i].done && !steps[i].manual)
                done += 1
        }
        return done
    }

    function startWetypeVoiceKey() { wetypeRecorder.openRecorder() }
    function startDoubaoVoiceKey() { doubaoRecorder.openRecorder() }
    function startWisprFlowVoiceKey() { wisprFlowRecorder.openRecorder() }

    property int chatterflyVoiceKeyIndex: 0
    function startChatterflyVoiceKey(index) {
        chatterflyVoiceKeyIndex = index
        chatterflyRecorder.openRecorder()
    }

    function installInputDriver() { driverInstallConfirmDialog.open() }
    property string driverInstallMessage: ""

    onOpened: {
        expandedId = ""
        showAdvancedTargets = false
        SettingsController.refreshQuickSetup()
    }

    ShortcutRecorderDialog {
        id: wisprFlowRecorder
        objectName: "wisprFlowVoiceKeyRecorder"
        tokens: root.tokens
        onChordAccepted: function(chord) {
            SettingsController.createWisprFlowVoiceKey(chord)
        }
    }

    ShortcutRecorderDialog {
        id: wetypeRecorder
        objectName: "wetypeVoiceKeyRecorder"
        tokens: root.tokens
        onChordAccepted: function(chord) {
            SettingsController.createWetypeVoiceKey(chord)
        }
    }

    ShortcutRecorderDialog {
        id: doubaoRecorder
        objectName: "doubaoVoiceKeyRecorder"
        tokens: root.tokens
        onChordAccepted: function(chord) {
            SettingsController.createDoubaoVoiceKey(chord)
        }
    }

    ShortcutRecorderDialog {
        id: chatterflyRecorder
        objectName: "chatterflyVoiceKeyRecorder"
        tokens: root.tokens
        onChordAccepted: function(chord) {
            SettingsController.createChatterflyVoiceKey(root.chatterflyVoiceKeyIndex, chord)
        }
    }

    // 雲端 AI 語音 API 快速設定視窗
    SettingsDialog {
        id: cloudAsrSetupDialog
        objectName: "cloudAsrSetupDialog"
        tokens: root.tokens
        preferredWidth: 460
        modal: true
        anchors.centerIn: parent
        title: qsTr("云端 AI 语音打字设置")
        titleNote: qsTr("API 密钥仅加密保存于本机，不上传到任何第三方服务器。")
        standardButtons: Dialog.Ok | Dialog.Cancel

        onAboutToShow: {
            cloudApiKeyField.text = ""
            cloudModelField.text = SettingsController.cloudAsrModel
            cloudEndpointField.text = SettingsController.cloudAsrEndpoint
        }
        onAccepted: {
            SettingsController.setCloudAsrModel(cloudModelField.text)
            SettingsController.setCloudAsrEndpoint(cloudEndpointField.text)
            if (cloudApiKeyField.text.trim().length > 0)
                SettingsController.saveCloudAsrApiKey(cloudApiKeyField.text)
        }

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingMedium

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                UiLabel {
                    tokens: root.tokens
                    kind: bodyKind
                    text: qsTr("语音识别服务")
                }
                ChipGroup {
                    objectName: "quickCloudProviderChips"
                    tokens: root.tokens
                    model: ["Gemini", "Groq", "OpenAI", qsTr("自定义")]
                    currentIndex: SettingsController.cloudAsrProviderIndex
                    onActivated: function(index) {
                        SettingsController.setCloudAsrProviderIndex(index)
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                UiLabel {
                    tokens: root.tokens
                    kind: bodyKind
                    text: qsTr("API 密钥")
                }
                CompactTextField {
                    id: cloudApiKeyField
                    objectName: "quickCloudApiKeyField"
                    tokens: root.tokens
                    Layout.fillWidth: true
                    echoMode: TextInput.Password
                    placeholderText: SettingsController.cloudAsrKeyConfigured
                        ? qsTr("已保存密钥（留空保持不变，输入新值可覆盖）")
                        : qsTr("输入 API 密钥")
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                UiLabel {
                    tokens: root.tokens
                    kind: bodyKind
                    text: qsTr("模型名称（可选）")
                }
                CompactTextField {
                    id: cloudModelField
                    objectName: "quickCloudModelField"
                    tokens: root.tokens
                    Layout.fillWidth: true
                    placeholderText: qsTr("默认：%1").arg(SettingsController.cloudAsrDefaultModel)
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 6
                visible: SettingsController.cloudAsrProvider === "custom"
                UiLabel {
                    tokens: root.tokens
                    kind: bodyKind
                    text: qsTr("自定义 API 地址")
                }
                CompactTextField {
                    id: cloudEndpointField
                    objectName: "quickCloudEndpointField"
                    tokens: root.tokens
                    Layout.fillWidth: true
                    placeholderText: "https://example.com/v1/audio/transcriptions"
                }
            }
        }
    }

    SettingsDialog {
        id: driverInstallConfirmDialog
        tokens: root.tokens
        preferredWidth: 340 + root.tokens.dialogPadding * 2
        objectName: "quickSetupDriverInstallDialog"
        title: qsTr("安装驱动？")
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Ok | Dialog.Cancel
        onAccepted: {
            const result = SettingsController.installWinUHidDriver()
            root.driverInstallMessage = result.message
            SettingsController.refreshQuickSetup()
            driverInstallResultDialog.open()
        }

        UiLabel {
            tokens: root.tokens
            kind: bodyKind
            width: 340
            wrapMode: Text.WordWrap
            text: qsTr("安装需要管理员权限，软件只会启动随包附带的安装脚本，绝不会静默安装。确定现在安装吗？")
        }
    }

    SettingsDialog {
        id: driverInstallResultDialog
        tokens: root.tokens
        preferredWidth: 340 + root.tokens.dialogPadding * 2
        objectName: "quickSetupDriverInstallResultDialog"
        title: qsTr("安装结果")
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Ok

        UiLabel {
            tokens: root.tokens
            kind: bodyKind
            width: 340
            wrapMode: Text.WordWrap
            text: qsTr(root.driverInstallMessage)
        }
    }

    function executeStepAction(step) {
        const action = step.action
        if (action === "installAsrModel")
            SettingsController.installAsrModel()
        else if (action === "createLocalAsrVoiceKey")
            SettingsController.createLocalAsrVoiceKey()
        else if (action === "configureCloudAsr")
            cloudAsrSetupDialog.open()
        else if (action === "createCloudAsrVoiceKey")
            SettingsController.createCloudAsrVoiceKey()
        else if (action === "installVbCable")
            DiagnosticsController.launchVbCableSetup()
        else if (action === "createWindowsVoiceTypingKey")
            SettingsController.createWindowsVoiceTypingKey()
        else if (action === "openWisprFlowWebsite")
            SettingsController.openWisprFlowWebsite()
        else if (action === "wisprFlowVoiceKey")
            root.startWisprFlowVoiceKey()
        else if (action === "wetypeVoiceKey")
            root.startWetypeVoiceKey()
        else if (action === "doubaoVoiceKey")
            root.startDoubaoVoiceKey()
        else if (action === "chatterflyVoiceKey")
            root.startChatterflyVoiceKey(step.actionIndex)
        else if (action === "installInputDriver")
            root.installInputDriver()
        else if (action === "openOpenMexiaWebsite")
            SettingsController.openOpenMexiaWebsite()
        else if (action === "openWetypeWebsite")
            SettingsController.openWetypeWebsite()
        else if (action === "openDoubaoWebsite")
            SettingsController.openDoubaoWebsite()
        else if (action === "openChatterflyWebsite")
            SettingsController.openChatterflyWebsite()
        else if (action === "connectOpenMexia")
            SettingsController.connectOpenMexia()
        else if (action === "openVokieWebsite")
            SettingsController.openVokieWebsite()
        else if (action === "downloadVokiePlugin") {
            if (SettingsController.openVokiePluginDownload())
                root.vokiePluginDownloaded = true
        }
        else if (action === "connectVokie")
            SettingsController.connectVoicePlugin()
    }

    component SetupTargetCard: Rectangle {
        id: setupRow
        property var targetData
        property int rowIndex: 0
        readonly property bool expanded: root.expandedId === String(targetData.id || "")

        objectName: "quickSetupRow_" + rowIndex
        Layout.fillWidth: true
        implicitHeight: setupRowHeader.height
            + (setupRow.expanded ? setupTimeline.implicitHeight : 0)
        radius: root.tokens.cornerRadiusControl
        color: !setupRow.expanded && setupRowHover.hovered
            ? root.tokens.surfaceMuted : root.tokens.surface
        border.width: root.tokens.hairlineWidth
        border.color: setupRow.expanded
            ? root.tokens.borderStrong : root.tokens.cardBorder
        clip: true

        HoverHandler { id: setupRowHover }

        Behavior on implicitHeight {
            NumberAnimation { duration: 140; easing.type: Easing.OutCubic }
        }

        Item {
            id: setupRowHeader
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            height: 52

            Rectangle {
                id: setupRowIcon
                anchors.left: parent.left
                anchors.leftMargin: root.tokens.spacingMedium
                anchors.verticalCenter: parent.verticalCenter
                width: root.iconSize
                height: root.iconSize
                radius: root.tokens.cornerRadiusSmall
                color: setupRow.targetData.markBackground || (root.tokens.darkMode ? "#EBEBEB" : "#141414")
                clip: true

                Image {
                    anchors.fill: parent
                    anchors.margins: setupRow.targetData.markInset || 0
                    visible: !!setupRow.targetData.mark
                    source: setupRow.targetData.mark || ""
                    sourceSize.width: root.iconSize * 2
                    sourceSize.height: root.iconSize * 2
                    smooth: true
                    fillMode: Image.PreserveAspectFit
                }

                SvgIcon {
                    anchors.centerIn: parent
                    visible: !setupRow.targetData.mark
                    name: setupRow.targetData.glyph || "mic"
                    size: 16
                    color: root.tokens.darkMode ? "#141414" : "#FFFFFF"
                }
            }

            Column {
                id: setupRowLabels
                anchors.left: setupRowIcon.right
                anchors.leftMargin: root.iconGap
                anchors.right: parent.right
                anchors.rightMargin: root.tokens.spacingMedium
                anchors.verticalCenter: parent.verticalCenter
                spacing: 2

                UiLabel {
                    objectName: "quickSetupRowName_" + setupRow.rowIndex
                    width: parent.width
                    tokens: root.tokens
                    kind: bodyKind
                    text: setupRow.targetData.name
                    elide: Text.ElideRight
                }
                UiLabel {
                    width: parent.width
                    tokens: root.tokens
                    kind: noteKind
                    text: qsTr("%1/%2 步")
                        .arg(root.completedCount(setupRow.targetData.steps))
                        .arg(root.totalStepCount(setupRow.targetData.steps))
                }
            }

            MouseArea {
                objectName: "quickSetupRowToggle_" + setupRow.rowIndex
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                Accessible.name: setupRow.targetData.name
                onClicked: root.toggleRow(String(setupRow.targetData.id || ""))
            }
        }

        Item {
            id: setupTimeline
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: setupRowHeader.bottom
            anchors.leftMargin: root.tokens.spacingMedium
            anchors.rightMargin: root.tokens.spacingMedium
            implicitHeight: setupSteps.implicitHeight + root.tokens.spacingMedium

            Column {
                id: setupSteps
                width: parent.width

                Repeater {
                    model: setupRow.targetData.steps

                    delegate: Item {
                        id: setupStep
                        required property var modelData
                        required property int index
                        readonly property bool last:
                            index === setupRow.targetData.steps.length - 1
                        readonly property bool manualPending:
                            !!modelData.manual && !modelData.done
                        readonly property bool alwaysClickable:
                            modelData.action === "configureCloudAsr"
                            || modelData.action === "wisprFlowVoiceKey"
                            || modelData.action === "wetypeVoiceKey"
                            || modelData.action === "doubaoVoiceKey"
                            || modelData.action === "chatterflyVoiceKey"
                        readonly property bool actionPending:
                            !!modelData.action && !modelData.done

                        width: setupSteps.width
                        height: Math.max(34, setupStepText.implicitHeight + 12)

                        HoverHandler { id: setupStepHover }

                        Rectangle {
                            anchors.fill: parent
                            radius: root.tokens.cornerRadiusSmall
                            color: setupStepHover.hovered
                                ? root.tokens.hover : "transparent"
                        }

                        Rectangle {
                            x: 14 - width / 2
                            y: 0
                            width: root.tokens.hairlineWidth
                            height: setupStep.index > 0 ? setupStep.height / 2 - 8 : 0
                            visible: setupStep.index > 0
                            color: root.tokens.border
                        }
                        Rectangle {
                            x: 14 - width / 2
                            y: setupStep.height / 2 + 8
                            width: root.tokens.hairlineWidth
                            height: setupStep.last ? 0 : setupStep.height / 2 - 8
                            visible: !setupStep.last
                            color: root.tokens.border
                        }

                        Rectangle {
                            x: 6
                            anchors.verticalCenter: parent.verticalCenter
                            width: 16
                            height: 16
                            radius: width / 2
                            color: setupStep.modelData.done || setupStep.manualPending
                                ? root.tokens.accent : "transparent"
                            border.width: root.tokens.hairlineWidth
                            border.color: setupStep.modelData.done || setupStep.manualPending
                                ? root.tokens.accent : root.tokens.borderStrong

                            SvgIcon {
                                anchors.centerIn: parent
                                visible: setupStep.modelData.done
                                name: "check"
                                size: 10
                                color: root.tokens.accentText
                            }

                            Text {
                                anchors.centerIn: parent
                                visible: setupStep.manualPending
                                text: "!"
                                font.pixelSize: 11
                                font.bold: true
                                color: root.tokens.accentText
                            }
                        }

                        UiLabel {
                            id: setupStepText
                            anchors.left: parent.left
                            anchors.leftMargin: root.stepTextIndent
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            tokens: root.tokens
                            kind: bodyKind
                            text: setupStep.modelData.text
                            wrapMode: Text.WordWrap
                            color: setupStep.modelData.done
                                ? root.tokens.textTertiary : root.tokens.textPrimary
                        }

                        MouseArea {
                            anchors.fill: parent
                            visible: setupStep.alwaysClickable || setupStep.actionPending
                            enabled: visible
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.executeStepAction(setupStep.modelData)
                        }
                    }
                }
            }
        }
    }

    contentItem: ColumnLayout {
        spacing: 0

        ScrollView {
            id: setupScroll
            objectName: "quickSetupList"
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(setupList.implicitHeight, 420)
            clip: true
            contentWidth: availableWidth
            ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            ScrollBar.vertical.policy: ScrollBar.AsNeeded

            ColumnLayout {
                id: setupList
                width: setupScroll.availableWidth
                spacing: root.tokens.spacingSmall

                Repeater {
                    model: root.primaryTargets
                    delegate: SetupTargetCard {
                        required property var modelData
                        required property int index
                        targetData: modelData
                        rowIndex: index
                    }
                }

                // 進階／其他地區工具收折列（預設收合）
                Rectangle {
                    objectName: "quickSetupAdvancedToggle"
                    Layout.fillWidth: true
                    Layout.topMargin: 4
                    implicitHeight: 36
                    radius: root.tokens.cornerRadiusSmall
                    color: advancedToggleHover.hovered
                        ? root.tokens.surfaceMuted : "transparent"

                    HoverHandler { id: advancedToggleHover }

                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 8
                        anchors.rightMargin: 8
                        spacing: 6

                        UiLabel {
                            tokens: root.tokens
                            kind: noteKind
                            text: root.showAdvancedTargets
                                ? qsTr("▾ 隐藏进阶／其他地区工具（米家、Vokie、微信、豆包、Chatterfly）")
                                : qsTr("▸ 展开进阶／其他地区工具（米家、Vokie、微信、豆包、Chatterfly）")
                            Layout.fillWidth: true
                            elide: Text.ElideRight
                        }
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.showAdvancedTargets = !root.showAdvancedTargets
                    }
                }

                Repeater {
                    model: root.showAdvancedTargets ? root.advancedTargets : []
                    delegate: SetupTargetCard {
                        required property var modelData
                        required property int index
                        targetData: modelData
                        rowIndex: root.primaryTargets.length + index
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.topMargin: root.tokens.spacingMedium
            Layout.preferredHeight: root.tokens.hairlineWidth
            color: root.tokens.border
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: root.tokens.spacingMedium
            visible: !SettingsController.vbCableInstalled
            spacing: root.tokens.spacingMedium

            UiLabel {
                tokens: root.tokens
                kind: bodyKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("未检测到虚拟声卡（VB-CABLE）。若只使用「离线繁体语音」或「云端 AI 语音打字」则免安装；使用 Windows Win+H 或第三方语音软件时需安装并重启电脑。")
            }

            CompactButton {
                tokens: root.tokens
                text: qsTr("安装虚拟声卡")
                onClicked: DiagnosticsController.launchVbCableSetup()
            }
        }

        UiLabel {
            Layout.fillWidth: true
            Layout.topMargin: SettingsController.vbCableInstalled
                ? root.tokens.spacingMedium : root.tokens.spacingSmall
            tokens: root.tokens
            kind: noteKind
            wrapMode: Text.WordWrap
            text: qsTr("所有语音键均可在「语音 > 语音键配置」中统一管理，支持删除、重命名、重映射、更换麦克风以及调整顺序。修改后立即生效，无需重新创建，也不影响其他已配置的按键。")
        }
    }
}
