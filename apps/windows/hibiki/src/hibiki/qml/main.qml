import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes
import Qt.labs.platform as Platform
import HibikiSettings 1.0

ApplicationWindow {
    id: window
    title: SettingsController.applicationPresentationLabel
    width: 880
    height: 660
    minimumWidth: 880
    minimumHeight: 660
    // 固定尺寸視窗：不允許拖曳調整大小，也不允許最大化。
    maximumWidth: 880
    maximumHeight: 660
    visible: true
    color: tokens.background

    // 無邊框視窗：標題區由 QML 繪製，拖曳交給系統（startSystemMove），
    // 原生邊框與圓角由 window_chrome_windows.py 處理。
    readonly property int titleBarHeight: tokens.titleBarHeight
    readonly property bool darkMode: tokens.darkMode
    property Tokens tokens: Tokens {}

    property bool initialDiagnosticsStarted: false
    property string applicationExitError: ""
    property string lifecycleErrorTitle: qsTr("操作未完成")
    property int pendingPageIndex: -1
    property bool pendingExitPrompt: false
    property bool pendingExitAutoSave: false
    property bool applicationExitInProgress: false

    // 最小化 / 隱藏到系統匣（含關閉到系統匣）：持續偵測自動結束。
    onVisibilityChanged: {
        if (visibility === Window.Minimized || !visible) {
            if (SettingsController.keyDetectionActive)
                SettingsController.stopKeyDetection()
        }
    }

    // 按鍵頁拖曳匯入的中間態：暗罩和提示卡分兩層，
    // 卡片不跟着遮罩一起變透明，文字才清楚。
    readonly property bool mappingImportDragActive: mappingImportDropArea.containsDrag
    readonly property string mappingImportTargetName:
        buttonsPageLoader.item ? (buttonsPageLoader.item.mappingBundleTargetName || "") : ""

    function restoreWindow() {
        // 隱藏到系統匣或最小化後都要能重新顯示
        if (!window.visible || window.visibility === Window.Minimized)
            window.showNormal()
        window.raise()
        window.requestActivate()
        SettingsController.refreshBridgeState()
    }

    function buttonsPage() {
        return buttonsPageLoader.status === Loader.Ready
            ? buttonsPageLoader.item : null
    }

    function voicePage() {
        return voicePageLoader.status === Loader.Ready
            ? voicePageLoader.item : null
    }

    function firstRunPage() {
        return firstRunPageLoader.status === Loader.Ready
            ? firstRunPageLoader.item : null
    }

    function currentPageItem() {
        if (tabBar.currentIndex === 0)
            return devicePage
        if (tabBar.currentIndex === 1)
            return buttonsPage()
        if (tabBar.currentIndex === 2)
            return voicePage()
        return firstRunPage()
    }

    function currentPageFirstFocusItem() {
        const page = currentPageItem()
        return page ? page.firstFocusItem : null
    }

    function currentPageLastFocusItem() {
        const page = currentPageItem()
        return page ? page.lastFocusItem : null
    }

    function hasPendingMappingDraft() {
        const page = buttonsPage()
        return page ? page.hasPendingEditorDraft : false
    }

    function settleInputUiAfterStop() {
        const mappingPage = buttonsPage()
        if (mappingPage)
            mappingPage.settleInputUiAfterStop()
        const voice = voicePage()
        if (voice)
            voice.settleInputUiAfterStop()
    }

    function showLifecycleError(title, message) {
        restoreWindow()
        lifecycleErrorTitle = title
        applicationExitError = message
        exitFailedDialog.open()
    }

    function requestPage(index) {
        if (index < 0 || index > 3 || index === tabBar.currentIndex
                || SettingsController.settingsSaveBusy
                || unsavedExitDialog.exitCommitInProgress
                || window.applicationExitInProgress)
            return
        pendingExitPrompt = false
        pendingExitAutoSave = false
        if (SettingsController.inputCaptureInUse) {
            pendingPageIndex = index
            if (!SettingsController.stopInputCapture()) {
                pendingPageIndex = -1
                showLifecycleError(
                    qsTr("无法切换页面"),
                    qsTr("无法停止正在进行的按键录入或检测。"))
            }
            return
        }
        settleInputUiAfterStop()
        pendingPageIndex = -1
        // 離開按鍵頁前先把編輯面板直接藏起來（不改頁面版面配置），
        // 這樣切頁那一幀不會看到面板跟着滑出去。
        const currentPage = buttonsPage()
        if (currentPage && tabBar.currentIndex === 1 && index !== 1)
            currentPage.hideEditorForPageSwitch()
        tabBar.currentIndex = index
    }

    function openUnsavedExitPrompt() {
        settleInputUiAfterStop()
        pendingExitPrompt = false
        pendingExitAutoSave = false
        unsavedExitDialog.saveAttempted = false
        unsavedExitDialog.open()
    }

    function requestWindowHide() {
        SettingsController.prepareForWindowHide()
    }

    function beginApplicationExit() {
        window.applicationExitInProgress = true
        window.hide()
        SettingsController.requestApplicationExit()
    }

    function requestFullExit() {
        if (unsavedExitDialog.exitCommitInProgress
                || window.applicationExitInProgress)
            return
        if (SettingsController.settingsSaveBusy) {
            window.beginApplicationExit()
            return
        }
        const pendingDraft = hasPendingMappingDraft()
        const autoSaveBeforeExit =
            SettingsController.canAutoSaveMappingBeforeExit() && !pendingDraft
        if (SettingsController.settingsDirty || pendingDraft) {
            restoreWindow()
            pendingPageIndex = -1
            if (SettingsController.inputCaptureInUse) {
                pendingExitPrompt = !autoSaveBeforeExit
                pendingExitAutoSave = autoSaveBeforeExit
                if (!SettingsController.stopInputCapture()) {
                    pendingExitPrompt = false
                    pendingExitAutoSave = false
                    SettingsController.cancelPendingMaintenanceExit()
                    showLifecycleError(
                        qsTr("无法准备退出"),
                        qsTr("无法停止正在进行的按键录入或检测。"))
                }
            } else if (autoSaveBeforeExit) {
                saveAndExit()
            } else {
                openUnsavedExitPrompt()
            }
            return
        }
        window.beginApplicationExit()
    }

    function saveAndExit() {
        const page = buttonsPage()
        if (page && !page.commitPendingEditorDraft())
            return
        unsavedExitDialog.saveAttempted = true
        unsavedExitDialog.exitCommitInProgress = true
        window.applicationExitInProgress = true
        window.hide()
        SettingsController.saveSettingsAndExit()
    }

    function discardAndExit() {
        const page = buttonsPage()
        if (page)
            page.discardPendingEditorDraft()
        unsavedExitDialog.exitCommitInProgress = true
        unsavedExitDialog.close()
        window.beginApplicationExit()
    }

    Component.onCompleted: {
        if (SettingsController.startHidden)
            window.hide()
        SettingsController.startBridgeOnApplicationStart()
        startupUpdateTimer.start()
    }

    Timer {
        id: startupUpdateTimer
        objectName: "startupUpdateTimer"
        interval: 5000
        repeat: false
        onTriggered: SettingsController.checkForApplicationUpdateOnStartup()
    }

    onClosing: function(close) {
        if (SettingsController.applicationExitConfirmed) {
            close.accepted = true
            return
        }
        close.accepted = false
        if (SettingsController.closeBehavior === "quit") {
            window.requestFullExit()
        } else {
            window.requestWindowHide()
        }
    }

    Connections {
        target: SettingsController
        function onWindowRestoreRequested() { window.restoreWindow() }
        function onMaintenanceExitRequested() { window.requestFullExit() }
        function onApplicationExitReady() { Qt.quit() }
        function onApplicationExitFailed(message) {
            window.applicationExitInProgress = false
            unsavedExitDialog.exitCommitInProgress = false
            if (unsavedExitDialog.visible)
                unsavedExitDialog.close()
            window.restoreWindow()
            window.lifecycleErrorTitle = qsTr("无法完全退出")
            window.applicationExitError = message
            exitFailedDialog.open()
        }
        function onSaveSettingsAndExitFinished(saved) {
            if (!saved) {
                window.applicationExitInProgress = false
                unsavedExitDialog.exitCommitInProgress = false
                unsavedExitDialog.saveAttempted = true
                window.restoreWindow()
                if (!unsavedExitDialog.visible)
                    unsavedExitDialog.open()
            }
        }
        function onInputCleanupReady() {
            window.settleInputUiAfterStop()
            if (window.pendingExitPrompt) {
                window.openUnsavedExitPrompt()
                return
            }
            if (window.pendingExitAutoSave) {
                window.pendingExitAutoSave = false
                window.saveAndExit()
                return
            }
            if (window.pendingPageIndex >= 0) {
                const index = window.pendingPageIndex
                window.pendingPageIndex = -1
                tabBar.currentIndex = index
            }
        }
        function onInputCleanupFailed(message) {
            const exiting = window.pendingExitPrompt || window.pendingExitAutoSave
            window.pendingExitPrompt = false
            window.pendingExitAutoSave = false
            window.pendingPageIndex = -1
            if (exiting)
                SettingsController.cancelPendingMaintenanceExit()
            window.showLifecycleError(
                exiting ? qsTr("无法准备退出") : qsTr("无法切换页面"),
                message)
        }
        function onWindowHideReady() {
            window.settleInputUiAfterStop()
            window.hide()
        }
        function onWindowHideFailed(message) {
            window.restoreWindow()
            window.lifecycleErrorTitle = qsTr("无法隐藏窗口")
            window.applicationExitError = message
            exitFailedDialog.open()
        }
        function onApplicationUpdateDialogRequested() {
            const returnFocus = window.activeFocusItem
            window.restoreWindow()
            applicationUpdateDialog.returnFocusItem = returnFocus
            applicationUpdateDialog.open()
        }
        function onApplicationUpdateNotificationRequested(message) {
            systemTrayIcon.showMessage(SettingsController.applicationDisplayName,
                message, Platform.SystemTrayIcon.Information)
        }
    }

    // 檔案拖到視窗任意位置都接住，交給按鍵頁處理（僅按鍵頁啟用）。
    DropArea {
        id: mappingImportDropArea
        objectName: "mappingImportDropArea"
        anchors.fill: parent
        enabled: tabBar.currentIndex === 1
            && buttonsPageLoader.item !== null
            && !SettingsController.configurationReadOnly
        onDropped: function(drop) {
            if (buttonsPageLoader.item)
                buttonsPageLoader.item.handleImportDrop(drop)
        }
    }

    // 拖檔案進按鍵頁時的整窗遮罩：鋪滿視窗，和彈出視窗那種壓暗一致。
    // 必須掛在 Overlay 層並壓到所有彈層之上：按鍵頁的編輯抽屜本身也是彈層，
    // 留在普通內容層會被它蓋住，拖曳提示就露不出來。
    Rectangle {
        id: mappingImportScrim
        objectName: "mappingImportScrim"
        parent: Overlay.overlay
        anchors.fill: parent
        z: 1000001
        visible: opacity > 0
        color: "#000000"
        opacity: window.mappingImportDragActive ? 0.42 : 0
        Behavior on opacity {
            NumberAnimation { duration: 140; easing.type: Easing.OutCubic }
        }
    }

    // 提示卡單獨一層，不繼承遮罩的不透明度，保證文字清楚。
    Rectangle {
        id: mappingImportHint
        objectName: "mappingImportHint"
        parent: Overlay.overlay
        anchors.centerIn: parent
        z: 1000002
        width: Math.min(Math.max(360, mappingImportHintColumn.implicitWidth + 48),
                        parent.width - 48)
        implicitHeight: mappingImportHintColumn.implicitHeight + 40
        radius: window.tokens.cornerRadiusCard
        color: window.tokens.surface
        border.width: window.tokens.hairlineWidth
        border.color: window.tokens.borderStrong
        visible: opacity > 0
        opacity: window.mappingImportDragActive ? 1 : 0
        // 輕輕彈一下，給"要接住檔案"的意見回饋，不做整體放大。
        scale: window.mappingImportDragActive ? 1 : 0.95
        Behavior on opacity {
            NumberAnimation { duration: 140; easing.type: Easing.OutCubic }
        }
        Behavior on scale {
            NumberAnimation {
                duration: 180
                easing.type: Easing.OutBack
                easing.overshoot: 1.3
            }
        }

        ColumnLayout {
            id: mappingImportHintColumn
            anchors.centerIn: parent
            width: Math.min(implicitWidth, parent.width - 48)
            spacing: window.tokens.spacingTiny

            UiLabel {
                objectName: "mappingImportHintTitle"
                tokens: window.tokens
                kind: sectionTitleKind
                Layout.alignment: Qt.AlignHCenter
                color: window.tokens.textPrimary
                text: qsTr("松手导入按键配置")
            }
            UiLabel {
                objectName: "mappingImportHintNote"
                tokens: window.tokens
                kind: bodyKind
                Layout.alignment: Qt.AlignHCenter
                wrapMode: Text.NoWrap
                color: window.tokens.textSecondary
                text: qsTr("将覆盖「%1」当前的按键映射")
                    .arg(window.mappingImportTargetName)
            }
        }
    }

    SettingsDialog {
        id: applicationUpdateDialog
        tokens: window.tokens
        objectName: "applicationUpdateDialog"
        property var returnFocusItem: null
        anchors.centerIn: parent
        modal: true
        popupType: Popup.Item
        title: SettingsController.applicationUpdateState === "available"
            ? qsTr("发现新版本")
            : SettingsController.applicationUpdateState === "downloading"
                ? qsTr("正在下载更新")
                : SettingsController.applicationUpdateState === "downloaded"
                    ? qsTr("更新包已下载")
                    : SettingsController.applicationUpdateState === "download_error"
                        ? qsTr("下载更新失败")
                    : SettingsController.applicationUpdateState === "local_newer"
                        ? qsTr("当前版本较新")
                        : SettingsController.applicationUpdateState === "current"
                            ? qsTr("已是最新版") : qsTr("检查更新失败")
        standardButtons: Dialog.NoButton
        dismissalEnabled: !SettingsController.applicationUpdateDownloadBusy
        width: Math.min(500, window.width - 32)
        onClosed: {
            const target = returnFocusItem
            returnFocusItem = null
            if (target)
                Qt.callLater(function() {
                    Qt.callLater(function() {
                        if (target.visible && target.enabled)
                            target.forceActiveFocus(Qt.TabFocusReason)
                    })
                })
        }

        contentItem: ColumnLayout {
            spacing: window.tokens.spacingMedium

            UiLabel {
                objectName: "applicationUpdateMessage"
                tokens: window.tokens
                kind: bodyKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr(SettingsController.applicationUpdateMessage)
                color: SettingsController.applicationUpdateState === "check_error"
                    || SettingsController.applicationUpdateState === "download_error"
                    ? window.tokens.errorColor : window.tokens.textPrimary
            }

            UiLabel {
                objectName: "applicationUpdateVersionSummary"
                visible: SettingsController.applicationUpdateLatestVersion.length > 0
                tokens: window.tokens
                kind: noteKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("当前版本：%1\nGitHub 版本：%2")
                    .arg(SettingsController.applicationVersion)
                    .arg(SettingsController.applicationUpdateLatestVersion)
            }

            UiLabel {
                objectName: "applicationUpdatePackageSummary"
                visible: SettingsController.applicationUpdatePackageSize > 0
                    && (SettingsController.applicationUpdateState === "available"
                        || SettingsController.applicationUpdateState === "downloading"
                        || SettingsController.applicationUpdateState === "download_error"
                        || SettingsController.applicationUpdateState === "downloaded")
                tokens: window.tokens
                kind: noteKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("下载内容：%1，%2")
                    .arg(SettingsController.applicationUpdatePackageKindText)
                    .arg(SettingsController.applicationUpdatePackageSizeText)
            }

            UiLabel {
                visible: applicationUpdateNotes.visible
                tokens: window.tokens
                kind: noteKind
                Layout.fillWidth: true
                text: qsTr("更新说明")
                font.weight: Font.Normal
            }

            ScrollView {
                id: applicationUpdateNotes
                objectName: "applicationUpdateNotes"
                visible: SettingsController.applicationUpdateReleaseNotes.length > 0
                    && SettingsController.applicationUpdateState !== "check_error"
                Layout.fillWidth: true
                Layout.preferredHeight: 118
                clip: true

                TextArea {
                    width: applicationUpdateNotes.availableWidth
                    readOnly: true
                    selectByMouse: true
                    wrapMode: TextEdit.Wrap
                    textFormat: TextEdit.PlainText
                    text: SettingsController.applicationUpdateReleaseNotes
                    font.family: window.tokens.fontFamily
                    font.pixelSize: window.tokens.fontSizeSmall
                    color: window.tokens.textPrimary
                    background: Rectangle {
                        color: window.tokens.fieldBackground
                        border.width: window.tokens.hairlineWidth
                        border.color: window.tokens.border
                        radius: window.tokens.cornerRadiusControl
                    }
                }
            }

            ProgressBar {
                id: applicationUpdateProgress
                objectName: "applicationUpdateProgress"
                visible: SettingsController.applicationUpdateDownloadBusy
                    || SettingsController.applicationUpdateState === "downloaded"
                Layout.fillWidth: true
                from: 0
                to: 1
                value: SettingsController.applicationUpdateDownloadProgress
            }

            UiLabel {
                objectName: "applicationUpdateProgressText"
                visible: applicationUpdateProgress.visible
                tokens: window.tokens
                kind: noteKind
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignRight
                text: qsTr(SettingsController.applicationUpdateDownloadProgressText)
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: window.tokens.spacingSmall
                Item { Layout.fillWidth: true }

                CompactButton {
                    objectName: "closeApplicationUpdateButton"
                    visible: !SettingsController.applicationUpdateDownloadBusy
                    tokens: window.tokens
                    text: SettingsController.applicationUpdateState === "available"
                        ? qsTr("稍后") : qsTr("关闭")
                    flat: SettingsController.applicationUpdateState === "available"
                    onClicked: applicationUpdateDialog.close()
                }

                CompactButton {
                    objectName: "openApplicationUpdateReleaseButton"
                    visible: !SettingsController.applicationUpdateDownloadBusy
                        && SettingsController.applicationUpdateState !== "downloaded"
                    tokens: window.tokens
                    text: qsTr("发布页")
                    onClicked: SettingsController.openApplicationUpdateRelease()
                }

                CompactButton {
                    objectName: "cancelApplicationUpdateDownloadButton"
                    visible: SettingsController.applicationUpdateDownloadBusy
                    tokens: window.tokens
                    text: qsTr("取消下载")
                    enabled: SettingsController.applicationUpdateMessage !== "正在取消下载…"
                        && SettingsController.applicationUpdateMessage !== qsTr("正在取消下载…")
                    onClicked: SettingsController.cancelApplicationUpdateDownload()
                }

                CompactButton {
                    objectName: "downloadApplicationUpdateButton"
                    visible: SettingsController.applicationUpdateCanDownload
                    tokens: window.tokens
                    text: SettingsController.applicationUpdateState === "download_error"
                        ? qsTr("重新下载") : qsTr("下载更新")
                    highlighted: true
                    onClicked: SettingsController.downloadApplicationUpdate()
                }

                CompactButton {
                    objectName: "openDownloadedApplicationUpdateButton"
                    visible: SettingsController.applicationUpdateState === "downloaded"
                    tokens: window.tokens
                    text: qsTr("打开桌面")
                    highlighted: true
                    onClicked: {
                        if (SettingsController.openDownloadedApplicationUpdate())
                            applicationUpdateDialog.close()
                    }
                }
            }
        }
    }

    SettingsDialog {
        id: unsavedExitDialog
        tokens: window.tokens
        objectName: "unsavedExitDialog"
        anchors.centerIn: parent
        modal: true
        popupType: Popup.Item
        title: saveAttempted
            ? qsTr("设置保存失败")
            : window.hasPendingMappingDraft()
                ? qsTr("按键编辑尚未完成") : qsTr("设置尚未保存")
        standardButtons: Dialog.NoButton
        property bool saveAttempted: false
        property bool exitCommitInProgress: false
        onClosed: {
            if (!exitCommitInProgress && !window.applicationExitInProgress)
                SettingsController.cancelPendingMaintenanceExit()
        }
        dismissalEnabled: !SettingsController.settingsSaveBusy && !exitCommitInProgress
        width: Math.min(430, window.width - 32)

        contentItem: ColumnLayout {
            spacing: window.tokens.spacingLarge

            UiLabel {
                tokens: window.tokens
                kind: bodyKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: SettingsController.settingsSaveBusy
                    ? qsTr("正在保存设置，请稍候…")
                    : unsavedExitDialog.exitCommitInProgress
                        ? qsTr("设置已保存，正在完全退出…")
                        : unsavedExitDialog.saveAttempted
                            && SettingsController.errorMessage.length > 0
                            ? qsTr(SettingsController.errorMessage)
                            : qsTr("退出前要保存当前设置吗？")
                color: unsavedExitDialog.saveAttempted
                    && SettingsController.errorMessage.length > 0
                    && !SettingsController.settingsSaveBusy
                    && !unsavedExitDialog.exitCommitInProgress
                    ? window.tokens.errorColor : window.tokens.textPrimary
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: window.tokens.spacingSmall
                Item { Layout.fillWidth: true }
                CompactButton {
                    objectName: "cancelUnsavedExitButton"
                    tokens: window.tokens
                    text: qsTr("取消")
                    enabled: !SettingsController.settingsSaveBusy
                        && !unsavedExitDialog.exitCommitInProgress
                    onClicked: {
                        unsavedExitDialog.saveAttempted = false
                        unsavedExitDialog.close()
                    }
                }
                CompactButton {
                    objectName: "discardUnsavedExitButton"
                    tokens: window.tokens
                    text: qsTr("不保存并退出")
                    enabled: !SettingsController.settingsSaveBusy
                        && !unsavedExitDialog.exitCommitInProgress
                    onClicked: window.discardAndExit()
                }
                CompactButton {
                    objectName: "saveUnsavedExitButton"
                    tokens: window.tokens
                    text: SettingsController.settingsSaveBusy
                        ? qsTr("保存中…") : qsTr("保存并退出")
                    highlighted: true
                    enabled: !SettingsController.settingsSaveBusy
                        && !unsavedExitDialog.exitCommitInProgress
                    onClicked: window.saveAndExit()
                }
            }
        }
    }

    SettingsDialog {
        id: exitFailedDialog
        tokens: window.tokens
        preferredWidth: 360 + tokens.dialogPadding * 2
        objectName: "exitFailedDialog"
        anchors.centerIn: parent
        modal: true
        title: qsTr(window.lifecycleErrorTitle)
        standardButtons: Dialog.Ok
        Label {
            width: 360
            text: qsTr(window.applicationExitError)
            wrapMode: Text.Wrap
            color: window.tokens.textPrimary
        }
    }

    BrandIconDialog {
        id: brandIconDialog
        tokens: window.tokens
    }

    // 系統匣選單的行與分隔線：與設定介面同一套 tokens 的自繪樣式，
    // 不用系統預設選單。
    component TrayMenuAction: Rectangle {
        id: trayMenuActionRoot
        property string label: ""
        property bool danger: false
        signal triggered()
        width: 216
        height: 34
        radius: window.tokens.cornerRadiusControl
        color: enabled && actionHover.containsMouse
            ? window.tokens.hover : "transparent"

        Text {
            anchors.verticalCenter: parent.verticalCenter
            anchors.left: parent.left
            anchors.leftMargin: 10
            text: trayMenuActionRoot.label
            color: !trayMenuActionRoot.enabled
                ? window.tokens.disabledText
                : (trayMenuActionRoot.danger
                    ? window.tokens.errorColor : window.tokens.textPrimary)
            font.family: window.tokens.fontFamily
            font.pixelSize: window.tokens.fontSizeBody
        }
        MouseArea {
            id: actionHover
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: trayMenuActionRoot.triggered()
        }
    }

    component TrayMenuSeparator: Rectangle {
        width: 216
        height: 1
        color: window.tokens.line
    }

    Platform.SystemTrayIcon {
        id: systemTrayIcon
        objectName: "systemTrayIcon"
        visible: true
        icon.source: SettingsController.trayIconSource
        tooltip: SettingsController.trayTooltip
        onMessageClicked: SettingsController.showApplicationUpdate()
        onActivated: function(reason) {
            if (reason !== Platform.SystemTrayIcon.Context)
                window.restoreWindow()
            else
                window.showTrayMenu()
        }
    }

    // 系統匣右鍵選單：自繪無邊框彈出窗（Qt.Popup），樣式跟隨設定介面的
    // 深淺色 tokens，替代系統預設選單 UI。視窗必須用 createObject(null)
    // 建成獨立頂層視窗：聲明在 ApplicationWindow 裡會變成它的子視窗，
    // 主視窗隱藏到系統匣時子視窗也跟着隱藏，右鍵就彈不出選單來。
    property var trayMenuWindow: null

    function showTrayMenu() {
        if (trayMenuWindow === null)
            trayMenuWindow = trayMenuComponent.createObject(null)
        if (trayMenuWindow !== null)
            trayMenuWindow.toggleAtCursor()
    }

    Component {
        id: trayMenuComponent
        Window {
            id: trayMenuWindowRoot
            objectName: "trayMenuWindow"
            visible: false
            flags: Qt.Popup | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
            color: "transparent"
            width: trayMenuPanel.width
            height: trayMenuPanel.height

            function toggleAtCursor() {
                if (visible) {
                    close()
                    return
                }
                const cursor = SettingsController.cursorPosition()
                const screen = trayMenuWindowRoot.Screen
                // 垂直：工作列一般在螢幕下緣，選單底部貼着游標上方一點；
                // 水平：選單從游標右側彈出，貼着螢幕右緣放不下時退回左側，
                // 再夾進目前螢幕的可用區域，任何游標位置都不出屏。
                const pad = window.tokens.spacingSmall
                x = Math.round(Math.max(
                    screen.virtualX + pad,
                    Math.min(cursor.x + pad,
                        screen.virtualX + screen.desktopAvailableWidth
                            - trayMenuPanel.width - pad)))
                y = Math.round(Math.max(
                    screen.virtualY + pad,
                    Math.min(cursor.y - trayMenuPanel.height - pad,
                        screen.virtualY + screen.desktopAvailableHeight
                            - trayMenuPanel.height - pad)))
                visible = true
            }

            // 點擊選單以外或切到別的視窗就收起：popup 失去啟用即關閉；
            // callLater 避免在剛彈出的當幀誤判成非啟用。
            onActiveChanged: {
                if (!active && visible)
                    Qt.callLater(function() {
                        if (!trayMenuWindowRoot.active)
                            trayMenuWindowRoot.close()
                    })
            }

            Rectangle {
                id: trayMenuPanel
                focus: true
                Keys.onEscapePressed: trayMenuWindowRoot.close()
                width: trayMenuColumn.width + 2 * 8
                height: trayMenuColumn.height + 2 * 8
                radius: window.tokens.cornerRadiusCard
                color: window.tokens.darkMode ? "#1f1f1f" : "#f7f7f8"
                border.width: 1
                border.color: window.tokens.darkMode
                    ? "#3a3a3a" : "#d9d9dc"

                Column {
                    id: trayMenuColumn
                    x: 8
                    y: 8
                    spacing: 2

                    Item {
                        width: 216
                        height: 28

                        Row {
                            anchors.left: parent.left
                            anchors.leftMargin: 10
                            anchors.right: parent.right
                            anchors.rightMargin: 10
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 6

                            Rectangle {
                                width: 8
                                height: 8
                                radius: 4
                                anchors.verticalCenter: parent.verticalCenter
                                color: SettingsController.bridgeConnected
                                    ? window.tokens.successColor
                                    : (SettingsController.bridgeRunning
                                        ? window.tokens.voiceAccent
                                        : window.tokens.errorColor)
                            }

                            Label {
                                objectName: "trayMenuStatusSummary"
                                text: SettingsController.trayStatusSummary
                                color: window.tokens.textSecondary
                                font.family: window.tokens.fontFamily
                                font.pixelSize: window.tokens.fontSizeSmall
                                font.weight: Font.Normal
                                elide: Text.ElideRight
                                width: parent.width - 14
                                anchors.verticalCenter: parent.verticalCenter
                            }
                        }
                    }
                    TrayMenuSeparator {}

                    TrayMenuAction {
                        objectName: "trayMenuOpenWindow"
                        label: qsTr("打开%1").arg(
                            SettingsController.applicationDisplayName)
                        onTriggered: {
                            trayMenuWindowRoot.close()
                            window.restoreWindow()
                        }
                    }
                    TrayMenuAction {
                        objectName: "trayMenuBridgeToggle"
                        enabled: !SettingsController.bridgeLaunchBusy
                            && SettingsController.bridgeLaunchPhase !== "stopping"
                            && !SettingsController.configurationReadOnly
                            && !DiagnosticsController.vbCableTestRunning
                            && !DiagnosticsController.driverActionRunning
                            && !SettingsController.voiceHotkeyBusy
                            && !SettingsController.endpointPreflightBusy
                        label: SettingsController.bridgeLaunchPhase === "stopping"
                            ? qsTr("服务停止中…")
                            : SettingsController.bridgeRunning
                              ? qsTr("关闭服务")
                              : SettingsController.bridgeLaunchBusy
                                ? qsTr("服务启动中…") : qsTr("启动服务")
                        onTriggered: {
                            trayMenuWindowRoot.close()
                            if (SettingsController.bridgeRunning)
                                SettingsController.stopBridge()
                            else
                                SettingsController.startBridge()
                        }
                    }
                    TrayMenuAction {
                        objectName: "trayMenuReconnect"
                        visible: SettingsController.bridgeReconnectAvailable
                        enabled: !SettingsController.bridgeReconnectBusy
                        label: SettingsController.bridgeReconnectBusy
                            ? qsTr("正在重新连接…") : qsTr("重新连接")
                        onTriggered: {
                            trayMenuWindowRoot.close()
                            SettingsController.reconnectBridgeNow()
                        }
                    }
                    TrayMenuSeparator {}
                    TrayMenuAction {
                        objectName: "trayMenuFullExit"
                        danger: true
                        label: qsTr("完全退出")
                        onTriggered: {
                            trayMenuWindowRoot.close()
                            window.requestFullExit()
                        }
                    }
                }
            }
        }
    }

    onFrameSwapped: {
        if (!initialDiagnosticsStarted) {
            initialDiagnosticsStarted = true
            DiagnosticsController.startInitialDiagnostics()
        }
    }
    font.family: tokens.fontFamily

    palette.window: tokens.background
    palette.windowText: tokens.textPrimary
    palette.button: tokens.surfaceMuted
    palette.buttonText: tokens.textPrimary
    palette.base: tokens.fieldBackground
    palette.text: tokens.textPrimary
    palette.highlight: tokens.accent
    palette.highlightedText: tokens.accentText

    Timer {
        id: bridgeStatusRefreshTimer
        objectName: "bridgeStatusRefreshTimer"
        // 系統匣徽章要跟着語音模式走，輪詢必須足够密才能跟手。
        interval: SettingsController.bridgeLaunchPhase === "saving"
            || SettingsController.bridgeLaunchPhase === "starting"
            || SettingsController.bridgeLaunchPhase === "waiting"
            || SettingsController.bridgeLaunchPhase === "reconnecting"
            ? 500 : 600
        repeat: true
        running: true
        onTriggered: SettingsController.refreshBridgeState()
    }

    Timer {
        id: windowRestoreRequestTimer
        objectName: "windowRestoreRequestTimer"
        interval: 150
        repeat: true
        running: true
        onTriggered: SettingsController.pollWindowRestoreRequest()
    }

    Timer {
        id: bridgeLaunchPollTimer
        objectName: "bridgeLaunchPollTimer"
        interval: 150
        repeat: true
        running: SettingsController.bridgeLaunchBusy
        onTriggered: SettingsController.pollBridgeLaunch()
    }

    onActiveChanged: {
        if (active) SettingsController.refreshBridgeState()
    }

    Item {
        id: tabBar
        objectName: "tabBar"
        visible: false
        property int currentIndex: 0
        onCurrentIndexChanged:
            SettingsController.activePageIndex = currentIndex
    }

    // ── 背景大氣光暈層（純 QML 矢量徑向漸變，0% GPU / 相容純 CPU 軟體渲染） ──
    Item {
        id: ambientBackdrop
        anchors.fill: parent
        clip: true
        z: 0

        // 深色星雲極光：右上幻紫洋紅星雲 + 左下星青微光 + 中上柔紫霧氣
        // 淺色瓷白絲韻：右上極柔和淡紫絲光，維持乾淨通透的留白感
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: ambientBackdrop.width * 0.88
                    centerY: ambientBackdrop.height * 0.12
                    focalX: centerX
                    focalY: centerY
                    centerRadius: ambientBackdrop.width * 0.58
                    GradientStop {
                        position: 0.0
                        color: window.darkMode ? "#38A855F7" : "#129333EA"
                    }
                    GradientStop {
                        position: 0.45
                        color: window.darkMode ? "#1EE879F9" : "#06C084FC"
                    }
                    GradientStop {
                        position: 1.0
                        color: "transparent"
                    }
                }
                PathRectangle {
                    width: ambientBackdrop.width
                    height: ambientBackdrop.height
                }
            }
        }

        Shape {
            anchors.fill: parent
            visible: window.darkMode
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: "transparent"
                fillGradient: RadialGradient {
                    centerX: ambientBackdrop.width * 0.18
                    centerY: ambientBackdrop.height * 0.92
                    focalX: centerX
                    focalY: centerY
                    centerRadius: ambientBackdrop.width * 0.50
                    GradientStop { position: 0.0; color: "#2822D3EE" }
                    GradientStop { position: 0.5; color: "#126366F1" }
                    GradientStop { position: 1.0; color: "transparent" }
                }
                PathRectangle {
                    width: ambientBackdrop.width
                    height: ambientBackdrop.height
                }
            }
        }
    }

    // ── 視窗外殼：左側 72px 導航整列 + 上方 72px 標題區 ──
    Row {
        id: shell
        objectName: "clientShell"
        anchors.fill: parent
        z: 1
        spacing: 0

        Rectangle {
            id: navigationBar
            objectName: "navigationBar"
            width: window.tokens.navigationWidth
            height: parent.height
            gradient: Gradient {
                GradientStop { position: 0.0; color: window.tokens.sidebar }
                GradientStop { position: 1.0; color: window.tokens.sidebarGradientBottom }
            }
            enabled: !SettingsController.settingsSaveBusy
                && !unsavedExitDialog.exitCommitInProgress
                && !window.applicationExitInProgress

            Rectangle {
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.bottom: parent.bottom
                width: window.tokens.structuralDividerWidth
                color: window.tokens.border
            }

            Image {
                id: appLogo
                objectName: "appLogo"
                x: 24
                y: 24
                width: 24
                height: 24
                // 圖示風格跟隨 brandIconMode：0 = Milo（預設），1 = MoteDeck 經典。
                // 左上角固定用扁平版：深色模式下老圖示整體反色，新圖示去背景不反色。
                source: {
                    if (SettingsController.brandIconMode === 1)
                        return window.darkMode
                            ? "assets/brand-mark-classic-dark.svg"
                            : "assets/brand-mark-classic.svg"
                    return window.darkMode
                        ? "assets/brand-mark-dark.svg" : "assets/brand-mark.svg"
                }
                sourceSize.width: width * Screen.devicePixelRatio
                sourceSize.height: height * Screen.devicePixelRatio
                smooth: true
                fillMode: Image.PreserveAspectFit
                opacity: logoClickArea.containsMouse ? 0.8 : 1.0
                Behavior on opacity { NumberAnimation { duration: 80 } }

                MouseArea {
                    id: logoClickArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: brandIconDialog.open()
                }
            }

            Column {
                id: navigationItems
                anchors.top: parent.top
                anchors.topMargin: 64
                anchors.left: parent.left
                anchors.right: parent.right
                spacing: 4

                NavButton {
                    id: deviceTabButton
                    objectName: "deviceTabButton"
                    tokens: window.tokens
                    text: qsTr("设备")
                    iconName: "link"
                    checked: tabBar.currentIndex === 0
                    onPressed: window.requestPage(0)
                    Accessible.name: text
                    KeyNavigation.tab: mappingTabButton
                }
                NavButton {
                    id: mappingTabButton
                    objectName: "mappingTabButton"
                    tokens: window.tokens
                    text: qsTr("按键")
                    iconName: "keys"
                    checked: tabBar.currentIndex === 1
                    onPressed: window.requestPage(1)
                    Accessible.name: text
                    KeyNavigation.tab: voiceTabButton
                    KeyNavigation.backtab: deviceTabButton
                }
                NavButton {
                    id: voiceTabButton
                    objectName: "voiceTabButton"
                    tokens: window.tokens
                    text: qsTr("语音")
                    iconName: "mic"
                    checked: tabBar.currentIndex === 2
                    onPressed: window.requestPage(2)
                    Accessible.name: text
                    KeyNavigation.tab: firstRunTabButton
                    KeyNavigation.backtab: mappingTabButton
                }
                NavButton {
                    id: firstRunTabButton
                    objectName: "firstRunTabButton"
                    tokens: window.tokens
                    text: qsTr("首次启动")
                    iconName: "guide"
                    checked: tabBar.currentIndex === 3
                    onPressed: window.requestPage(3)
                    Accessible.name: text
                    KeyNavigation.backtab: voiceTabButton
                }
            }

            // 共享選取豎條：切換頁面時上下滑動到對應導航項（深色採幻紫→星青極光光柱）
            Rectangle {
                id: navigationIndicator
                objectName: "navigationIndicator"
                readonly property Item target: [deviceTabButton, mappingTabButton, voiceTabButton, firstRunTabButton][tabBar.currentIndex] || deviceTabButton
                x: 0
                y: navigationItems.y + target.y + 12
                width: window.darkMode ? 4 : 3
                height: target.height - 24
                topRightRadius: 4
                bottomRightRadius: 4
                color: window.tokens.accent
                gradient: window.darkMode ? navAuroraGradient : null
                Behavior on y { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }

                Gradient {
                    id: navAuroraGradient
                    GradientStop { position: 0.0; color: "#E879F9" }
                    GradientStop { position: 0.55; color: "#A855F7" }
                    GradientStop { position: 1.0; color: "#22D3EE" }
                }
            }

            // 左下角整合：遙控器電量與連線狀態（全分頁常駐顯示）
            Rectangle {
                id: sidebarRemoteStatus
                objectName: "sidebarRemoteStatus"
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
                anchors.bottomMargin: 16
                width: parent.width - 12
                implicitHeight: sidebarStatusCol.implicitHeight + 16
                radius: 12
                color: SettingsController.bridgeConnected
                    ? window.tokens.successSoft
                    : window.tokens.surfaceMuted
                border.width: window.tokens.hairlineWidth
                border.color: SettingsController.bridgeConnected
                    ? Qt.rgba(
                        window.tokens.successColor.r,
                        window.tokens.successColor.g,
                        window.tokens.successColor.b,
                        0.38
                    )
                    : window.tokens.line

                HoverHandler { id: sidebarStatusHover }

                CompactToolTip {
                    tokens: window.tokens
                    persistent: true
                    active: sidebarStatusHover.hovered
                    text: (SettingsController.currentRemoteModelName.length > 0
                            ? qsTr(SettingsController.currentRemoteModelName)
                            : qsTr(SettingsController.activeRemoteLabel))
                        + " · "
                        + (SettingsController.bridgeConnected
                            ? qsTr("已连接")
                            : (SettingsController.bridgeRunning ? qsTr("连接中") : qsTr("未连接")))
                        + (SettingsController.remoteBatteryLevel >= 0
                            ? (" · " + SettingsController.remoteBatteryLevel + "%")
                            : "")
                }

                Column {
                    id: sidebarStatusCol
                    anchors.centerIn: parent
                    width: parent.width - 8
                    spacing: 6

                    BatteryGauge {
                        id: remoteBatteryGauge
                        objectName: "remoteBatteryGauge"
                        anchors.horizontalCenter: parent.horizontalCenter
                        tokens: window.tokens
                        level: SettingsController.remoteBatteryLevel
                        visible: SettingsController.remoteBatteryLevel >= 0
                    }

                    Row {
                        anchors.horizontalCenter: parent.horizontalCenter
                        spacing: 4

                        Rectangle {
                            width: 7
                            height: 7
                            radius: 3.5
                            anchors.verticalCenter: parent.verticalCenter
                            color: SettingsController.bridgeConnected
                                ? window.tokens.successColor
                                : (SettingsController.bridgeRunning
                                    ? window.tokens.voiceAccent
                                    : window.tokens.errorColor)
                        }

                        Label {
                            objectName: "sidebarConnectionStateLabel"
                            text: SettingsController.bridgeConnected
                                ? qsTr("已连接")
                                : (SettingsController.bridgeRunning
                                    ? qsTr("未连接")
                                    : qsTr("已停止"))
                            color: SettingsController.bridgeConnected
                                ? window.tokens.successText
                                : (SettingsController.bridgeRunning
                                    ? window.tokens.textSecondary
                                    : window.tokens.errorColor)
                            font.family: window.tokens.fontFamily
                            font.pixelSize: 12
                            font.weight: Font.Normal
                            anchors.verticalCenter: parent.verticalCenter
                        }
                    }

                    Label {
                        objectName: "sidebarPowerSavingLabel"
                        anchors.horizontalCenter: parent.horizontalCenter
                        text: qsTr("省电：%1").arg(SettingsController.powerSavingModeLabel)
                        color: window.tokens.textTertiary
                        font.family: window.tokens.fontFamily
                        font.pixelSize: 11
                        font.weight: Font.Normal
                    }
                }
            }
        }

        Column {
            width: shell.width - window.tokens.navigationWidth
            height: shell.height
            spacing: 0

            // 自繪標題欄：系統標題欄已由 DWM 去掉
            Item {
                id: titleBar
                objectName: "titleBar"
                width: parent.width
                height: window.titleBarHeight

                // 品牌字標（HiBiKi AI）
                HibikiWordmark {
                    objectName: "titleWordmark"
                    tokens: window.tokens
                    anchors.left: parent.left
                    anchors.leftMargin: 20
                    anchors.verticalCenter: parent.verticalCenter
                    markHeight: 11.5
                    color: window.tokens.textPrimary
                    Accessible.name: "HiBiKi AI"
                }

                MouseArea {
                    objectName: "titleBarDragArea"
                    anchors.fill: parent
                    anchors.rightMargin: titleBarRightControls.width + 28
                    acceptedButtons: Qt.LeftButton
                    onPressed: window.startSystemMove()
                }

                Row {
                    id: titleBarRightControls
                    anchors.right: parent.right
                    anchors.rightMargin: 20
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 10

                    ChipGroup {
                        objectName: "appearanceChips"
                        tokens: window.tokens
                        model: [qsTr("跟随系统"), qsTr("浅色"), qsTr("深色")]
                        currentIndex: window.tokens.themeMode
                        anchors.verticalCenter: parent.verticalCenter
                        onActivated: function(index) { window.tokens.setThemeMode(index) }
                    }

                    Row {
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 2

                        TitleBarButton {
                            objectName: "minimizeWindowButton"
                            tokens: window.tokens
                            kind: "minimize"
                            onClicked: window.showMinimized()
                            Accessible.name: qsTr("最小化")
                        }
                        TitleBarButton {
                            objectName: "closeWindowButton"
                            tokens: window.tokens
                            kind: "close"
                            onClicked: window.close()
                            Accessible.name: qsTr("关闭")
                        }
                    }
                }
            }

            // 內容區
            Item {
                id: contentArea
                objectName: "contentArea"
                width: parent.width
                height: parent.height - window.titleBarHeight

                UiLabel {
                    objectName: "configurationWarning"
                    tokens: window.tokens
                    kind: noteKind
                    anchors.top: parent.top
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.leftMargin: window.tokens.pageHorizontalPadding
                    anchors.rightMargin: window.tokens.pageRightPadding
                    anchors.topMargin: visible ? 12 : 0
                    visible: SettingsController.configurationReadOnly
                    text: qsTr(SettingsController.configurationError)
                    wrapMode: Text.WordWrap
                }

                // 全域意見回饋做成浮現的小膠囊，不占版面，也不再常駐：
                // 只有剛產生意見回饋時彈一次，切走頁面立即收起、切回來不再重彈，
                // 寬度完全貼着文字走。
                // 放在 Overlay 裡並給高 z：提示要壓在頁面遮罩和其它彈出視窗
                // 之上，否則儲存提示會被彈出視窗的灰色遮罩蓋住。
                Popup {
                    id: globalStatusBar
                    objectName: "globalStatusBar"
                    readonly property bool feedbackBelongsToCurrentPage:
                        SettingsController.feedbackPageIndex === tabBar.currentIndex
                    readonly property bool hasError:
                        feedbackBelongsToCurrentPage
                        && SettingsController.errorMessage.length > 0
                    readonly property bool hasDirtySettings:
                        tabBar.currentIndex === 1 && SettingsController.mappingDirty
                    readonly property bool hasMessage:
                        feedbackBelongsToCurrentPage
                        && SettingsController.statusMessage.length > 0
                    readonly property bool hasStatus:
                        hasError || hasDirtySettings || hasMessage
                    // 按鍵頁「偵測真實按鍵」的實時提示也走這個提示氣泡，偵測期間常駐
                    readonly property bool hasKeyDetection:
                        tabBar.currentIndex === 1 && SettingsController.keyDetectionActive
                    property bool active: false
                    parent: Overlay.overlay
                    z: 1000
                    modal: false
                    focus: false
                    closePolicy: Popup.NoAutoClose
                    padding: 0
                    leftInset: 0
                    rightInset: 0
                    topInset: 0
                    bottomInset: 0
                    // 與按鍵頁底部那行工具按鈕同一條水平中線：按鈕行高 32、
                    // 卡在頁面下邊緣（下留白 24），中線即距內容區底部 40。
                    x: Math.round(contentArea.mapToItem(null, contentArea.width / 2, 0).x
                        - width / 2)
                    y: Math.round(contentArea.mapToItem(null, 0, contentArea.height).y
                        - tokens.pageBottomPadding - 16 - height / 2)
                    width: Math.min(contentArea.width - 40, statusRow.implicitWidth + 22)
                    height: 26
                    function reveal() {
                        if (!hasStatus)
                            return
                        active = true
                        if (!hasError)
                            statusDismissTimer.restart()
                    }
                    function dismiss() {
                        statusDismissTimer.stop()
                        active = false
                    }
                    visible: (active && hasStatus) || hasKeyDetection
                    // Popup 預設會再畫一層帶陰影的圓角底，疊在膠囊下面像個雙提示氣泡
                    background: null
                    contentItem: Rectangle {
                        anchors.fill: parent
                        radius: height / 2
                        color: globalStatusBar.hasError ? tokens.accentSoft : tokens.surface
                        border.width: 1
                        border.color: globalStatusBar.hasError ? tokens.errorColor : tokens.line

                    // 意見回饋是「新發布」的才彈；只是切回頁面不算新意見回饋
                    Connections {
                        target: SettingsController
                        function onStatusMessageChanged() {
                            globalStatusBar.reveal()
                        }
                        function onErrorMessageChanged() {
                            globalStatusBar.reveal()
                        }
                        function onMappingDirtyChanged() {
                            globalStatusBar.reveal()
                        }
                    }
                    Connections {
                        target: tabBar
                        function onCurrentIndexChanged() {
                            globalStatusBar.dismiss()
                        }
                    }

                    HoverHandler {
                        id: globalStatusHover
                        onHoveredChanged: {
                            if (hovered)
                                statusDismissTimer.stop()
                            else
                                statusDismissTimer.restart()
                        }
                    }
                    CompactToolTip {
                        tokens: window.tokens
                        active: globalStatusHover.hovered && globalStatusText.truncated
                        text: globalStatusText.text
                    }

                    Timer {
                        id: statusDismissTimer
                        interval: 5000
                        onTriggered: {
                            if (!globalStatusBar.hasError)
                                globalStatusBar.dismiss()
                        }
                    }

                    Row {
                        id: statusRow
                        anchors.centerIn: parent
                        spacing: 6

                        UiLabel {
                            id: globalStatusText
                            objectName: "globalStatusText"
                            tokens: window.tokens
                            kind: noteKind
                            width: Math.min(implicitWidth, 520)
                            // 預設 note 行高 1.32 會在字下方多留空，膠囊裡看着偏上
                            lineHeight: 1
                            verticalAlignment: Text.AlignVCenter
                            // 提示氣泡是短提示，不帶句尾句號
                            text: (globalStatusBar.hasError
                                ? qsTr(SettingsController.errorMessage)
                                : globalStatusBar.hasKeyDetection
                                    ? (SettingsController.isRc003Device
                                        ? qsTr(SettingsController.keyDetectionText)
                                        : qsTr(SettingsController.keyDetectionText) + qsTr("；检测时不启动录音"))
                                : globalStatusBar.hasDirtySettings
                                    ? (globalStatusBar.hasMessage
                                        ? qsTr(SettingsController.statusMessage)
                                        : qsTr("按键映射正在等待自动保存"))
                                    : qsTr(SettingsController.statusMessage)).replace(/。+$/, "")
                            color: globalStatusBar.hasError
                                ? tokens.errorColor
                                : globalStatusBar.hasDirtySettings && !globalStatusBar.hasKeyDetection
                                    ? tokens.voiceAccent : tokens.textSecondary
                            elide: Text.ElideRight
                            maximumLineCount: 1
                        }

                        CompactLink {
                            objectName: "retryMappingAutoSaveButton"
                            tokens: window.tokens
                            visible: tabBar.currentIndex === 1
                                && SettingsController.mappingAutoSaveRetryAvailable
                            text: qsTr("重试保存")
                            onClicked: SettingsController.retryMappingAutoSave()
                        }
                    }
                    }
                }

                Item {
                    id: pageHost
                    anchors.top: parent.top
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    anchors.topMargin: window.tokens.pageVerticalPadding
                    anchors.leftMargin: window.tokens.pageHorizontalPadding
                    anchors.rightMargin: window.tokens.pageRightPadding
                    anchors.bottomMargin: window.tokens.pageBottomPadding

                    StackLayout {
                        id: pageStack
                        anchors.fill: parent
                        enabled: !SettingsController.settingsSaveBusy
                            && !unsavedExitDialog.exitCommitInProgress
                            && !window.applicationExitInProgress
                        currentIndex: tabBar.currentIndex

                        DevicePage {
                            id: devicePage
                            tokens: window.tokens
                            backTabTarget: voiceTabButton
                            tabTarget: deviceTabButton
                            onOpenButtonsRequested: window.requestPage(1)
                        }
                        Loader {
                            id: buttonsPageLoader
                            objectName: "buttonsPageLoader"
                            active: tabBar.currentIndex === 1 || status === Loader.Ready
                            sourceComponent: Component {
                                ButtonsPage {
                                    enabled: !SettingsController.configurationReadOnly
                                    tokens: window.tokens
                                    backTabTarget: voiceTabButton
                                    tabTarget: deviceTabButton
                                }
                            }
                        }
                        Loader {
                            id: voicePageLoader
                            objectName: "voicePageLoader"
                            active: tabBar.currentIndex === 2 || status === Loader.Ready
                            sourceComponent: Component {
                                VoicePage {
                                    enabled: !SettingsController.configurationReadOnly
                                    tokens: window.tokens
                                    backTabTarget: firstRunTabButton
                                    tabTarget: deviceTabButton
                                    onOpenDeviceRequested: window.requestPage(0)
                                    onOpenButtonsRequested: window.requestPage(1)
                                }
                            }
                        }
                        Loader {
                            id: firstRunPageLoader
                            objectName: "firstRunPageLoader"
                            active: tabBar.currentIndex === 3 || status === Loader.Ready
                            sourceComponent: Component {
                                FirstRunPage {
                                    enabled: !SettingsController.configurationReadOnly
                                    tokens: window.tokens
                                    backTabTarget: firstRunTabButton
                                    tabTarget: deviceTabButton
                                    onOpenDeviceRequested: window.requestPage(0)
                                    onOpenButtonsRequested: window.requestPage(1)
                                    onOpenVoiceRequested: window.requestPage(2)
                                }
                            }
                        }
                    }
                }
            }
        }
    }

}
