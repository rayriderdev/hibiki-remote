import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import HibikiSettings 1.0

// 首次啟動引導頁：依序檢查並完成第一次使用前的必備設定，含 Gemini / Groq API 金鑰申請教學。
Item {
    id: root
    objectName: "firstRunPage"

    property var tokens
    property var backTabTarget: null
    property var tabTarget: null
    readonly property var firstFocusItem: firstRunBluetoothButton
    readonly property var lastFocusItem: firstRunOpenButtonsButton

    signal openDeviceRequested()
    signal openButtonsRequested()
    signal openVoiceRequested()

    readonly property bool stepRemoteReady: SettingsController.bridgeConnected
    readonly property bool stepServiceReady: SettingsController.bridgeRunning
        && SettingsController.buttonReceiverUsable
    readonly property bool stepVoiceEngineReady: SettingsController.cloudAsrReady
        || SettingsController.asrModelReady
    readonly property bool stepVoiceKeyReady: SettingsController.cloudAsrVoiceKeyCreated
        || SettingsController.localAsrVoiceKeyCreated
    readonly property int completedCount:
        1
        + (stepRemoteReady ? 1 : 0)
        + (stepServiceReady ? 1 : 0)
        + (stepVoiceEngineReady ? 1 : 0)
        + (stepVoiceKeyReady ? 1 : 0)

    property int apiGuideTab: SettingsController.cloudAsrProvider === "groq" ? 1 : 0

    ScrollView {
        id: firstRunScroll
        anchors.fill: parent
        clip: true
        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

        ColumnLayout {
            width: Math.min(firstRunScroll.availableWidth, root.tokens.pageMaxWidth)
            spacing: 14

            // ── 頁面標題與進度徽章 ──
            RowLayout {
                Layout.fillWidth: true
                spacing: 12

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    UiLabel {
                        objectName: "firstRunPageTitle"
                        tokens: root.tokens
                        kind: pageTitleKind
                        font.pixelSize: root.tokens.fontSizePageTitle
                        font.family: root.tokens.fontFamilyDisplay
                        font.weight: Font.Normal
                        text: qsTr("首次启动")
                        HoverHandler { id: firstRunTitleHover }
                    }

                    InfoBubbleBadge {
                        objectName: "firstRunPageSubtitleBubble"
                        tokens: root.tokens
                        text: qsTr("依序完成以下必要设定，即可使用蓝牙遥控器操控电脑与 AI 语音打字")
                        externalHovered: firstRunTitleHover.hovered
                        Layout.alignment: Qt.AlignVCenter
                    }

                    Item { Layout.fillWidth: true }
                }

                Rectangle {
                    radius: 12
                    color: root.completedCount >= 5 ? root.tokens.successSoft : root.tokens.accentSoft
                    border.width: 1
                    border.color: root.completedCount >= 5 ? root.tokens.successColor : root.tokens.accentLine
                    implicitWidth: progressBadgeLabel.implicitWidth + 22
                    implicitHeight: 30

                    UiLabel {
                        id: progressBadgeLabel
                        objectName: "firstRunProgressBadge"
                        anchors.centerIn: parent
                        tokens: root.tokens
                        kind: bodyKind
                        font.weight: Font.Normal
                        color: root.completedCount >= 5 ? root.tokens.successText : root.tokens.accent
                        text: qsTr("已完成 %1 / 5 项").arg(root.completedCount)
                    }
                }
            }

            // ── 步驟 1：語言與外觀 ──
            SectionFrame {
                objectName: "firstRunStep1Section"
                tokens: root.tokens
                Layout.fillWidth: true
                titleText: qsTr("步骤 1 · 界面语言与外观")

                InlineSettingsRow {
                    tokens: root.tokens
                    titleText: qsTr("语言")
                    descriptionText: qsTr("切换界面语言（繁體中文／简体中文／English／日本語）")
                    showDivider: true

                    ChipGroup {
                        objectName: "firstRunLanguageChips"
                        tokens: root.tokens
                        model: ["繁體中文", "简体中文", "English", "日本語"]
                        currentIndex: SettingsController.uiLanguageIndex
                        onActivated: function(index) {
                            SettingsController.setUiLanguageIndex(index)
                        }
                    }
                }

                InlineSettingsRow {
                    tokens: root.tokens
                    titleText: qsTr("界面主题")
                    descriptionText: qsTr("外观")
                    showDivider: false

                    ChipGroup {
                        objectName: "firstRunThemeChips"
                        tokens: root.tokens
                        model: [qsTr("跟随系统"), qsTr("浅色"), qsTr("深色")]
                        currentIndex: root.tokens.themeMode
                        onActivated: function(index) {
                            root.tokens.setThemeMode(index)
                        }
                    }
                }
            }

            // ── 步驟 2：藍牙配對與選擇遙控器 ──
            SectionFrame {
                objectName: "firstRunStep2Section"
                tokens: root.tokens
                Layout.fillWidth: true
                titleText: qsTr("步骤 2 · 配对并选择蓝牙遥控器")

                InlineSettingsRow {
                    tokens: root.tokens
                    titleText: qsTr("遥控器连接状态")
                    descriptionText: qsTr("请先在 Windows 蓝牙设置中配对 Google TV G9N9N 或小米遥控器 2 / 2 Pro，再选择设备")
                    stateText: root.stepRemoteReady ? qsTr("已连接") : qsTr("待设置")
                    stateColor: root.stepRemoteReady ? root.tokens.successColor : root.tokens.voiceAccent
                    showDivider: false

                    RowLayout {
                        spacing: 6

                        CompactButton {
                            id: firstRunBluetoothButton
                            objectName: "firstRunBluetoothButton"
                            tokens: root.tokens
                            flat: true
                            trailingIcon: "external"
                            text: qsTr("蓝牙设置")
                            onClicked: SettingsController.openBluetoothSettings()
                        }

                        CompactButton {
                            objectName: "firstRunGoDeviceButton"
                            tokens: root.tokens
                            text: qsTr("选择设备")
                            onClicked: root.openDeviceRequested()
                        }
                    }
                }
            }

            // ── 步驟 3：啟動背景服務與權限提醒 ──
            SectionFrame {
                objectName: "firstRunStep3Section"
                tokens: root.tokens
                Layout.fillWidth: true
                titleText: qsTr("步骤 3 · 启动遥控器服务")

                InlineSettingsRow {
                    tokens: root.tokens
                    titleText: qsTr("遥控器服务")
                    descriptionText: qsTr("请以普通用户权限启动本程序（勿使用管理员身份，以免影响蓝牙连接）")
                    stateText: root.stepServiceReady
                        ? qsTr("已就绪")
                        : (SettingsController.bridgeRunning ? qsTr("连接中") : qsTr("待启动服务"))
                    stateColor: root.stepServiceReady
                        ? root.tokens.successColor
                        : (SettingsController.bridgeRunning ? root.tokens.voiceAccent : root.tokens.errorColor)
                    showDivider: true

                    CompactButton {
                        objectName: "firstRunServiceButton"
                        tokens: root.tokens
                        text: SettingsController.bridgeRunning ? qsTr("重新连接") : qsTr("启动服务")
                        enabled: !SettingsController.bridgeLaunchBusy && !SettingsController.configurationReadOnly
                        onClicked: SettingsController.bridgeRunning
                            ? SettingsController.reconnectBridge()
                            : SettingsController.launchBridge()
                    }
                }

                InlineSettingsRow {
                    tokens: root.tokens
                    titleText: qsTr("启动程序时自动运行服务")
                    descriptionText: qsTr("下次打开程序自动连接遥控器，无需手动启动")
                    showDivider: false

                    CompactSwitch {
                        id: firstRunAutoStartBridgeSwitch
                        objectName: "firstRunAutoStartBridgeSwitch"
                        tokens: root.tokens
                        Binding {
                            target: firstRunAutoStartBridgeSwitch
                            property: "checked"
                            value: SettingsController.launchBridgeOnAppStart
                            restoreMode: Binding.RestoreNone
                        }
                        onToggled: SettingsController.setLaunchBridgeOnAppStart(checked)
                    }
                }
            }

            // ── 步驟 4：AI 語音打字與免費 API Key 申請教學 ──
            SectionFrame {
                objectName: "firstRunStep4Section"
                tokens: root.tokens
                Layout.fillWidth: true
                titleText: qsTr("步骤 4 · 设置云端 AI 语音打字（Gemini / Groq）")

                InlineSettingsRow {
                    tokens: root.tokens
                    titleText: qsTr("输出语言")
                    descriptionText: qsTr("支持跨语言翻译：说中文可输出英文/日文，说日文可输出中文/英文")
                    showDivider: true

                    ChipGroup {
                        objectName: "firstRunOutputLanguageChips"
                        tokens: root.tokens
                        model: ["繁體中文", "简体中文", "English", "日本語", qsTr("原文")]
                        currentIndex: SettingsController.asrOutputScriptIndex
                        onActivated: function(index) {
                            SettingsController.setAsrOutputScriptIndex(index)
                        }
                    }
                }

                InlineSettingsRow {
                    tokens: root.tokens
                    titleText: qsTr("云端 AI 语音打字")
                    descriptionText: qsTr("密钥仅加密保存于本机，支持 Gemini 与 Groq 免费额度")
                    stateText: SettingsController.cloudAsrReady ? qsTr("已就绪") : qsTr("未设置")
                    stateColor: SettingsController.cloudAsrReady ? root.tokens.successColor : root.tokens.voiceAccent
                    showDivider: false

                    ChipGroup {
                        objectName: "firstRunCloudProviderChips"
                        tokens: root.tokens
                        model: ["Gemini", "Groq", "OpenAI", qsTr("自定义")]
                        currentIndex: SettingsController.cloudAsrProviderIndex
                        onActivated: function(index) {
                            SettingsController.setCloudAsrProviderIndex(index)
                            if (index === 0 || index === 1)
                                root.apiGuideTab = index
                        }
                    }
                }

                // 快速輸入並儲存 API 金鑰
                RowLayout {
                    Layout.fillWidth: true
                    spacing: root.tokens.spacingSmall

                    CompactTextField {
                        id: firstRunApiKeyField
                        objectName: "firstRunApiKeyField"
                        tokens: root.tokens
                        Layout.fillWidth: true
                        echoMode: TextInput.Password
                        placeholderText: SettingsController.cloudAsrKeyConfigured
                            ? qsTr("已保存 API 密钥（输入新密钥可覆盖）")
                            : qsTr("贴上 Gemini（AIza...）或 Groq（gsk_...）API 密钥")
                    }

                    CompactButton {
                        objectName: "firstRunSaveApiKeyButton"
                        tokens: root.tokens
                        compactMinimumWidth: root.tokens.buttonWidth4Chars
                        text: qsTr("保存")
                        enabled: firstRunApiKeyField.text.trim().length > 0
                        onClicked: {
                            if (SettingsController.saveCloudAsrApiKey(firstRunApiKeyField.text))
                                firstRunApiKeyField.text = ""
                        }
                    }
                }

                // Google Gemini / Groq 免費 API Key 申請步驟教學卡
                Rectangle {
                    objectName: "firstRunApiGuideCard"
                    Layout.fillWidth: true
                    Layout.topMargin: 6
                    radius: root.tokens.cornerRadiusControl
                    color: root.tokens.surfaceMuted
                    border.width: 1
                    border.color: root.tokens.border
                    implicitHeight: apiGuideCol.implicitHeight + 24

                    ColumnLayout {
                        id: apiGuideCol
                        anchors.fill: parent
                        anchors.margins: 12
                        spacing: 10

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            UiLabel {
                                tokens: root.tokens
                                kind: bodyKind
                                font.weight: Font.Normal
                                text: qsTr("免费 API 密钥申请教学")
                            }

                            Item { Layout.fillWidth: true }

                            ChipGroup {
                                objectName: "firstRunApiGuideTabs"
                                tokens: root.tokens
                                model: ["Google Gemini", "Groq"]
                                currentIndex: root.apiGuideTab
                                onActivated: function(index) {
                                    root.apiGuideTab = index
                                }
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            visible: root.apiGuideTab === 0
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
                                    objectName: "firstRunOpenGeminiButton"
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
                            visible: root.apiGuideTab === 1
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
                                    objectName: "firstRunOpenGroqButton"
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

            // ── 步驟 5：建立語音鍵與客製化按鍵 ──
            SectionFrame {
                objectName: "firstRunStep5Section"
                tokens: root.tokens
                Layout.fillWidth: true
                titleText: qsTr("步骤 5 · 建立语音键与常用按键")

                InlineSettingsRow {
                    tokens: root.tokens
                    titleText: qsTr("一键绑定云端 AI 语音键")
                    descriptionText: qsTr("按住遥控器语音键说话，松手即直接打字；也可在「按键」页绑定「语种输出切换」或「语音修改上一句」")
                    stateText: root.stepVoiceKeyReady ? qsTr("已就绪") : qsTr("待设置")
                    stateColor: root.stepVoiceKeyReady ? root.tokens.successColor : root.tokens.voiceAccent
                    showDivider: false

                    RowLayout {
                        spacing: 6

                        CompactButton {
                            objectName: "firstRunCreateCloudVoiceKeyButton"
                            tokens: root.tokens
                            text: SettingsController.cloudAsrVoiceKeyCreated
                                ? qsTr("已建立云端 AI 语音键")
                                : qsTr("+ 建立云端 AI 语音键")
                            enabled: !SettingsController.cloudAsrVoiceKeyCreated
                                && !SettingsController.configurationReadOnly
                            onClicked: SettingsController.createCloudAsrVoiceKey()
                        }

                        CompactButton {
                            id: firstRunOpenButtonsButton
                            objectName: "firstRunOpenButtonsButton"
                            tokens: root.tokens
                            flat: true
                            text: qsTr("前往按键设置")
                            onClicked: root.openButtonsRequested()
                        }
                    }
                }
            }
        }
    }
}
