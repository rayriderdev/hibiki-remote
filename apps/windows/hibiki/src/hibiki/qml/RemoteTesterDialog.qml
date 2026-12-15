// 通用遙控器測試與自訂對照視窗：掃描任意已配對 BLE/HID 遙控器、
// 探測 GATT 服務與 ATVV 語音通道、即時擷取按鍵指紋並建立自訂按鍵 Mapping。
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import HibikiSettings 1.0

SettingsDialog {
    id: root
    objectName: "remoteTesterDialog"
    title: qsTr("遥控器测试与自定义对照")
    titleNote: qsTr("扫描已配对蓝牙与 HID 遥控器，实时探测按键与 ATVV 语音通道，并建立自定义映射")
    preferredWidth: 740
    closeButtonObjectName: "remoteTesterCloseButton"
    standardButtons: Dialog.NoButton

    property string selectedBleRef: ""
    property bool includeKeyboardCapture: false

    readonly property var actionOptions: [
        { kind: "arrow_up", label: "↑ 上方向鍵" },
        { kind: "arrow_down", label: "↓ 下方向鍵" },
        { kind: "arrow_left", label: "← 左方向鍵" },
        { kind: "arrow_right", label: "→ 右方向鍵" },
        { kind: "return", label: "Enter 確認" },
        { kind: "escape", label: "Esc 返回" },
        { kind: "delete_backward", label: "Backspace 刪除" },
        { kind: "show_desktop", label: "顯示桌面 (Win+D)" },
        { kind: "system_volume_up", label: "音量 +" },
        { kind: "system_volume_down", label: "音量 -" },
        { kind: "system_volume_mute", label: "靜音切換" },
        { kind: "play_pause", label: "播放 / 暫停" },
        { kind: "app_switcher", label: "切換視窗 (Alt+Tab)" },
        { kind: "mouse_left_click", label: "滑鼠左鍵" },
        { kind: "mouse_right_click", label: "滑鼠右鍵" },
        { kind: "key_combo", label: "自訂快捷鍵（填下方）" }
    ]

    onOpened: {
        SettingsController.scanCustomRemoteBleDevices()
    }
    onClosed: {
        SettingsController.stopCustomRemoteTester()
    }

    contentItem: Flickable {
        id: testerScroll
        implicitWidth: 700
        implicitHeight: 540
        contentWidth: width
        contentHeight: bodyCol.implicitHeight + 16
        clip: true
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

        ColumnLayout {
            id: bodyCol
            width: testerScroll.width - 12
            spacing: 12

            // 1. BLE 裝置掃描 & GATT / ATVV 語音探測
            SectionFrame {
                Layout.fillWidth: true
                tokens: root.tokens

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        UiLabel {
                            tokens: root.tokens
                            text: "1. BLE 裝置掃描與 GATT / ATVV 語音探測"
                            font.pixelSize: root.tokens.fontSizeBody
                            Layout.fillWidth: true
                        }

                        CompactButton {
                            tokens: root.tokens
                            text: SettingsController.customRemoteScanBusy ? "掃描中…" : "重新掃描"
                            enabled: !SettingsController.customRemoteScanBusy
                            onClicked: SettingsController.scanCustomRemoteBleDevices()
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        ComboBox {
                            id: bleDeviceCombo
                            Layout.fillWidth: true
                            model: SettingsController.customRemoteBleDevices
                            textRole: "name"
                            font.family: root.tokens.fontFamily
                            font.pixelSize: root.tokens.fontSizeSmall
                            displayText: {
                                const list = SettingsController.customRemoteBleDevices
                                if (!list || list.length === 0)
                                    return "尚未找到已配對 BLE 裝置"
                                const idx = currentIndex >= 0 && currentIndex < list.length ? currentIndex : 0
                                const item = list[idx]
                                return String(item.name || "") + (item.connected ? "（已連線）" : "（未連線）")
                            }
                            onCurrentIndexChanged: {
                                const list = SettingsController.customRemoteBleDevices
                                if (list && currentIndex >= 0 && currentIndex < list.length)
                                    root.selectedBleRef = String(list[currentIndex].ref || "")
                                else
                                    root.selectedBleRef = ""
                            }
                            onModelChanged: {
                                const list = SettingsController.customRemoteBleDevices
                                if (!list || list.length === 0) {
                                    root.selectedBleRef = ""
                                    return
                                }
                                const idx = currentIndex >= 0 && currentIndex < list.length ? currentIndex : 0
                                root.selectedBleRef = String(list[idx].ref || "")
                            }
                            onCountChanged: {
                                const list = SettingsController.customRemoteBleDevices
                                if (!list || list.length === 0) {
                                    root.selectedBleRef = ""
                                    return
                                }
                                const idx = currentIndex >= 0 && currentIndex < list.length ? currentIndex : 0
                                root.selectedBleRef = String(list[idx].ref || "")
                            }
                        }

                        CompactButton {
                            tokens: root.tokens
                            text: SettingsController.customRemoteProbeBusy ? "探測中…" : "探測 GATT"
                            enabled: root.selectedBleRef !== "" && !SettingsController.customRemoteProbeBusy
                            onClicked: SettingsController.probeCustomRemoteGatt(root.selectedBleRef)
                        }

                        CompactButton {
                            tokens: root.tokens
                            highlighted: SettingsController.customRemoteVoiceProbeRunning
                            text: SettingsController.customRemoteVoiceProbeRunning ? "停止 GATT 監聽" : "監聽 GATT 語音/封包"
                            enabled: root.selectedBleRef !== ""
                            onClicked: SettingsController.toggleCustomRemoteVoiceProbe(root.selectedBleRef)
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        visible: SettingsController.customRemoteVoiceProbeRunning
                        spacing: 6

                        CompactButton {
                            tokens: root.tokens
                            text: "ATVV CAPS"
                            onClicked: SettingsController.sendCustomRemoteVoiceHex("0a0100000203")
                        }
                        CompactButton {
                            tokens: root.tokens
                            text: "MIC_OPEN(0C 00)"
                            onClicked: SettingsController.sendCustomRemoteVoiceHex("0c00")
                        }
                        CompactButton {
                            tokens: root.tokens
                            text: "Capture(0C 01)"
                            onClicked: SettingsController.sendCustomRemoteVoiceHex("0c01")
                        }
                        CompactButton {
                            tokens: root.tokens
                            text: "MIC_CLOSE(0D 00)"
                            onClicked: SettingsController.sendCustomRemoteVoiceHex("0d00")
                        }
                        CompactTextField {
                            id: customHexField
                            tokens: root.tokens
                            Layout.fillWidth: true
                            placeholderText: "自訂 Hex（如 0a0100000200）"
                        }
                        CompactButton {
                            tokens: root.tokens
                            text: "送出"
                            enabled: customHexField.text.trim().length > 0
                            onClicked: SettingsController.sendCustomRemoteVoiceHex(customHexField.text.trim())
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        visible: SettingsController.customRemoteGattSummary.length > 0
                        implicitHeight: Math.min(130, gattText.implicitHeight + 16)
                        radius: 8
                        color: root.tokens.surfaceMuted
                        border.width: 1
                        border.color: root.tokens.border

                        Flickable {
                            anchors.fill: parent
                            anchors.margins: 8
                            contentWidth: width
                            contentHeight: gattText.implicitHeight
                            clip: true
                            TextEdit {
                                id: gattText
                                width: parent.width
                                readOnly: true
                                selectByMouse: true
                                wrapMode: TextEdit.Wrap
                                text: SettingsController.customRemoteGattSummary
                                color: root.tokens.textPrimary
                                font.family: "Consolas"
                                font.pixelSize: 12
                            }
                        }
                    }
                }
            }

            // 2. 即時按鍵擷取與學習綁定
            SectionFrame {
                Layout.fillWidth: true
                tokens: root.tokens

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        UiLabel {
                            tokens: root.tokens
                            text: "2. 即時按鍵偵測與學習（HID / Consumer / Keyboard）"
                            font.pixelSize: root.tokens.fontSizeBody
                            Layout.fillWidth: true
                        }

                        CheckBox {
                            text: "含鍵盤鍵碼"
                            checked: root.includeKeyboardCapture
                            enabled: !SettingsController.customRemoteKeyMonitorRunning
                            font.family: root.tokens.fontFamily
                            font.pixelSize: root.tokens.fontSizeSmall
                            onToggled: root.includeKeyboardCapture = checked
                        }

                        CompactButton {
                            tokens: root.tokens
                            highlighted: SettingsController.customRemoteKeyMonitorRunning
                            text: SettingsController.customRemoteKeyMonitorRunning ? "停止監聽" : "開始按鍵監聽"
                            onClicked: SettingsController.toggleCustomRemoteKeyMonitor(root.includeKeyboardCapture)
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 42
                        radius: 8
                        color: root.tokens.surfaceMuted
                        border.width: 1
                        border.color: root.tokens.border

                        UiLabel {
                            anchors.fill: parent
                            anchors.margins: 8
                            tokens: root.tokens
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                            text: {
                                const ev = SettingsController.customRemoteLastEvent
                                if (!ev || !ev.fingerprint)
                                    return "尚未擷取到按鍵：請點擊「開始按鍵監聽」後按遙控器任意鍵"
                                return "最近擷取：" + String(ev.fingerprint)
                                    + "  |  Hex=" + String(ev.raw_hex || "")
                                    + " (" + String(ev.report_length || 0) + "B)"
                                    + "  |  硬體=" + String(ev.vid_pid_rev || "—")
                            }
                            font.family: "Consolas"
                            font.pixelSize: 12
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        CompactTextField {
                            id: btnLabelField
                            tokens: root.tokens
                            Layout.preferredWidth: 130
                            placeholderText: "按鍵名稱（如：首頁）"
                        }

                        ComboBox {
                            id: actionKindCombo
                            Layout.preferredWidth: 185
                            model: root.actionOptions
                            textRole: "label"
                            font.family: root.tokens.fontFamily
                            font.pixelSize: root.tokens.fontSizeSmall
                        }

                        CompactTextField {
                            id: customHotkeyField
                            tokens: root.tokens
                            Layout.fillWidth: true
                            visible: root.actionOptions[actionKindCombo.currentIndex].kind === "key_combo"
                            placeholderText: "輸入快捷鍵，例如 ctrl+c 或 win+d"
                        }

                        CompactButton {
                            tokens: root.tokens
                            highlighted: true
                            text: "加入對照"
                            enabled: !!(SettingsController.customRemoteLastEvent
                                && SettingsController.customRemoteLastEvent.fingerprint)
                            onClicked: {
                                const ev = SettingsController.customRemoteLastEvent
                                const opt = root.actionOptions[actionKindCombo.currentIndex]
                                SettingsController.saveCustomRemoteButton(
                                    SettingsController.customRemoteActiveProfileId,
                                    String(ev.fingerprint || ""),
                                    btnLabelField.text.trim() || String(ev.fingerprint || ""),
                                    opt.kind,
                                    customHotkeyField.text.trim(),
                                    Number(ev.report_length || 0)
                                )
                                btnLabelField.text = ""
                            }
                        }
                    }
                }
            }

            // 3. 自訂遙控器設定檔與背景 Mapping 開關
            SectionFrame {
                Layout.fillWidth: true
                tokens: root.tokens

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 8

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        UiLabel {
                            tokens: root.tokens
                            text: "3. 自訂遙控器設定檔與背景 Mapping"
                            font.pixelSize: root.tokens.fontSizeBody
                            Layout.fillWidth: true
                        }

                        UiLabel {
                            tokens: root.tokens
                            text: "啟用背景 Mapping"
                            font.pixelSize: root.tokens.fontSizeSmall
                        }

                        CompactSwitch {
                            tokens: root.tokens
                            checked: SettingsController.customRemoteMappingEnabled
                            enabled: SettingsController.customRemoteProfiles.length > 0
                            onToggled: SettingsController.setCustomRemoteMappingEnabled(checked)
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8

                        CompactTextField {
                            id: profileNameField
                            tokens: root.tokens
                            Layout.fillWidth: true
                            placeholderText: "新遙控器名稱（例如：副廠 G9N9N / Fire TV 控）"
                        }

                        CompactButton {
                            tokens: root.tokens
                            text: "+ 建立設定檔"
                            onClicked: {
                                const ev = SettingsController.customRemoteLastEvent || {}
                                SettingsController.saveCustomRemoteProfile(
                                    "",
                                    profileNameField.text.trim() || "自訂遙控器",
                                    String(ev.vid_pid_rev || "")
                                )
                                profileNameField.text = ""
                            }
                        }

                        CompactButton {
                            tokens: root.tokens
                            text: "複製 Rust JSON"
                            enabled: SettingsController.customRemoteProfiles.length > 0
                            onClicked: SettingsController.exportCustomRemoteRustJson()
                        }
                    }

                    // 已學習按鍵清單
                    Repeater {
                        model: SettingsController.customRemoteActiveButtons
                        delegate: Rectangle {
                            Layout.fillWidth: true
                            implicitHeight: 34
                            radius: 6
                            color: root.tokens.surfaceMuted
                            border.width: 1
                            border.color: root.tokens.border

                            RowLayout {
                                anchors.fill: parent
                                anchors.leftMargin: 8
                                anchors.rightMargin: 8
                                spacing: 8

                                UiLabel {
                                    tokens: root.tokens
                                    text: String(modelData.label || "")
                                    Layout.preferredWidth: 110
                                    elide: Text.ElideRight
                                }
                                UiLabel {
                                    tokens: root.tokens
                                    text: String(modelData.fingerprint || "")
                                    font.family: "Consolas"
                                    font.pixelSize: 11
                                    color: root.tokens.textSecondary
                                    Layout.fillWidth: true
                                    elide: Text.ElideRight
                                }
                                UiLabel {
                                    tokens: root.tokens
                                    text: "→ " + String((modelData.action && modelData.action.kind) || "disabled")
                                    font.pixelSize: root.tokens.fontSizeSmall
                                    color: root.tokens.voiceAccent
                                }
                                CompactButton {
                                    tokens: root.tokens
                                    flat: true
                                    text: "移除"
                                    onClicked: SettingsController.removeCustomRemoteButton(
                                        SettingsController.customRemoteActiveProfileId,
                                        String(modelData.fingerprint || "")
                                    )
                                }
                            }
                        }
                    }
                }
            }

            // 4. 即時探測日誌
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 110
                radius: 8
                color: root.tokens.surfaceMuted
                border.width: 1
                border.color: root.tokens.border

                Flickable {
                    anchors.fill: parent
                    anchors.margins: 8
                    contentWidth: width
                    contentHeight: probeLogText.implicitHeight
                    clip: true
                    TextEdit {
                        id: probeLogText
                        width: parent.width
                        readOnly: true
                        selectByMouse: true
                        wrapMode: TextEdit.Wrap
                        text: SettingsController.customRemoteProbeLogText
                        color: root.tokens.textSecondary
                        font.family: "Consolas"
                        font.pixelSize: 11
                    }
                }
            }
        }
    }
}
