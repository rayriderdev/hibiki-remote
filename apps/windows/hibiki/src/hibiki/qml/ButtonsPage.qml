// "按鍵" tab: an RC003 product-photo reference with a selected-button marker
// sits beside the existing one-row-per-button mapping matrix. Mapping selection
// and editing remain owned by the matrix and real-key detection.
// SettingsController/ButtonMappingModel are QML singletons - see main.qml.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Effects
import QtQuick.Shapes
import QtQuick.Dialogs
import QtQuick.Controls.FluentWinUI3 as Fluent
import HibikiSettings 1.0

Item {
    id: root
    // 視窗級事件篩選器（qt_settings_app）按這個名字定位按鍵頁根 item，
    // 用來在編輯面板開啟期間轉發滑鼠位置（見 editorHoverScenePos）。
    objectName: "buttonsPageRoot"
    property var tokens
    MappingAppPickerDialog { id: mappingAppPickerDialog; tokens: root.tokens }
    // 「啟動應用程式」單選用這個視窗，和多應用程式設定那個互不影響。
    LaunchAppPickerDialog {
        id: launchAppPickerDialog
        tokens: root.tokens
        onApplicationSelected: function(process) {
            root.applyPickedApplication(process)
        }
    }
    MacroEditorDialog {
        id: macroEditorDialog
        tokens: root.tokens
        onMacroSelected: function(macroId) {
            root.applyPickedMacro(macroId)
        }
    }
    // The application bar mirrors Logi Options+: the first chip is always the
    // global layout, the rest are the saved applications, then a "+" chip.
    readonly property var mappingChips: {
        const chips = [{ id: "", name: qsTr("全局"), icon: "" }]
        const apps = SettingsController.mappingAppProfiles
        for (let i = 0; i < apps.length; ++i)
            chips.push({ id: apps[i].id, name: apps[i].name, icon: apps[i].icon,
                process: apps[i].process, plugin: apps[i].plugin === true })
        return chips
    }
    // The chip that is currently in effect, i.e. the layout the bridge is
    // really using. The store marks it even when the user is editing another
    // chip, so the bar can keep showing which application is live.
    readonly property string appliedMappingChipId: {
        const rows = SettingsController.mappingPresets
        for (let i = 0; i < rows.length; ++i)
            if (rows[i].applied)
                return rows[i].automatic ? "" : rows[i].id
        return ""
    }
    readonly property var leftButtonIds: SettingsController.isRc003Device
        ? ["power", "up", "left", "back", "home", "menu"]
        : ["up", "left", "down", "back", "home", "youtube", "power"]
    // 實物照片上每顆按鍵的真實形狀，坐標按照片寬高歸一化，圓心就是
    // 鍵帽中心。編輯時用它畫亮綠描邊，能嚴絲合縫地蓋住鍵帽本身。
    // RC001（小米遙控器2）和 RC003 各自實測一張表；兩個的方向盤都
    // 沒有印刷箭頭，四段 90° 弧畫在 ok 邊緣與盤緣凹槽之間的同一比例處。
    readonly property var photoKeyShapes: SettingsController.isRc001Device ? ({
        "power": { kind: "circle", cx: 0.4131, cy: 0.1148, w: 0.0888, h: 0.0592 },
        "mic": { kind: "circle", cx: 0.5793, cy: 0.1148, w: 0.0889, h: 0.0593 },
        "up": { kind: "arc", cx: 0.4965, cy: 0.2663, rx: 0.1101, ry: 0.0734,
            start: 225, sweep: 90 },
        "left": { kind: "arc", cx: 0.4965, cy: 0.2663, rx: 0.1101, ry: 0.0734,
            start: 135, sweep: 90 },
        "ok": { kind: "circle", cx: 0.4959, cy: 0.2655, w: 0.1485, h: 0.0990 },
        "right": { kind: "arc", cx: 0.4965, cy: 0.2663, rx: 0.1101, ry: 0.0734,
            start: -45, sweep: 90 },
        "down": { kind: "arc", cx: 0.4965, cy: 0.2663, rx: 0.1101, ry: 0.0734,
            start: 45, sweep: 90 },
        "back": { kind: "circle", cx: 0.4239, cy: 0.4140, w: 0.1103, h: 0.0736 },
        "volume_up": { kind: "circle", cx: 0.5685, cy: 0.4139,
            w: 0.1109, h: 0.0739 },
        "home": { kind: "circle", cx: 0.4242, cy: 0.5008, w: 0.1106, h: 0.0737 },
        "volume_down": { kind: "circle", cx: 0.5689, cy: 0.5009,
            w: 0.1106, h: 0.0737 },
        "menu": { kind: "circle", cx: 0.4242, cy: 0.5876, w: 0.1102, h: 0.0735 },
        "tv": { kind: "circle", cx: 0.5690, cy: 0.5875, w: 0.1104, h: 0.0736 }
    }) : SettingsController.isRc003Device ? ({
        "power": { kind: "circle", cx: 0.4042, cy: 0.1138, w: 0.0778, h: 0.0519 },
        "mic": { kind: "circle", cx: 0.5874, cy: 0.1138, w: 0.0778, h: 0.0519 },
        // 方向鍵是同一圓環上的四段弧，半徑取環帶中線，角度按螢幕坐標
        // （0° 在 3 點鐘、順時針為正）。
        "up": { kind: "arc", cx: 0.4957, cy: 0.2602, rx: 0.1117, ry: 0.0745,
            start: 225, sweep: 90 },
        "left": { kind: "arc", cx: 0.4957, cy: 0.2602, rx: 0.1117, ry: 0.0745,
            start: 135, sweep: 90 },
        "ok": { kind: "circle", cx: 0.4951, cy: 0.2597, w: 0.1540, h: 0.1027 },
        "right": { kind: "arc", cx: 0.4957, cy: 0.2602, rx: 0.1117, ry: 0.0745,
            start: -45, sweep: 90 },
        "down": { kind: "arc", cx: 0.4957, cy: 0.2602, rx: 0.1117, ry: 0.0745,
            start: 45, sweep: 90 },
        "back": { kind: "circle", cx: 0.4218, cy: 0.4079, w: 0.1161, h: 0.0775 },
        "volume_up": { kind: "circle", cx: 0.5686, cy: 0.4069,
            w: 0.1139, h: 0.0750 },
        "home": { kind: "circle", cx: 0.4218, cy: 0.4976, w: 0.1161, h: 0.0768 },
        "volume_down": { kind: "circle", cx: 0.5686, cy: 0.4977,
            w: 0.1139, h: 0.0741 },
        "menu": { kind: "circle", cx: 0.4218, cy: 0.5879, w: 0.1161, h: 0.0772 },
        "tv": { kind: "circle", cx: 0.5688, cy: 0.5877, w: 0.1161, h: 0.0772 }
    }) : ({
        // Google TV 遙控器（453×1443 照片實測）：前臉都是圓形鍵，方向鍵是同一個
        // 圓環（外徑 394、內徑 148，環帶中線半徑 135）上的四段 90° 弧。
        "up": { kind: "arc", cx: 0.4960, cy: 0.1575, rx: 0.2989, ry: 0.0938,
            start: 225, sweep: 90 },
        "left": { kind: "arc", cx: 0.4960, cy: 0.1575, rx: 0.2989, ry: 0.0938,
            start: 135, sweep: 90 },
        "right": { kind: "arc", cx: 0.4960, cy: 0.1575, rx: 0.2989, ry: 0.0938,
            start: -45, sweep: 90 },
        "down": { kind: "arc", cx: 0.4960, cy: 0.1575, rx: 0.2989, ry: 0.0938,
            start: 45, sweep: 90 },
        "ok": { kind: "circle", cx: 0.4949, cy: 0.1568, w: 0.3262, h: 0.1024 },
        "back": { kind: "circle", cx: 0.2499, cy: 0.3582, w: 0.3122, h: 0.0980 },
        "mic": { kind: "circle", cx: 0.7318, cy: 0.3590, w: 0.3038, h: 0.0954 },
        "home": { kind: "circle", cx: 0.2478, cy: 0.4859, w: 0.3121, h: 0.0980 },
        "volume_mute": { kind: "circle", cx: 0.7288, cy: 0.4866,
            w: 0.3122, h: 0.0980 },
        "youtube": { kind: "circle", cx: 0.2486, cy: 0.6131, w: 0.3091, h: 0.0970 },
        "netflix": { kind: "circle", cx: 0.7253, cy: 0.6131, w: 0.3091, h: 0.0970 },
        "power": { kind: "circle", cx: 0.2468, cy: 0.7334, w: 0.1752, h: 0.0550 },
        "input_source": { kind: "circle", cx: 0.7277, cy: 0.7341,
            w: 0.1751, h: 0.0550 },
        // 側邊音量搖杆在這張正面圖上只露出右緣一條窄條，按上下兩半畫成膠囊。
        "volume_up": { kind: "rect", cx: 0.9790, cy: 0.2401,
            w: 0.0287, h: 0.0797 },
        "volume_down": { kind: "rect", cx: 0.9790, cy: 0.3174,
            w: 0.0287, h: 0.0748 }
    })
    // 沒有精確鍵形資料時退回熱點框：接近正方形畫圓，長條畫膠囊。
    // aspect 是照片繪製區的高寬比，用來把像素上的圓換算成按寬高歸一化的值。
    function photoKeySpec(buttonId, hx, hy, hw, hh, aspect) {
        const exact = photoKeyShapes[buttonId]
        if (exact)
            return exact
        const round = Math.abs(hw - hh) <= Math.min(hw, hh) * 0.5
        if (round) {
            const side = Math.min(hw, hh * (aspect || 1))
            return { kind: "circle", cx: hx, cy: hy,
                w: side, h: side / (aspect || 1) }
        }
        return { kind: "rect", cx: hx, cy: hy, w: hw, h: hh }
    }
    // 設計稿 .board：高 448，卡片 300×56，行距 64，中間 .stage 140 寬。
    readonly property real mappingBoardHeight: 448
    readonly property real mappingCardWidth: 300
    readonly property real mappingCardHeight: 56
    readonly property real mappingRowPitch: 64
    readonly property real mappingPhotoColumnWidth: 140
    readonly property real mappingKeyLabelWidth: 36
    // 選取某個按鍵後右側滑出的動作面板寬度；面板開啟時板上的卡片和
    // 連線一起收起，實物圖退到剩下的區域裡居中，模仿 Logi Options+。
    readonly property real mappingPanelWidth: 420
    readonly property bool mappingPanelOpen: actionEditor.visible
    // 版面配置用的開合開關：面板一發起關閉就算收起，遙控器立刻跟着卡片一起
    // 滑回連線版面配置，不用停在原地等面板滑完那 300ms。點擊判斷仍用
    // mappingPanelOpen（面板還擋在上面時不要響應）。
    readonly property bool mappingPanelExpanded: actionEditor.panelShown
    // 進入 / 結束編輯模式只跑這一條時間線：遙控器、卡片、連線和右側面板
    // 全按同一套節奏走，不再各自為政。
    //   進入：卡片/連線 120ms 快速讓位，遙控器與面板同時滑 300ms；
    //   結束：遙控器與面板同時滑回 300ms，懸浮卡片自己 120ms 收起，
    //         卡片/連線等它收完（140ms）再花 260ms 漸顯，兩段不重疊。
    readonly property int editSlideDuration: 300
    readonly property int editFadeOutDuration: 120
    readonly property int editFadeInDelay: 140
    readonly property int editFadeInDuration: 260
    states: [
        State {
            name: "editing"
            when: root.mappingPanelExpanded
            PropertyChanges { target: leftSideCards; opacity: 0 }
            PropertyChanges { target: rightSideCards; opacity: 0 }
            PropertyChanges { target: mappingLines; opacity: 0 }
            PropertyChanges { target: activeMappingLine; opacity: 0 }
            PropertyChanges { target: panelShift; x: photoSidebar.panelShiftX }
        }
    ]
    transitions: [
        Transition {
            to: "editing"
            ParallelAnimation {
                NumberAnimation {
                    target: leftSideCards; property: "opacity"
                    duration: root.editFadeOutDuration
                    easing.type: Easing.OutQuad
                }
                NumberAnimation {
                    target: rightSideCards; property: "opacity"
                    duration: root.editFadeOutDuration
                    easing.type: Easing.OutQuad
                }
                NumberAnimation {
                    target: mappingLines; property: "opacity"
                    duration: root.editFadeOutDuration
                    easing.type: Easing.OutQuad
                }
                NumberAnimation {
                    target: activeMappingLine; property: "opacity"
                    duration: root.editFadeOutDuration
                    easing.type: Easing.OutQuad
                }
                NumberAnimation {
                    target: panelShift; property: "x"
                    duration: root.editSlideDuration
                    easing.type: Easing.OutCubic
                }
            }
        },
        Transition {
            from: "editing"
            ParallelAnimation {
                NumberAnimation {
                    target: panelShift; property: "x"
                    duration: root.editSlideDuration
                    easing.type: Easing.OutCubic
                }
                SequentialAnimation {
                    PauseAnimation { duration: root.editFadeInDelay }
                    ParallelAnimation {
                        NumberAnimation {
                            target: mappingLines; property: "opacity"
                            duration: root.editFadeInDuration
                            easing.type: Easing.OutCubic
                        }
                        NumberAnimation {
                            target: activeMappingLine; property: "opacity"
                            duration: root.editFadeInDuration
                            easing.type: Easing.OutCubic
                        }
                        NumberAnimation {
                            target: leftSideCards; property: "opacity"
                            duration: root.editFadeInDuration
                            easing.type: Easing.OutCubic
                        }
                        NumberAnimation {
                            target: rightSideCards; property: "opacity"
                            duration: root.editFadeInDuration
                            easing.type: Easing.OutCubic
                        }
                    }
                }
            }
        }
    ]
    // 提示提示氣泡與其他頁面統一：同樣距內容區底部 16，浮在底部那一行上。
    readonly property real messageBubbleHeight: 26
    property var backTabTarget: null
    property var tabTarget: null
    property string winuhidDriverMessage: ""
    property string mappingMessage: ""
    // 匯入 / 匯出彈出視窗的結果提示（成功或失敗原因）。
    property string mappingBundleMessage: ""
    // 拖曳進來的設定檔路徑，等確認後再真正寫入。
    property string pendingImportFile: ""
    // 匯入 / 匯出只作用於按鍵頁目前編輯的這份版面配置。
    readonly property string mappingBundleTargetName:
        SettingsController.mappingEditTarget.length > 0
            ? (SettingsController.mappingEditTargetLabel || qsTr("这个应用"))
            : qsTr("全局布局")
    // 快捷鍵錄入彈出視窗的上下文：哪一行、哪個手勢、是否回填到編輯器控件。
    property int shortcutRecorderRowIndex: -1
    property string shortcutRecorderTrigger: "single_click"
    // 「啟動應用程式」選擇應用程式的上下文：只回填用戶點的那一行。
    property int appPickerRowIndex: -1
    property string appPickerTrigger: "single_click"
    property int macroPickerRowIndex: -1
    property string macroPickerTrigger: "single_click"
    readonly property var firstFocusItem: mappingAppsBar
    readonly property var lastFocusItem: driverManagerButton
    readonly property bool hasPendingEditorDraft:
        actionEditor.visible && actionEditor.draftDirty

    function commitPendingEditorDraft() {
        if (!actionEditor.visible)
            return true
        return actionEditor.saveDraft()
    }

    function discardPendingEditorDraft() {
        if (actionEditor.visible)
            actionEditor.close()
    }

    // 換頁時只把編輯面板藏起來：不改面板開合狀態，遙控器位置、卡片和連線
    // 全部保持原樣，切回來原樣開啟，整頁不會因為換頁播放任何動畫。
    function hideEditorForPageSwitch() {
        if (!actionEditor.visible)
            return
        panelCloseTimer.stop()
        actionEditor.hiddenByPageSwitch = true
        actionEditor.visible = false
    }

    function settleInputUiAfterStop() {
        if (shortcutRecorder.visible && !SettingsController.hotkeyCaptureActive)
            shortcutRecorder.finishClose()
    }

    function prepareForLifecyclePrompt() {
        if (!shortcutRecorder.visible)
            return true
        return shortcutRecorder.requestClose()
    }

    onWidthChanged: scheduleConnectorRepaint()
    onHeightChanged: scheduleConnectorRepaint()
    Component.onCompleted: {
        scheduleConnectorRepaint()
        // 頁面一創建就把應用程式欄的清單讀出來，否則冷啟動後必須先開啟「語音」頁的
        // 設定管理彈出視窗才會填充，按鍵對應頁會一直只有「全域」和「+」。
        SettingsController.refreshMappingApps()
    }

    // 編輯面板是非模態 Popup，但它一開啟，Qt 的 Overlay 層就會吞掉頁面
    // 區域的 hover 事件（offscreen 探針實測：面板開啟時照片熱區的
    // HoverHandler 收不到懸浮事件，掛在 Overlay 上的 MouseArea 也一樣收
    // 不到——事件被 Popup 的事件篩選器重定向後就不再向普通 item 傳遞）。
    // QML 層無解，改由 qt_settings_app 的視窗級事件篩選器在面板開啟期間
    // 把滑鼠位置寫進 editorHoverScenePos，頁面用熱區矩形自己算命中；滑鼠
    // 離開視窗或面板關閉時篩選器寫入負坐標/頁面自行清除。面板關閉時的
    // hover 仍走熱區自己的 HoverHandler（連線模式的小圓點不受影響）。
    property string editorHoverButtonId: ""
    // 編輯面板開啟期間由視窗事件篩選器寫入的滑鼠位置（視窗坐標）；x < 0
    // 表示清除懸浮狀態。
    property point editorHoverScenePos: Qt.point(-1, -1)
    onEditorHoverScenePosChanged: {
        if (editorHoverScenePos.x < 0)
            editorHoverButtonId = ""
        else
            editorHoverButtonId = editorHoverButtonAt(
                editorHoverScenePos.x, editorHoverScenePos.y)
    }
    // 面板關閉後清掉殘留的懸浮高亮（篩選器在面板關閉後不再寫入）。
    onMappingPanelOpenChanged: if (!mappingPanelOpen) editorHoverButtonId = ""
    // 編輯狀態結束、回到連線頁面：持續偵測隨之自動結束。
    onMappingPanelExpandedChanged: if (!mappingPanelExpanded
            && SettingsController.keyDetectionActive)
        SettingsController.stopKeyDetection()
    function editorHoverButtonAt(sceneX, sceneY) {
        for (let i = 0; i < photoHotspotRepeater.count; ++i) {
            const item = photoHotspotRepeater.itemAt(i)
            if (!item)
                continue
            // mapFromItem(null, ...) 是 QML 裡唯一的場景坐標換算入口
            // （Item 的 mapFromScene/mapToScene 不是 QML 可呼叫方法）。
            const p = item.mapFromItem(null, sceneX, sceneY)
            if (p.x >= 0 && p.y >= 0 && p.x <= item.width
                    && p.y <= item.height)
                return item.buttonId
        }
        return ""
    }

    // 跟隨滑鼠的懸浮卡片只在編輯狀態出現；連線狀態不顯示任何卡片。
    // 卡片裡一行手勢的顯示文字：有備註就顯示備註（與按鍵卡片一致），
    // 未設定的返回空串，由卡片統一顯示灰色的「未設定」。
    function photoHoverText(bindingText, noteText) {
        const binding = (bindingText || "").trim()
        if (binding.length === 0 || binding === "未设置" || binding === qsTr("未设置"))
            return ""
        const note = (noteText || "").trim()
        if (note.length > 0 && note !== "未命名" && note !== qsTr("未命名"))
            return note
        return qsTr(SettingsController.formatActionText(binding))
    }

    // 同一幀內的多次幾何變化合並成一次重繪；連線畫布尺寸固定，
    // 拖視窗時只平移，重繪只在真正影響連線形狀的變化時才有意義。
    property string connectorSignature: ""

    function paintConnectorsNow() {
        if (!mappingLinesCanvas || !activeMappingLineCanvas)
            return
        // 拖視窗時卡片和照片一起平移，連線在畫布內的形狀不變——跳過重繪。
        const signature = connectorShapeSignature()
        if (signature === connectorSignature)
            return
        connectorSignature = signature
        mappingLinesCanvas.requestPaint()
        activeMappingLineCanvas.requestPaint()
    }

    function connectorShapeSignature() {
        const parts = [mappingLinesCanvas.width, mappingLinesCanvas.height,
            SettingsController.selectedButtonId, tokens ? tokens.darkMode : ""]
        for (let i = 0; i < ButtonMappingModel.rowCount(); i++) {
            const hotspot = photoHotspotRepeater.itemAt(i)
            if (!hotspot)
                continue
            const card = isLeftButton(hotspot.buttonId)
                ? leftCardRepeater.itemAt(i) : rightCardRepeater.itemAt(i)
            const route = connectorRoute(card, hotspot, mappingLinesCanvas)
            if (route && card.visible && hotspot.visible)
                parts.push(Math.round(route.startX * 4), Math.round(route.startY * 4),
                    Math.round(route.endX * 4), Math.round(route.endY * 4))
        }
        return parts.join(",")
    }

    function scheduleConnectorRepaint() {
        // 面板展開時連線整體淡出、實物圖正在滑動：這段時間不用重畫，
        // 免得動畫每幀都重建 Canvas 紋理。面板一發起關閉（expanded 變
        // false）就正常重畫，遙控器滑回的最後每一幀都跟着走。
        if (root.mappingPanelExpanded)
            return
        Qt.callLater(root.paintConnectorsNow)
    }

    function isLeftButton(buttonId) {
        return leftButtonIds.indexOf(buttonId) >= 0
    }

    // 面板開着時切換了應用程式：用新應用程式的對應把同一顆按鍵的面板內容重新整理一遍，
    // 不用再點一次這顆按鍵。
    function refreshOpenEditor() {
        if (!actionEditor.visible || actionEditor.rowIndex < 0)
            return
        const buttonId = actionEditor.buttonId
        const index = actionEditor.rowIndex
        const card = isLeftButton(buttonId)
            ? leftCardRepeater.itemAt(index) : rightCardRepeater.itemAt(index)
        if (!card)
            return
        actionEditor.openForRow(
            index, buttonId, shortButtonName(buttonId),
            card.actionText, card.doubleClickText, card.longPressText,
            card.singleNote, card.doubleNote, card.longNote)
    }

    // 偵測到真實按鍵後，編輯狀態下直接切到那顆鍵的編輯面板（不用再手點
    // 一次）；連線狀態只高亮，保持原樣不彈面板。
    function openEditorForDetectedButton(buttonId) {
        if (!root.mappingPanelExpanded || !buttonId)
            return
        if (actionEditor.visible && actionEditor.buttonId === buttonId)
            return
        let hotspot = null
        for (let i = 0; i < photoHotspotRepeater.count; ++i) {
            const item = photoHotspotRepeater.itemAt(i)
            if (item && item.buttonId === buttonId) {
                hotspot = item
                break
            }
        }
        if (!hotspot)
            return
        actionEditor.openForRow(
            hotspot.index, buttonId, shortButtonName(buttonId),
            hotspot.actionText, hotspot.doubleClickText,
            hotspot.longPressText, hotspot.singleNote,
            hotspot.doubleNote, hotspot.longNote)
    }

    function visualRow(buttonId) {
        if (!SettingsController.isRc003Device) {
            const chromeRows = {
                "up": 0, "left": 1, "down": 2,
                "ok": 0, "right": 1, "volume_up": 2, "volume_down": 3,
                "back": 3, "mic": 4, "home": 4, "volume_mute": 5,
                "youtube": 5, "netflix": 6, "power": 6, "input_source": 7
            }
            return chromeRows[buttonId]
        }
        const rows = {
            "power": 0, "up": 1, "left": 2, "back": 3, "home": 4, "menu": 5,
            "mic": 0, "right": 1, "ok": 2, "down": 3,
            "volume_up": 4, "volume_down": 5, "tv": 6
        }
        return rows[buttonId]
    }

    // 卡片縱向位置：稿子左列 top 36+64·row，右列 top 4+64·row。
    function cardY(buttonId) {
        const left = isLeftButton(buttonId)
        const rows = left ? leftButtonIds.length
            : ButtonMappingModel.rowCount() - leftButtonIds.length
        const pitch = Math.min(mappingRowPitch,
            (mappingBoardHeight - mappingCardHeight) / Math.max(1, rows - 1))
        const used = (rows - 1) * pitch + mappingCardHeight
        const top = SettingsController.isRc003Device
            ? (left ? 36 : 4)
            : Math.max(0, (mappingBoardHeight - used) / 2)
        return top + visualRow(buttonId) * pitch
    }

    function connectorControlRadius(startX, endX) {
        // 稿子連線：控制點在起終點水平 ±40。
        return Math.min(40, Math.abs(endX - startX) / 2)
    }

    function connectorStrokeColor(active) {
        if (active)
            return tokens.accent
        return tokens.wire
    }

    function connectorRoute(card, hotspot, coordinateItem) {
        if (!card || !hotspot)
            return null

        const leftSide = root.isLeftButton(hotspot.buttonId)
        const start = card.mapToItem(
            coordinateItem,
            leftSide ? card.width : 0,
            card.height / 2
        )
        const center = hotspot.mapToItem(
            coordinateItem,
            hotspot.width / 2,
            hotspot.height / 2
        )
        // Both profiles end the connector on the marker center, so the line
        // and the dot always meet on the key itself.
        const endX = center.x
        const endY = center.y
        const direction = leftSide ? 1 : -1
        // Both profiles use one uninterrupted cubic over the full endpoint
        // span, with horizontal tangents. Do not squeeze its bend into a gutter.
        const controlRadius = root.connectorControlRadius(start.x, endX)
        const control1X = start.x + direction * controlRadius
        const control1Y = start.y
        const control2X = endX - direction * controlRadius
        const control2Y = endY
        return {
            startX: start.x,
            startY: start.y,
            control1X: control1X,
            control1Y: control1Y,
            control2X: control2X,
            control2Y: control2Y,
            endX: endX,
            endY: endY
        }
    }

    function paintConnectors(canvas, activeOnly) {
        const ctx = canvas.getContext("2d")
        ctx.reset()
        for (let i = 0; i < ButtonMappingModel.rowCount(); i++) {
            const leftCard = leftCardRepeater.itemAt(i)
            const rightCard = rightCardRepeater.itemAt(i)
            const hotspot = photoHotspotRepeater.itemAt(i)
            const buttonId = hotspot ? hotspot.buttonId : ""
            const active = SettingsController.selectedButtonId === buttonId
            if (active !== activeOnly)
                continue
            const card = root.isLeftButton(buttonId) ? leftCard : rightCard
            if (!card || !hotspot || !card.visible || !hotspot.visible)
                continue
            const route = root.connectorRoute(card, hotspot, canvas)
            if (!route)
                continue
            ctx.beginPath()
            ctx.lineCap = "round"
            ctx.lineJoin = "round"
            ctx.moveTo(route.startX, route.startY)
            ctx.bezierCurveTo(
                route.control1X,
                route.control1Y,
                route.control2X,
                route.control2Y,
                route.endX,
                route.endY
            )
            ctx.strokeStyle = root.connectorStrokeColor(active)
            ctx.globalAlpha = active ? 0.55 : 0.7
            ctx.lineWidth = active ? 1.5 : 1
            ctx.stroke()
            ctx.globalAlpha = 1

            // 稿子 .hs 熱點圓點（選取光暈由 photoHotspotMarker 繪製）。
            ctx.beginPath()
            ctx.arc(route.endX, route.endY, active ? 3 : 2.25, 0, Math.PI * 2)
            ctx.fillStyle = active ? Qt.rgba(1, 1, 1, 0.85) : Qt.rgba(1, 1, 1, 0.55)
            ctx.fill()
            ctx.lineWidth = active ? 1.25 : 0.75
            ctx.strokeStyle = active
                ? Qt.rgba(tokens.accent.r, tokens.accent.g, tokens.accent.b, 0.8)
                : Qt.rgba(0, 0, 0, 0.35)
            ctx.stroke()
        }
    }

    function shortButtonName(buttonId) {
        const names = {
            "power": qsTr("电源"), "up": qsTr("上"), "left": qsTr("左"),
            "back": qsTr("返回"), "home": qsTr("主页"), "menu": qsTr("菜单"),
            "mic": qsTr("语音"), "right": qsTr("右"), "ok": qsTr("确定"),
            "down": qsTr("下"), "volume_up": "+", "volume_down": "−", "tv": "TV"
        }
        const chromeNames = { "volume_mute": qsTr("静音"), "youtube": "YT",
            "netflix": "NF", "input_source": qsTr("信源") }
        return names[buttonId] || chromeNames[buttonId] || buttonId
    }

    function openShortcutRecorder(buttonId, rowIndex, trigger) {
        shortcutRecorderRowIndex = rowIndex
        shortcutRecorderTrigger = trigger || "single_click"
        shortcutRecorder.openRecorder()
    }

    function applyShortcutRecorderChord(chord) {
        actionEditor.applyCapturedShortcut(
            shortcutRecorderRowIndex, shortcutRecorderTrigger,
            SettingsController.formatActionText(chord))
    }

    function openApplicationPicker(rowIndex, trigger, currentText) {
        appPickerRowIndex = rowIndex
        appPickerTrigger = trigger || "single_click"
        // 這一行存的就是全部記憶：改成別的動作後文本變了，勾選自然也消失。
        launchAppPickerDialog.selectedProcess =
            SettingsController.applicationLaunchTarget(currentText)
        launchAppPickerDialog.open()
    }

    function applyPickedApplication(process) {
        actionEditor.applyPickedApplication(
            appPickerRowIndex, appPickerTrigger, process)
        launchAppPickerDialog.close()
    }

    function openMacroPicker(rowIndex, trigger, currentText) {
        macroPickerRowIndex = rowIndex
        macroPickerTrigger = trigger || "single_click"
        macroEditorDialog.openPicker(
            SettingsController.keyboardMacroIdFromText(currentText))
    }

    function applyPickedMacro(macroId) {
        actionEditor.applyPickedMacro(
            macroPickerRowIndex, macroPickerTrigger, macroId)
    }

    Timer {
        interval: 100
        repeat: true
        running: SettingsController.keyDetectionActive
        onTriggered: SettingsController.pollKeyDetectionBridge()
    }

    Connections {
        target: ButtonMappingModel
        function onDataChanged() {
            root.scheduleConnectorRepaint()
        }
    }

    SettingsDialog {
        id: restoreMappingDefaultsDialog
        tokens: root.tokens
        preferredWidth: 340 + tokens.dialogPadding * 2
        objectName: "restoreMappingDefaultsDialog"
        title: qsTr("恢复默认？")
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Ok | Dialog.Cancel
        onAccepted: SettingsController.restoreMappingDefaults()

        // 只重置目前選取的那份版面配置（應用程式版面配置或全域），提示文案跟着所選走。
        readonly property bool resetsGlobalLayout:
            SettingsController.mappingEditTarget.length === 0
        readonly property string resetTargetName:
            SettingsController.mappingEditTargetLabel.length > 0
                ? SettingsController.mappingEditTargetLabel
                : qsTr("当前应用")

        UiLabel {
            tokens: root.tokens
            kind: bodyKind
            width: 340
            wrapMode: Text.WordWrap
            text: restoreMappingDefaultsDialog.resetsGlobalLayout
                ? qsTr("这会把全局布局的 %1 个按键恢复为内置映射，并立即自动保存。各应用自己的布局不受影响。")
                    .arg(SettingsController.isRc003Device ? 13 : 15)
                : qsTr("这会把「%1」布局的 %2 个按键恢复为内置映射，并立即自动保存。全局布局和其它应用不受影响。")
                    .arg(restoreMappingDefaultsDialog.resetTargetName)
                    .arg(SettingsController.isRc003Device ? 13 : 15)
        }
    }

    // 匯入 / 匯出：預設匯出完整設定備份（含按鍵、鍵盤巨集、常用字字典、語音設定與選配 API 金鑰），
    // 亦可切換為僅匯出目前單一按鍵版面；匯入時自動辨識完整備份或舊版單頁按鍵檔。
    SettingsDialog {
        id: mappingBundleDialog
        objectName: "mappingBundleDialog"
        tokens: root.tokens
        preferredWidth: 420 + tokens.dialogPadding * 2
        title: qsTr("导入 / 导出配置")
        closeButtonObjectName: "mappingBundleCloseButton"
        property bool exportFullBackup: true
        property bool includeApiKeyInBackup: true
        // 每次開啟只顯示本次操作的結果，別把上次的提示帶進來。
        onOpened: root.mappingBundleMessage = ""

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingMedium

            UiLabel {
                tokens: root.tokens
                kind: bodyKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: mappingBundleDialog.exportFullBackup
                    ? qsTr("完整備份模式：一次匯出所有按鍵對應、鍵盤巨集、常用字字典、語音設定與外觀主題。將匯出的 hibiki-backup.json 放到新版可攜版資料夾內（Hibiki-Remote.exe 旁或 data\\ 內），啟動新版就會自動匯入全部設定！")
                    : qsTr("当前操作的是「%1」：导出只写这一份布局的按键映射，导入只用文件里的映射替换它。其它布局不受影响。")
                        .arg(root.mappingBundleTargetName)
            }

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: backupOptionsCol.implicitHeight + 20
                radius: root.tokens.cornerRadiusControl
                color: root.tokens.surfaceMuted
                border.width: root.tokens.hairlineWidth
                border.color: root.tokens.line

                ColumnLayout {
                    id: backupOptionsCol
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        UiLabel {
                            tokens: root.tokens
                            kind: bodyKind
                            Layout.fillWidth: true
                            text: qsTr("完整設定備份（含巨集、字典與語音設定）")
                        }
                        CompactSwitch {
                            objectName: "mappingBundleFullBackupSwitch"
                            tokens: root.tokens
                            checked: mappingBundleDialog.exportFullBackup
                            onToggled: mappingBundleDialog.exportFullBackup = checked
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        visible: mappingBundleDialog.exportFullBackup
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            UiLabel {
                                tokens: root.tokens
                                kind: bodyKind
                                Layout.fillWidth: true
                                text: qsTr("一併匯出雲端 AI API 金鑰")
                            }
                            UiLabel {
                                tokens: root.tokens
                                kind: noteKind
                                Layout.fillWidth: true
                                wrapMode: Text.WordWrap
                                text: qsTr("僅限個人換機或升級新版還原使用；切勿將含金鑰的檔案公開分享給他人。")
                            }
                        }
                        CompactSwitch {
                            objectName: "mappingBundleIncludeApiKeySwitch"
                            tokens: root.tokens
                            checked: mappingBundleDialog.includeApiKeyInBackup
                            onToggled: mappingBundleDialog.includeApiKeyInBackup = checked
                        }
                    }
                }
            }

            UiLabel {
                objectName: "mappingBundleMessage"
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                visible: text.length > 0
                text: qsTr(root.mappingBundleMessage)
                textFormat: Text.PlainText
                wrapMode: Text.WrapAnywhere
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                CompactButton {
                    objectName: "mappingBundleExportButton"
                    tokens: root.tokens
                    highlighted: mappingBundleDialog.exportFullBackup
                    text: mappingBundleDialog.exportFullBackup ? qsTr("匯出完整備份…") : qsTr("导出配置…")
                    enabled: !SettingsController.configurationReadOnly
                    onClicked: mappingBundleExportDialog.open()
                }
                CompactButton {
                    objectName: "mappingBundleImportButton"
                    tokens: root.tokens
                    text: qsTr("导入配置…")
                    enabled: !SettingsController.configurationReadOnly
                    onClicked: mappingBundleImportDialog.open()
                }
                Item { Layout.fillWidth: true }
                CompactButton {
                    objectName: "mappingBundleDoneButton"
                    tokens: root.tokens
                    flat: true
                    text: qsTr("关闭")
                    onClicked: mappingBundleDialog.close()
                }
            }
        }
    }

    // 視窗層的拖放區接到檔案後交給這裡處理：先驗證擴展名，再彈確認窗。
    function handleImportDrop(drop) {
        if (!drop.hasUrls || drop.urls.length === 0) {
            drop.accepted = false
            return
        }
        const path = drop.urls[0].toString()
        drop.acceptProposedAction()
        if (!/\.json$/i.test(path)) {
            root.mappingMessage = qsTr("只能导入 .json 配置文件")
            return
        }
        root.pendingImportFile = path
        mappingImportConfirmDialog.open()
    }

    SettingsDialog {
        id: mappingImportConfirmDialog
        objectName: "mappingImportConfirmDialog"
        tokens: root.tokens
        preferredWidth: 380 + tokens.dialogPadding * 2
        title: qsTr("导入按键配置")
        closeButtonObjectName: "mappingImportConfirmCloseButton"

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingLarge

            UiLabel {
                objectName: "mappingImportConfirmMessage"
                tokens: root.tokens
                kind: bodyKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("导入会用文件里的按键映射覆盖「%1」当前的配置，原有按键映射将被替换，其它布局不受影响。")
                    .arg(root.mappingBundleTargetName)
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                Item { Layout.fillWidth: true }
                CompactButton {
                    objectName: "mappingImportConfirmCancelButton"
                    tokens: root.tokens
                    flat: true
                    text: qsTr("取消")
                    onClicked: {
                        root.pendingImportFile = ""
                        mappingImportConfirmDialog.close()
                    }
                }
                CompactButton {
                    objectName: "mappingImportConfirmAcceptButton"
                    tokens: root.tokens
                    text: qsTr("覆盖导入")
                    onClicked: {
                        const path = root.pendingImportFile
                        root.pendingImportFile = ""
                        mappingImportConfirmDialog.close()
                        const result = SettingsController.importMappingTarget(path)
                        root.mappingMessage = String(result.message || "")
                    }
                }
            }
        }
    }

    FileDialog {
        id: mappingBundleExportDialog
        objectName: "mappingBundleExportFileDialog"
        title: mappingBundleDialog.exportFullBackup
            ? qsTr("匯出完整設定備份（建議檔名 hibiki-backup.json）")
            : qsTr("导出「%1」").arg(root.mappingBundleTargetName)
        fileMode: FileDialog.SaveFile
        defaultSuffix: "json"
        nameFilters: [qsTr("配置文件 (*.json)")]
        onAccepted: {
            const result = mappingBundleDialog.exportFullBackup
                ? SettingsController.exportFullSettingsBackup(
                    selectedFile.toString(),
                    mappingBundleDialog.includeApiKeyInBackup)
                : SettingsController.exportMappingTarget(
                    selectedFile.toString())
            root.mappingBundleMessage = String(result.message || "")
        }
    }

    FileDialog {
        id: mappingBundleImportDialog
        objectName: "mappingBundleImportFileDialog"
        title: qsTr("匯入設定檔（支援完整備份或單頁按鍵配置）")
        fileMode: FileDialog.OpenFile
        nameFilters: [qsTr("配置文件 (*.json)")]
        onAccepted: {
            const result = SettingsController.importFullSettingsBackup(
                selectedFile.toString())
            root.mappingBundleMessage = String(result.message || "")
        }
    }

    // Deleting an application layout is destructive and one stray click on the
    // chip's "×" used to remove it instantly, so ask first.
    SettingsDialog {
        id: removeMappingAppConfirmDialog
        tokens: root.tokens
        objectName: "removeMappingAppConfirmDialog"
        title: qsTr("移除应用程序？")
        width: Math.min(430, root.width - 28)
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Ok | Dialog.Cancel
        property string pendingProfileId: ""
        property string pendingProfileName: ""
        onAccepted: {
            const result = SettingsController.removeMappingAppProfile(
                removeMappingAppConfirmDialog.pendingProfileId)
            root.mappingMessage = result.message
        }

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingLarge
            UiLabel {
                tokens: root.tokens
                kind: bodyKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("这会删除“%1”的按键布局，删除后无法撤销。全局布局和其他应用程序不受影响。")
                    .arg(removeMappingAppConfirmDialog.pendingProfileName)
            }
        }
    }

    SettingsDialog {
        id: pluginAppLockedDialog
        tokens: root.tokens
        objectName: "pluginAppLockedDialog"
        title: qsTr("无法删除")
        width: Math.min(430, root.width - 28)
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Ok

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingLarge
            UiLabel {
                tokens: root.tokens
                kind: bodyKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("这是插件自带的应用程序，不能删除。断开插件后它会自动移除，已保存的按键配置会保留。")
            }
        }
    }

    SettingsDialog {
        id: winuhidInstallConfirmDialog
        tokens: root.tokens
        preferredWidth: 340 + tokens.dialogPadding * 2
        objectName: "winuhidInstallConfirmDialog"
        title: qsTr("安装驱动？")
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Ok | Dialog.Cancel
        onAccepted: {
            const result = SettingsController.installWinUHidDriver()
            root.winuhidDriverMessage = result.message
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
        id: interceptionInstallConfirmDialog
        tokens: root.tokens
        preferredWidth: 340 + tokens.dialogPadding * 2
        objectName: "interceptionInstallConfirmDialog"
        title: qsTr("安装驱动？")
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Ok | Dialog.Cancel
        onAccepted: {
            const result = SettingsController.installInterceptionDriver()
            root.winuhidDriverMessage = result.message
        }

        UiLabel {
            tokens: root.tokens
            kind: bodyKind
            width: 340
            wrapMode: Text.WordWrap
            text: qsTr("安装需要管理员权限，软件只会启动随包附带的安装程序，绝不会静默安装。确定现在安装吗？")
        }
    }

    // 驅動程式管理：兩種驅動程式都列在這裡，裝哪種、裝幾種、什麼時候卸都交給用戶決定。
    SettingsDialog {
        id: driverManagerDialog
        tokens: root.tokens
        preferredWidth: 440 + tokens.dialogPadding * 2
        objectName: "driverManagerDialog"
        title: qsTr("输入驱动管理")
        modal: true
        anchors.centerIn: parent
        standardButtons: Dialog.Ok

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingLarge

            UiLabel {
                tokens: root.tokens
                kind: bodyKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("两种驱动只能安装其一，不能同时安装；都不安装时，沿用系统原生按键发送方式。安装后可随时在此卸载。")
            }

            UiLabel {
                objectName: "driverManagerMessage"
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                visible: root.winuhidDriverMessage.length > 0
                text: qsTr(root.winuhidDriverMessage)
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: root.tokens.hairlineWidth
                color: root.tokens.line
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                RowLayout {
                    Layout.fillWidth: true
                    spacing: root.tokens.spacingSmall

                    UiLabel {
                        tokens: root.tokens
                        kind: bodyKind
                        Layout.alignment: Qt.AlignTop
                        text: qsTr("WinUHid 虚拟键盘")
                        font.weight: Font.Normal
                    }
                    Rectangle {
                        id: recommendedBadge
                        objectName: "driverManagerWinUHidRecommended"
                        // 和左側標題一樣按行頂對齊；高度只取文字墨跡加 2px 內邊距，
                        // 文字再上移到墨跡頂邊，避免下方留出空白。
                        Layout.alignment: Qt.AlignTop
                        Layout.preferredHeight: implicitHeight
                        readonly property int glyphPadding: 2
                        readonly property rect glyphRect:
                            recommendedBadgeMetrics.tightBoundingRect(recommendedLabel.text)
                        radius: 4
                        color: root.tokens.accentSoft
                        border.width: root.tokens.hairlineWidth
                        border.color: root.tokens.line
                        implicitWidth: recommendedLabel.implicitWidth + root.tokens.spacingSmall * 2
                        implicitHeight: Math.ceil(glyphRect.height + glyphPadding * 2)

                        FontMetrics {
                            id: recommendedBadgeMetrics
                            font: recommendedLabel.font
                        }

                        UiLabel {
                            id: recommendedLabel
                            tokens: root.tokens
                            kind: noteKind
                            x: Math.round((recommendedBadge.width - width) / 2)
                            y: Math.round(recommendedBadge.glyphPadding
                                - (recommendedBadgeMetrics.ascent + recommendedBadge.glyphRect.y))
                            color: root.tokens.textPrimary
                            text: qsTr("推荐")
                        }
                    }
                    UiLabel {
                        objectName: "driverManagerWinUHidState"
                        tokens: root.tokens
                        kind: noteKind
                        Layout.alignment: Qt.AlignTop
                        text: SettingsController.winuhidDriverInstalled
                            ? qsTr("已安装") : qsTr("未安装")
                    }
                    Item { Layout.fillWidth: true }
                    CompactButton {
                        objectName: "driverManagerWinUHidButton"
                        tokens: root.tokens
                        compactMinimumWidth: root.tokens.buttonWidth4Chars
                        enabled: SettingsController.winuhidInstallerAvailable
                            && (SettingsController.winuhidDriverInstalled
                                || !SettingsController.interceptionDriverInstalled)
                        text: SettingsController.winuhidDriverInstalled
                            ? qsTr("卸载") : qsTr("安装")
                        onClicked: {
                            if (SettingsController.winuhidDriverInstalled) {
                                const result = SettingsController.uninstallWinUHidDriver()
                                root.winuhidDriverMessage = result.message
                            } else {
                                winuhidInstallConfirmDialog.open()
                            }
                        }
                    }
                }
                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: qsTr("适用：聊天、浏览器、办公等绝大多数常规应用。")
                }
                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: qsTr("优势：不接管物理键盘，外接键盘可正常使用；对安全软件更友好；安装后相当于系统新增一个真实键盘设备。")
                }
                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: qsTr("局限：需管理员权限安装，通常无需重启（系统提示时重启一次即可）；极少数仅识别物理键盘的旧版程序可能收不到按键。")
                }
                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    visible: !SettingsController.winuhidInstallerAvailable
                    text: qsTr(SettingsController.winuhidInstallerUnavailableReason)
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: root.tokens.hairlineWidth
                color: root.tokens.line
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                RowLayout {
                    Layout.fillWidth: true
                    spacing: root.tokens.spacingSmall

                    UiLabel {
                        tokens: root.tokens
                        kind: bodyKind
                        text: qsTr("Interception 键盘过滤驱动")
                        font.weight: Font.Normal
                    }
                    UiLabel {
                        objectName: "driverManagerInterceptionState"
                        tokens: root.tokens
                        kind: noteKind
                        text: SettingsController.interceptionDriverInstalled
                            ? qsTr("已安装") : qsTr("未安装")
                    }
                    Item { Layout.fillWidth: true }
                    CompactButton {
                        objectName: "driverManagerInterceptionButton"
                        tokens: root.tokens
                        compactMinimumWidth: root.tokens.buttonWidth4Chars
                        enabled: SettingsController.interceptionInstallerAvailable
                            && (SettingsController.interceptionDriverInstalled
                                || !SettingsController.winuhidDriverInstalled)
                        text: SettingsController.interceptionDriverInstalled
                            ? qsTr("卸载") : qsTr("安装")
                        onClicked: {
                            if (SettingsController.interceptionDriverInstalled) {
                                const result = SettingsController.uninstallInterceptionDriver()
                                root.winuhidDriverMessage = result.message
                            } else {
                                interceptionInstallConfirmDialog.open()
                            }
                        }
                    }
                }
                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: qsTr("适用：需要按键在所有程序中生效的场景，包括仅识别物理键盘的旧版程序。")
                }
                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: qsTr("优势：兼容范围最广，可覆盖仅识别物理键盘的旧版程序。")
                }
                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: qsTr("局限：属于键盘过滤驱动，需管理员权限安装，安装完成后须重启电脑才会生效；部分安全软件或游戏反作弊可能拦截或告警；少数外设厂商软件可能与其冲突。")
                }
                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    visible: !SettingsController.interceptionInstallerAvailable
                    text: qsTr(SettingsController.interceptionInstallerUnavailableReason)
                }
            }
        }
    }


    // 共享的快捷鍵錄入二級彈出視窗；語音頁復用同一份實作。
    ShortcutRecorderDialog {
        id: shortcutRecorder
        tokens: root.tokens
        onChordAccepted: function(chord) {
            root.applyShortcutRecorderChord(chord)
        }
    }


    component EditorActionCombo: ComboBox {
        id: editorCombo
        property var tokens

        function setEditorValue(value) {
            const display = SettingsController.formatActionText(value)
            currentIndex = -1
            for (let i = 0; i < model.length; ++i) {
                if (SettingsController.formatActionText(String(model[i])) === display) {
                    currentIndex = i
                    break
                }
            }
            editText = display
        }

        editable: true
        onAccepted: actionEditor.validationRequested = true
        selectTextByMouse: true
        implicitHeight: tokens.controlHeight
        leftPadding: 7
        rightPadding: 22
        // 與其他下拉選單清單一致：彈層高度/位置交給 Fluent 樣式（撐滿視窗、超長可捲動）
        font.family: tokens.fontFamily
        font.pixelSize: tokens.fontSizeControl

        // 下拉選單清單寬度按最長選項（含分組標題）自適應，長裝置名不再被省略號截斷。
        readonly property real popupIdealWidth: {
            if (!tokens)
                return editorCombo.width
            const optionModel = editorCombo.model
            if (!optionModel)
                return editorCombo.width
            let widest = 0
            for (let i = 0; i < editorCombo.count; ++i) {
                widest = Math.max(widest, optionMetrics.advanceWidth(
                    SettingsController.formatActionText(String(optionModel[i]))))
                widest = Math.max(widest, groupMetrics.advanceWidth(
                    SettingsController.actionOptionGroupTitle(String(optionModel[i]))))
            }
            return widest
        }

        FontMetrics {
            id: optionMetrics
            font.family: tokens ? tokens.fontFamily : (SettingsController.uiLanguage === "zh_CN" ? "Microsoft YaHei UI" : (SettingsController.uiLanguage === "ja" ? "Yu Gothic UI" : (SettingsController.uiLanguage === "en" ? "Segoe UI" : "Microsoft JhengHei UI")))
            font.pixelSize: tokens ? tokens.fontSizeControl : 13
        }

        FontMetrics {
            id: groupMetrics
            font.family: tokens ? tokens.fontFamily : (SettingsController.uiLanguage === "zh_CN" ? "Microsoft YaHei UI" : (SettingsController.uiLanguage === "ja" ? "Yu Gothic UI" : (SettingsController.uiLanguage === "en" ? "Segoe UI" : "Microsoft JhengHei UI")))
            font.pixelSize: tokens ? tokens.fontSizeTiny : 11
        }

        Binding {
            target: editorCombo.popup
            property: "width"
            value: Math.max(editorCombo.width, editorCombo.popupIdealWidth + 30)
        }

        // 可編輯 ComboBox 的彈層預設用「緊貼輸入框展開」的背景圖（頂部直角），
        // 這裡換成普通 ComboBox 的彈層背景，四角才都是圓角，與裝置下拉選單一致。
        popup.background: Fluent.StyleImage {
            imageConfig: Fluent.Config.controls.popup["normal"].background
        }

        indicator: DropDownIndicator {
            x: editorCombo.width - width - 7
            y: (editorCombo.height - height) / 2
            indicatorColor: editorCombo.enabled
                ? tokens.textSecondary : tokens.disabledText
        }

        background: Rectangle {
            radius: tokens.cornerRadiusControl
            color: tokens.fieldBackground
            border.width: tokens.hairlineWidth
            border.color: editorCombo.activeFocus ? tokens.accent : tokens.border
        }

        delegate: ItemDelegate {
            id: optionDelegate
            readonly property string groupTitle:
                SettingsController.actionOptionGroupTitle(String(modelData))
            readonly property bool startsGroup:
                groupTitle.length > 0 && (index === 0 ||
                groupTitle !== SettingsController.actionOptionGroupTitle(
                    String(editorCombo.model[index - 1])))
            readonly property int groupHeaderHeight: startsGroup
                ? Math.ceil(tokens.fontSizeTiny) + tokens.spacingMedium : 0
            objectName: editorCombo.objectName + "_option_" + index
            width: ListView.view ? ListView.view.width : editorCombo.width
            height: tokens.controlHeight + groupHeaderHeight
            topPadding: groupHeaderHeight
            bottomPadding: 0
            leftPadding: 7
            rightPadding: 7
            highlighted: editorCombo.highlightedIndex === index
            contentItem: Label {
                text: qsTr(SettingsController.formatActionText(String(modelData)))
                color: tokens.textPrimary
                font.family: tokens.fontFamily
                font.pixelSize: tokens.fontSizeControl
                font.weight: Font.Normal
                verticalAlignment: Text.AlignVCenter
                elide: Text.ElideRight
            }
            background: Item {
                // 行底鋪滿整行（含分組標題區），與 SelectionComboBox 的行底一致，
                // 否則分組標題區會露出彈層自身的深色底，形成深色橫帶
                Rectangle {
                    anchors.fill: parent
                    color: optionDelegate.highlighted
                        ? tokens.accentSoft : tokens.surface
                }
                Rectangle {
                    visible: optionDelegate.startsGroup
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    height: tokens.hairlineWidth
                    color: tokens.border
                }
                Label {
                    visible: optionDelegate.startsGroup
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.leftMargin: 7
                    anchors.rightMargin: 7
                    anchors.topMargin: 1
                    height: optionDelegate.groupHeaderHeight - 1
                    text: qsTr(optionDelegate.groupTitle)
                    color: tokens.textSecondary
                    font.family: tokens.fontFamily
                    font.pixelSize: tokens.fontSizeTiny
                    font.weight: Font.Normal
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                }
            }
            MouseArea {
                visible: optionDelegate.startsGroup
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                height: optionDelegate.groupHeaderHeight
                acceptedButtons: Qt.LeftButton
            }
            Accessible.name: qsTr(SettingsController.formatActionText(String(modelData)))
        }
    }

    component InjectModeCombo: ComboBox {
        id: injectCombo
        property var tokens

        function syncFromMode(mode) {
            currentIndex = -1
            for (let i = 0; i < model.length; ++i) {
                if (String(model[i].value) === String(mode)) {
                    currentIndex = i
                    break
                }
            }
        }

        editable: false
        implicitHeight: tokens.controlHeight
        leftPadding: 7
        rightPadding: 22
        font.family: tokens.fontFamily
        font.pixelSize: tokens.fontSizeControl
        displayText: currentIndex >= 0 && currentIndex < model.length
            ? qsTr(String(model[currentIndex].label)) : ""

        // 下拉選單清單寬度按最長選項自適應，長模式名不再被省略號截斷。
        readonly property real popupIdealWidth: {
            if (!tokens)
                return injectCombo.width
            const optionModel = injectCombo.model
            if (!optionModel)
                return injectCombo.width
            let widest = 0
            for (let i = 0; i < injectCombo.count; ++i) {
                const option = optionModel[i]
                widest = Math.max(widest, optionMetrics.advanceWidth(
                    option ? qsTr(String(option.label)) : ""))
            }
            return widest
        }

        FontMetrics {
            id: optionMetrics
            font.family: tokens ? tokens.fontFamily : (SettingsController.uiLanguage === "zh_CN" ? "Microsoft YaHei UI" : (SettingsController.uiLanguage === "ja" ? "Yu Gothic UI" : (SettingsController.uiLanguage === "en" ? "Segoe UI" : "Microsoft JhengHei UI")))
            font.pixelSize: tokens ? tokens.fontSizeControl : 13
        }

        Binding {
            target: injectCombo.popup
            property: "width"
            value: Math.max(injectCombo.width, injectCombo.popupIdealWidth + 30)
        }

        indicator: DropDownIndicator {
            x: injectCombo.width - width - 7
            y: (injectCombo.height - height) / 2
            indicatorColor: injectCombo.enabled
                ? tokens.textSecondary : tokens.disabledText
        }

        background: Rectangle {
            radius: tokens.cornerRadiusControl
            color: tokens.fieldBackground
            border.width: tokens.hairlineWidth
            border.color: injectCombo.activeFocus ? tokens.accent : tokens.border
        }

        delegate: ItemDelegate {
            id: injectOptionDelegate
            readonly property var option: modelData
            readonly property bool unavailable: option && (option.available === false
                || actionEditor.isModeBlocked(String(option.value)))
            objectName: injectCombo.objectName + "_option_" + index
            width: ListView.view ? ListView.view.width : injectCombo.width
            height: tokens.controlHeight
            leftPadding: 7
            rightPadding: 7
            // 用不了的模式直接點不動，不彈任何解釋。
            enabled: !unavailable
            highlighted: injectCombo.highlightedIndex === index
            contentItem: Label {
                text: injectOptionDelegate.option
                    ? qsTr(String(injectOptionDelegate.option.label)) : ""
                color: injectOptionDelegate.unavailable
                    ? tokens.disabledText : tokens.textPrimary
                font.family: tokens.fontFamily
                font.pixelSize: tokens.fontSizeControl
                font.weight: Font.Normal
                verticalAlignment: Text.AlignVCenter
                elide: Text.ElideRight
            }
            background: Rectangle {
                color: injectOptionDelegate.highlighted
                    ? tokens.accentSoft : tokens.surface
            }
            Accessible.name: contentItem.text
        }
    }

    Dialog {
        id: actionEditor
        objectName: "actionEditorDialog"
        // 不再居中彈出視窗：改成貼在按鍵板右側的抽屜面板，選取按鍵後從右邊滑入，
        // 同時板上的卡片與連線收起、實物圖左移（模仿 Logi Options+）。
        modal: false
        popupType: Popup.Item
        // 不指定 parent：Item 型彈層預設掛在頁面根 Item 上，坐標就是頁面可視區的
        // 坐標；按鍵板的幾何也換算到同一坐標系裡，否則會差出頂欄那一截。
        readonly property real viewportWidth: parent ? parent.width : root.width
        readonly property real viewportHeight: parent ? parent.height : root.height
        readonly property rect boardRect: mappingList.mapToItem(
            actionEditor.parent, 0, 0, mappingList.width, mappingList.height)
        // 貼着按鍵板的高度，但不超過視窗可視高度（小視窗時頁面會捲動）。
        readonly property real panelHeight: Math.max(240, Math.min(
            mappingList.height, viewportHeight))
        y: Math.max(0, Math.min(boardRect.y, viewportHeight - panelHeight))
        height: panelHeight
        width: root.mappingPanelWidth
        property bool panelShown: false
        // 切到別的頁面只是把面板藏起來，回到按鍵頁時按離開前的樣子恢復。
        property bool hiddenByPageSwitch: false
        // 彈出/收起的位置由下面的滑動控制；Fluent 樣式自帶的進出淡入淡出會
        // 讓面板在關閉後還殘留在畫面上約 167ms，切頁時會閃在別的頁面上。
        enter: Transition {}
        exit: Transition {}
        // 貼着按鍵板右邊緣；收起時推到視窗右側外面。
        x: panelShown
            ? Math.min(boardRect.x + boardRect.width, viewportWidth) - width
            : viewportWidth
        Behavior on x {
            // 和遙控器的側移同一時長/緩動，滑入滑出是一體的。
            NumberAnimation {
                duration: root.editSlideDuration
                easing.type: Easing.OutCubic
            }
        }
        readonly property string headerText: buttonName.length > 0
            ? qsTr("编辑：") + qsTr(buttonName)
            : qsTr("编辑")
        title: headerText
        standardButtons: Dialog.NoButton
        leftPadding: tokens.dialogPadding
        rightPadding: tokens.dialogPadding
        topPadding: 0
        bottomPadding: tokens.dialogPadding
        leftInset: 0
        rightInset: 0
        topInset: 0
        bottomInset: 0
        closePolicy: Popup.CloseOnEscape

        // 關閉走一次滑出動畫：先把面板推出右側，等動畫結束再真正 close()。
        Timer {
            id: panelCloseTimer
            interval: root.editSlideDuration + 40
            onTriggered: actionEditor.close()
        }

        function requestClose() {
            if (!visible)
                return
            panelShown = false
            panelCloseTimer.restart()
        }

        background: Rectangle {
            // 與頁面卡片、其他彈出視窗一致的圓角（cornerRadiusCard）。
            radius: tokens.cornerRadiusCard
            color: tokens.surface
            border.width: tokens.hairlineWidth
            border.color: tokens.border
        }

        header: Item {
            width: actionEditor.width
            implicitHeight: tokens.dialogTopPadding
                + tokens.dialogTitleHeight + tokens.dialogHeaderGap

            UiLabel {
                anchors.left: parent.left
                anchors.leftMargin: actionEditor.leftPadding
                y: tokens.dialogTopPadding + (tokens.dialogTitleHeight - height) / 2
                tokens: root.tokens
                kind: sectionTitleKind
                text: actionEditor.headerText
                font.pixelSize: tokens.fontSizeTitle
                font.weight: Font.Normal
            }

            DialogCloseButton {
                id: actionEditorCloseButton
                objectName: "actionEditorCloseButton"
                tokens: root.tokens
                anchors.right: parent.right
                anchors.rightMargin: actionEditor.rightPadding - tokens.dialogCloseButtonOutset
                y: tokens.dialogTopPadding + (tokens.dialogTitleHeight - height) / 2
                // ✕ 代替原來的「取消」：有未儲存的草稿先彈二級確認，
                // 確認後丟棄；沒改動就直接關。落盤只走「完成」。
                onCloseRequested: {
                    if (actionEditor.draftDirty)
                        actionEditorDiscardConfirmDialog.open()
                    else
                        actionEditor.requestClose()
                }
            }
        }

        property int rowIndex: -1
        property string buttonId: ""
        property string buttonName: ""
        property string primaryText: ""
        property string doubleText: "未设置"
        property string longText: "未设置"
        property string primaryNote: ""
        property string doubleNote: ""
        property string longNote: ""
        property string injectMode: "sendinput"
        property string originalPrimaryText: ""
        property string originalDoubleText: "未设置"
        property string originalLongText: "未设置"
        property string originalPrimaryNote: ""
        property string originalDoubleNote: ""
        property string originalLongNote: ""
        property string originalInjectMode: "sendinput"
        property bool syncing: false
        property bool validationRequested: false
        // 工作階段級草稿緩衝：面板開着期間換行 / 換應用程式時，把目前行改過的草稿
        // 暫存到這裡（key = 草稿所屬應用程式 "|" + 行號），「完成」時連同目前行
        // 一起落盤，「✕ 放棄」時整個工作階段一起清掉——以一次編輯介面為準。
        property var pendingEdits: ({})
        // 目前行草稿是在哪個編輯目標下改的：換應用程式時控制器先改目標再重新整理
        // 面板，暫存草稿要按草稿自己的應用程式記，不能按切換後的目標。
        property string draftTarget: ""
        // 儲存成功 / 確認放棄時先立起這面旗，onClosed 就不再把目前行暫存
        // 進緩衝；換頁隱藏面板這種「工作階段還在」的關閉才需要暫存。
        property bool closeFinalizesSession: false
        // 右側分類清單裡點的動作寫給哪個手勢（單擊 / 雙擊 / 長按）。
        property string activeTrigger: "single_click"
        // 分類清單的展開狀態：標題 → 是否展開；沒記錄的按「第一組展開」處理。
        property var sectionOpen: ({})
        // 沿用下拉選單裡的分組標題把動作分節；同名分類並到一節（語音鍵和
        // 「語音模式切換」都在「語音」裡），沒有分組標題的歸到「其他動作」。
        // 雙擊/長按可以選「未設定」來清掉這一條手勢。
        readonly property var actionSections: {
            const options = SettingsController.primaryActionOptionsFor(buttonId)
            const savedMacros = SettingsController.keyboardMacros
            if (activeTrigger !== "single_click")
                options.push("未设置")
            const sections = []
            const byTitle = ({})
            for (let i = 0; i < options.length; ++i) {
                const option = String(options[i])
                const title = SettingsController.actionOptionGroupTitle(option)
                const key = title.length > 0 ? title : qsTr("其他动作")
                let section = byTitle[key]
                if (!section) {
                    section = { "title": key, "items": [] }
                    byTitle[key] = section
                    sections.push(section)
                }
                if (option === "键盘宏") {
                    for (let m = 0; m < savedMacros.length; ++m) {
                        const macroText = SettingsController.keyboardMacroText(
                            String(savedMacros[m].id || ""))
                        if (macroText.length > 0)
                            section.items.push(macroText)
                    }
                }
                section.items.push(option)
            }
            return sections
        }
        function isSectionOpen(title) {
            // 預設全部收起，展開哪一組由用戶自己點。
            return sectionOpen[title] === true
        }
        function toggleSection(title) {
            // 手風琴：同時只展開一個分類，展開新的自動收掉舊的。
            const next = {}
            if (!isSectionOpen(title))
                next[title] = true
            sectionOpen = next
        }
        function activeText() {
            return activeTrigger === "single_click" ? primaryText
                : activeTrigger === "double_click" ? doubleText : longText
        }
        function isCurrentOption(option) {
            return SettingsController.formatActionText(activeText())
                === SettingsController.formatActionText(option)
        }
        function applyOptionToActiveTrigger(option) {
            if (rowIndex < 0)
                return
            // 「啟動應用程式」要先挑一個程式，挑完再回填。
            if (SettingsController.isLaunchApplicationText(
                    SettingsController.formatActionText(option))) {
                root.openApplicationPicker(rowIndex, activeTrigger, option)
                return
            }
            // 「鍵盤巨集」通用入口開啟編輯器；已儲存的具體宏直接綁定到目前手勢。
            if (String(option).trim() === "键盘宏") {
                root.openMacroPicker(rowIndex, activeTrigger, activeText())
                return
            }
            syncing = true
            if (activeTrigger === "single_click")
                primaryText = option
            else if (activeTrigger === "double_click")
                doubleText = option
            else
                longText = option
            syncing = false
        }
        readonly property string activeTriggerLabel:
            activeTrigger === "single_click" ? qsTr("单击")
            : activeTrigger === "double_click" ? qsTr("双击") : qsTr("长按")
        readonly property bool activeHotkeyLocked:
            activeTrigger === "single_click" ? primaryHotkeyLocked
            : activeTrigger === "double_click" ? doubleHotkeyLocked
            : longHotkeyLocked
        onPrimaryTextChanged: {
            validationRequested = false
            if (!syncing)
                syncInjectModeToActions()
        }
        onDoubleTextChanged: {
            validationRequested = false
            if (!syncing)
                syncInjectModeToActions()
        }
        onLongTextChanged: {
            validationRequested = false
            if (!syncing)
                syncInjectModeToActions()
        }
        // 下拉選單選項是在 syncing=true 時寫進 primaryText 的，上面三個處理器會跳過；
        // 等這批寫入結束再補一次檢查，動作用不了驅動程式層級就靜默退回 SendInput。
        onSyncingChanged: {
            if (!syncing)
                syncInjectModeToActions()
        }
        readonly property string normalizedPrimaryText: primaryText.trim()
        readonly property string normalizedDoubleText: doubleText.trim()
        readonly property string normalizedLongText: longText.trim()
        readonly property bool primaryIsVoice:
            SettingsController.isVoiceActionText(normalizedPrimaryText)
            || normalizedPrimaryText.indexOf("已停用：旧语音配置") === 0
        // 語音鍵的快捷鍵只能在語音頁錄入，所以三行「錄入」一起鎖掉；
        // 「語音模式切換」只鎖它自己那一行，其它手勢仍可錄快捷鍵。
        readonly property bool primaryHotkeyLocked:
            primaryIsVoice
            || SettingsController.isVoiceModeCycleText(normalizedPrimaryText)
        readonly property bool doubleHotkeyLocked:
            primaryIsVoice
            || SettingsController.isVoiceModeCycleText(normalizedDoubleText)
        readonly property bool longHotkeyLocked:
            primaryIsVoice
            || SettingsController.isVoiceModeCycleText(normalizedLongText)
        readonly property string primaryValidationError: rowIndex >= 0
            ? SettingsController.buttonActionValidationMessage(
                buttonId, "single_click", primaryText, injectMode
            ) : ""
        readonly property string doubleValidationError: rowIndex >= 0
            ? SettingsController.buttonActionValidationMessage(
                buttonId, "double_click", doubleText, injectMode
            ) : ""
        readonly property string longValidationError: rowIndex >= 0
            ? SettingsController.buttonActionValidationMessage(
                buttonId, "long_press", longText, injectMode
            ) : ""

        function blockReasonFor(mode) {
            if (rowIndex < 0)
                return ""
            const texts = [
                ["single_click", primaryText],
                ["double_click", doubleText],
                ["long_press", longText]
            ]
            for (let i = 0; i < texts.length; ++i) {
                const message = SettingsController.buttonActionValidationMessage(
                    buttonId, texts[i][0], texts[i][1], mode
                )
                if (message.length > 0)
                    return message
            }
            return ""
        }
        // 目前動作（元素導航、開啟應用程式、OpenMexia 裝置等）用不了某種驅動程式時，
        // 直接退回 SendInput，不彈任何提示。
        readonly property bool winuhidBlocked: rowIndex >= 0
            && blockReasonFor("winuhid").length > 0
        readonly property bool interceptionBlocked: rowIndex >= 0
            && blockReasonFor("interception").length > 0
        function isModeBlocked(mode) {
            if (mode === "winuhid")
                return winuhidBlocked
            if (mode === "interception")
                return interceptionBlocked
            return false
        }
        function syncInjectModeToActions() {
            if (isModeBlocked(injectMode))
                injectMode = "sendinput"
        }
        readonly property string validationError:
            primaryValidationError.length > 0 ? primaryValidationError
            : doubleValidationError.length > 0 ? doubleValidationError
            : longValidationError
        readonly property bool rowDirty:
            primaryText !== originalPrimaryText
            || doubleText !== originalDoubleText
            || longText !== originalLongText
            || primaryNote !== originalPrimaryNote
            || doubleNote !== originalDoubleNote
            || longNote !== originalLongNote
            || injectMode !== originalInjectMode
        // 工作階段裡只要還有沒落盤的改動（緩衝裡的其他行 + 目前行），就都算
        // 有草稿；✕ 和離開提示都按整個工作階段判斷。
        readonly property bool draftDirty:
            Object.keys(pendingEdits).length > 0 || rowDirty

        function setPendingEdit(key, entry) {
            // var 屬性要整包重新賦值才會讓 draftDirty 重新求值。
            const next = {}
            for (const k in pendingEdits)
                next[k] = pendingEdits[k]
            if (entry)
                next[key] = entry
            pendingEdits = next
        }

        function stashRowDraft() {
            if (rowIndex < 0)
                return
            const key = draftTarget + "|" + rowIndex
            if (rowDirty) {
                setPendingEdit(key, {
                    identity: draftTarget,
                    rowIndex: rowIndex,
                    buttonId: buttonId,
                    primary: primaryText,
                    double: doubleText,
                    long: longText,
                    primaryNote: primaryNote,
                    doubleNote: doubleNote,
                    longNote: longNote,
                    injectMode: injectMode
                })
            } else {
                setPendingEdit(key, null)
            }
        }

        // 工作階段裡還沒落盤的修改統計：改了幾處、幾顆按鍵、幾個應用程式，
        // 給「放棄修改」彈出視窗做匯總提示。目前行改了但還沒進緩衝的也算一處。
        function pendingEditSummary() {
            let rows = 0
            const buttons = ({})
            const apps = ({})
            for (const k in pendingEdits) {
                rows += 1
                buttons[pendingEdits[k].buttonId] = true
                apps[pendingEdits[k].identity] = true
            }
            if (rowDirty && rowIndex >= 0 && !pendingEdits[draftTarget + "|" + rowIndex]) {
                rows += 1
                buttons[buttonId] = true
                apps[draftTarget] = true
            }
            return {
                rows: rows,
                buttons: Object.keys(buttons).length,
                apps: Object.keys(apps).length
            }
        }

        function openForRow(rowIndexValue, buttonIdValue, buttonNameValue,
                            primaryValue, doubleValue, longValue,
                            primaryNoteValue, doubleNoteValue, longNoteValue) {
            syncing = true
            validationRequested = false
            // 面板開着時換行 / 換應用程式：先把目前行的草稿按它所屬的應用程式
            // 暫存進工作階段緩衝，再載入新行，舊行的改動不丟。
            if (visible && rowIndex >= 0)
                stashRowDraft()
            // 每次點開面板都回到「單擊」手勢；同一次編輯裡切換按鍵 /
            // 應用程式時保持目前所選不變。
            if (!visible)
                activeTrigger = "single_click"
            rowIndex = rowIndexValue
            buttonId = buttonIdValue
            buttonName = buttonNameValue
            draftTarget = SettingsController.mappingEditTarget
            primaryText = primaryValue
            doubleText = doubleValue
            longText = longValue
            primaryNote = primaryNoteValue
            doubleNote = doubleNoteValue
            longNote = longNoteValue
            injectMode = SettingsController.buttonInjectMode(buttonIdValue)
            originalPrimaryText = primaryValue
            originalDoubleText = doubleValue
            originalLongText = longValue
            originalPrimaryNote = primaryNoteValue
            originalDoubleNote = doubleNoteValue
            originalLongNote = longNoteValue
            originalInjectMode = injectMode
            // 這顆按鍵在本次編輯裡改過還沒落盤：接着用緩衝裡的草稿。
            const pending = pendingEdits[draftTarget + "|" + rowIndexValue]
            if (pending) {
                primaryText = pending.primary
                doubleText = pending.double
                longText = pending.long
                primaryNote = pending.primaryNote
                doubleNote = pending.doubleNote
                longNote = pending.longNote
                injectMode = pending.injectMode
            }
            syncInjectModeToActions()
            // 下拉選單框的選取項是用戶交互狀態，不會跟着 injectMode 綁定走：
            // 每次載入行都按目前值同步一次，避免殘留上一個按鍵的選擇。
            injectModeCombo.syncFromMode(injectMode)
            syncing = false
            panelCloseTimer.stop()
            // 面板已經開着（用戶在實物圖上點了另一個按鍵）：只換內容，
            // 不再滑進滑出一次。
            if (visible) {
                panelShown = true
                return
            }
            panelShown = false
            open()
            // 先以收起的姿態顯示，再切到展開位置，滑入動畫才會真的跑起來。
            Qt.callLater(function() {
                if (actionEditor.visible)
                    actionEditor.panelShown = true
            })
        }

        function applyCapturedShortcut(targetRow, trigger, chord) {
            if (!visible || targetRow !== rowIndex)
                return
            syncing = true
            if (trigger === "single_click")
                primaryText = chord
            else if (trigger === "double_click")
                doubleText = chord
            else if (trigger === "long_press")
                longText = chord
            syncing = false
        }

        // 「啟動應用程式」選取程式後只回填目前手勢，落盤等「完成」。
        function applyPickedApplication(targetRow, trigger, process) {
            if (!visible || targetRow !== rowIndex)
                return
            const text = SettingsController.applicationLaunchText(process)
            syncing = true
            if (trigger === "single_click")
                primaryText = text
            else if (trigger === "double_click")
                doubleText = text
            else if (trigger === "long_press")
                longText = text
            syncing = false
        }

        // 「鍵盤巨集」選取或新建宏後回填目前手勢，落盤等「完成」。
        function applyPickedMacro(targetRow, trigger, macroId) {
            if (!visible || targetRow !== rowIndex)
                return
            const text = SettingsController.keyboardMacroText(macroId)
            syncing = true
            if (trigger === "single_click")
                primaryText = text
            else if (trigger === "double_click")
                doubleText = text
            else if (trigger === "long_press")
                longText = text
            syncing = false
        }

        // 緩衝行的有效注入方式：這行動作用不了驅動程式層級就退回 SendInput，
        // 和目前行的保底一致。返回 { mode, message }，message 非空表示退回
        // SendInput 之後仍然驗證不過，得攔下來讓用戶當場改。
        function bufferedModeAndError(entry) {
            const texts = [
                ["single_click", entry.primary],
                ["double_click", entry.double],
                ["long_press", entry.long]
            ]
            const modes = [entry.injectMode]
            if (entry.injectMode !== "sendinput")
                modes.push("sendinput")
            for (let m = 0; m < modes.length; ++m) {
                let message = ""
                for (let i = 0; i < texts.length && message.length === 0; ++i) {
                    message = SettingsController.buttonActionValidationMessage(
                        entry.buttonId, texts[i][0], texts[i][1], modes[m])
                }
                if (message.length === 0)
                    return { mode: modes[m], message: "" }
                if (modes[m] === "sendinput")
                    return { mode: modes[m], message: message }
            }
            return { mode: entry.injectMode, message: "" }
        }

        // 驗證不過的緩衝行：把面板切到那一行，錯誤提示對着它顯示，
        // 用戶當場改完再點「完成」。
        function showBufferedRow(entry) {
            syncing = true
            validationRequested = true
            rowIndex = entry.rowIndex
            buttonId = entry.buttonId
            draftTarget = entry.identity
            primaryText = entry.primary
            doubleText = entry.double
            longText = entry.long
            primaryNote = entry.primaryNote
            doubleNote = entry.doubleNote
            longNote = entry.longNote
            injectMode = entry.injectMode
            // original 按模型裡的原值算：目前目標的行能從卡片上讀回來；
            // 其他應用程式的行讀不到模型值，就用緩衝值凑合（緩衝項還在，
            // 工作階段照樣算有草稿）。
            if (entry.identity === SettingsController.mappingEditTarget) {
                const isLeft = SettingsController.isLeftButton(entry.buttonId)
                const card = isLeft
                    ? leftCardRepeater.itemAt(entry.rowIndex)
                    : rightCardRepeater.itemAt(entry.rowIndex)
                if (card) {
                    originalPrimaryText = card.actionText
                    originalDoubleText = card.doubleClickText
                    originalLongText = card.longPressText
                    originalPrimaryNote = card.singleNoteText
                    originalDoubleNote = card.doubleNoteText
                    originalLongNote = card.longNoteText
                } else {
                    originalPrimaryText = entry.primary
                    originalDoubleText = entry.double
                    originalLongText = entry.long
                    originalPrimaryNote = entry.primaryNote
                    originalDoubleNote = entry.doubleNote
                    originalLongNote = entry.longNote
                }
                originalInjectMode =
                    SettingsController.buttonInjectMode(entry.buttonId)
            } else {
                originalPrimaryText = entry.primary
                originalDoubleText = entry.double
                originalLongText = entry.long
                originalPrimaryNote = entry.primaryNote
                originalDoubleNote = entry.doubleNote
                originalLongNote = entry.longNote
                originalInjectMode = entry.injectMode
            }
            syncInjectModeToActions()
            // 同 openForRow：載入緩衝行也要把下拉選單框的選取項同步到目前值。
            injectModeCombo.syncFromMode(injectMode)
            syncing = false
        }

        function saveDraft() {
            validationRequested = true
            // 保底：動作用不了驅動程式層級時，儲存這一步直接按 SendInput 存，
            // 不把「請改用 SendInput」當成錯誤攔下來。
            if (isModeBlocked(injectMode))
                injectMode = "sendinput"
            // 面板上正顯示的這行可能就是某條緩衝草稿（驗證失敗切過來的）：
            // 先把它暫存回去，保證落盤用的是最新改動。
            stashRowDraft()
            // 緩衝裡其他行逐條驗證；哪條不過就把面板切到那行，等用戶改完。
            const keys = Object.keys(pendingEdits)
            const editTarget = SettingsController.mappingEditTarget
            let hasOther = false
            for (let i = 0; i < keys.length; ++i) {
                const key = keys[i]
                const entry = pendingEdits[key]
                const checked = bufferedModeAndError(entry)
                if (checked.message.length > 0) {
                    showBufferedRow(entry)
                    return false
                }
                if (entry.injectMode !== checked.mode) {
                    const fixed = {}
                    for (const k in entry)
                        fixed[k] = entry[k]
                    fixed.injectMode = checked.mode
                    setPendingEdit(key, fixed)
                }
                if (entry.identity !== editTarget)
                    hasOther = true
            }
            if (rowIndex < 0 || validationError.length > 0)
                return false
            // 其他應用程式的草稿先落盤：這一步控制器會把模型臨時換載到那些
            // 應用程式再換回來，必須發生在寫目前應用程式之前，否則剛寫的行會被衝掉。
            if (hasOther) {
                const groups = []
                const byTarget = ({})
                for (let i = 0; i < keys.length; ++i) {
                    const entry = pendingEdits[keys[i]]
                    if (entry.identity === editTarget)
                        continue
                    let group = byTarget[entry.identity]
                    if (!group) {
                        group = { identity: entry.identity, rows: [] }
                        byTarget[entry.identity] = group
                        groups.push(group)
                    }
                    group.rows.push({
                        buttonId: entry.buttonId,
                        primary: entry.primary,
                        double: entry.double,
                        long: entry.long,
                        primaryNote: entry.primaryNote,
                        doubleNote: entry.doubleNote,
                        longNote: entry.longNote,
                        injectMode: entry.injectMode
                    })
                }
                const result = SettingsController.flushMappingDraftEdits(groups)
                if (!result.ok)
                    return false
            }
            // 目前應用程式的緩衝行直接寫模型（模型此刻就是目前應用程式的版面配置）。
            for (let i = 0; i < keys.length; ++i) {
                const entry = pendingEdits[keys[i]]
                if (entry.identity !== editTarget)
                    continue
                ButtonMappingModel.setActionTextAt(entry.rowIndex, entry.primary)
                ButtonMappingModel.setSecondaryActionTextAt(
                    entry.rowIndex, "double_click", entry.double
                )
                ButtonMappingModel.setSecondaryActionTextAt(
                    entry.rowIndex, "long_press", entry.long
                )
                ButtonMappingModel.setDisplayNoteAt(
                    entry.rowIndex, "single_click", entry.primaryNote
                )
                ButtonMappingModel.setDisplayNoteAt(
                    entry.rowIndex, "double_click", entry.doubleNote
                )
                ButtonMappingModel.setDisplayNoteAt(
                    entry.rowIndex, "long_press", entry.longNote
                )
                SettingsController.setButtonInjectMode(entry.buttonId, entry.injectMode)
            }
            ButtonMappingModel.setActionTextAt(rowIndex, primaryText)
            ButtonMappingModel.setSecondaryActionTextAt(
                rowIndex, "double_click", doubleText
            )
            ButtonMappingModel.setSecondaryActionTextAt(
                rowIndex, "long_press", longText
            )
            ButtonMappingModel.setDisplayNoteAt(
                rowIndex, "single_click", primaryNote
            )
            ButtonMappingModel.setDisplayNoteAt(
                rowIndex, "double_click", doubleNote
            )
            ButtonMappingModel.setDisplayNoteAt(
                rowIndex, "long_press", longNote
            )
            SettingsController.setButtonInjectMode(buttonId, injectMode)
            // 全部落盤：清掉工作階段緩衝，關閉面板時不再暫存目前行。
            pendingEdits = ({})
            closeFinalizesSession = true
            requestClose()
            return true
        }

        onClosed: {
            panelCloseTimer.stop()
            // 換頁隱藏時頁面版面配置保持原樣：遙控器不歸位、卡片不淡入，
            // 切回來時原樣開啟，整頁始終不播放過渡動畫。
            if (!hiddenByPageSwitch)
                panelShown = false
            // 換頁隱藏 / Esc 這類「工作階段還在」的關閉：目前行還有草稿就先
            // 暫存進緩衝，回到按鍵頁或再點開面板時接着改。儲存成功和
            // 確認放棄都立起了 closeFinalizesSession，不走這條。
            if (!closeFinalizesSession && rowIndex >= 0)
                stashRowDraft()
            closeFinalizesSession = false
            syncing = true
            rowIndex = -1
        }

        // 手勢卡片固定在面板頂部不捲動，只有下面的分類清單捲動。
        contentItem: ColumnLayout {
            spacing: 9

            // 手勢選擇：直接復用按鍵卡片，點哪個手勢格，下面分類裡的動作
            // 就寫給哪個手勢；選取的格子帶強調色描邊。
            MappingCard {
                objectName: "actionEditorGestureCard"
                Layout.fillWidth: true
                tokens: root.tokens
                // 面板裡的卡片和板上那顆重名會互相覆蓋，加前綴區分。
                cardId: "editor_" + actionEditor.buttonId
                buttonName: actionEditor.buttonName
                singleText: actionEditor.primaryText
                doubleText: actionEditor.doubleText
                longText: actionEditor.longText
                singleNoteText: actionEditor.primaryNote
                doubleNoteText: actionEditor.doubleNote
                longNoteText: actionEditor.longNote
                voiceAction: SettingsController.isVoiceActionText(
                    actionEditor.primaryText.trim())
                selectableGestures: true
                activeGesture: actionEditor.activeTrigger
                onGesturePicked: function(gesture) {
                    actionEditor.activeTrigger = gesture
                }
            }

            // 自訂快捷鍵仍然從清單裡進：錄到的組合寫給目前選取的手勢。
            // 右邊「備註」給這個手勢起名，卡片上優先顯示備註名。
            RowLayout {
                Layout.fillWidth: true
                spacing: root.tokens.spacingSmall

                AbstractButton {
                    objectName: "actionEditorRecordButton"
                    Layout.fillWidth: true
                    Layout.preferredHeight: 28
                    hoverEnabled: true
                    enabled: !actionEditor.activeHotkeyLocked
                    Accessible.name: qsTr("录制")
                        + actionEditor.activeTriggerLabel + qsTr("快捷键")
                    onClicked: root.openShortcutRecorder(
                        actionEditor.buttonId, actionEditor.rowIndex,
                        actionEditor.activeTrigger)

                    contentItem: UiLabel {
                        tokens: root.tokens
                        kind: bodyKind
                        leftPadding: 0
                        rightPadding: 6
                        elide: Text.ElideRight
                        verticalAlignment: Text.AlignVCenter
                        text: qsTr("录制") + actionEditor.activeTriggerLabel
                            + qsTr("快捷键…")
                        color: actionEditor.activeHotkeyLocked
                            ? root.tokens.textTertiary : root.tokens.textPrimary
                    }
                    background: Rectangle {
                        radius: 6
                        color: parent.hovered && parent.enabled
                            ? root.tokens.buttonHover : "transparent"
                    }
                }

                AbstractButton {
                    objectName: "actionEditorNoteButton"
                    Layout.preferredHeight: 28
                    Layout.alignment: Qt.AlignVCenter
                    hoverEnabled: true
                    Accessible.name: qsTr("备注") + actionEditor.activeTriggerLabel
                        + qsTr("快捷键")
                    onClicked: actionEditorNoteDialog.openForActiveTrigger()

                    contentItem: UiLabel {
                        tokens: root.tokens
                        kind: bodyKind
                        leftPadding: 8
                        rightPadding: 8
                        verticalAlignment: Text.AlignVCenter
                        text: qsTr("备注")
                        color: root.tokens.textPrimary
                    }
                    background: Rectangle {
                        radius: 6
                        color: parent.hovered
                            ? root.tokens.buttonHover : "transparent"
                    }
                }
            }

            ScrollView {
                id: actionEditorScroll
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                contentWidth: availableWidth
                ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

            // 分類動作清單：沿用下拉選單裡的分組（推薦 / AI 動作 / 其他動作…），
            // 每組單獨展開；點一項立刻寫給上面選取的手勢。
            ColumnLayout {
                objectName: "actionEditorActionSections"
                width: actionEditorScroll.availableWidth
                spacing: 2

                Repeater {
                    model: actionEditor.actionSections

                    delegate: ColumnLayout {
                        id: actionSection
                        required property var modelData
                        readonly property string sectionTitle: String(modelData.title)
                        Layout.fillWidth: true
                        spacing: 2

                        AbstractButton {
                            id: sectionHeaderButton
                            objectName: "actionEditorSection_" + actionSection.sectionTitle
                            Layout.fillWidth: true
                            Layout.preferredHeight: 28
                            hoverEnabled: true
                            Accessible.name: qsTr(actionSection.sectionTitle)
                            onClicked: actionEditor.toggleSection(
                                actionSection.sectionTitle)

                            contentItem: RowLayout {
                                spacing: 6

                                UiLabel {
                                    tokens: root.tokens
                                    kind: bodyKind
                                    Layout.fillWidth: true
                                    text: qsTr(actionSection.sectionTitle)
                                    font.weight: Font.Normal
                                }
                                DropDownIndicator {
                                    Layout.alignment: Qt.AlignVCenter
                                    rotation: actionEditor.isSectionOpen(
                                        actionSection.sectionTitle) ? 0 : -90
                                    indicatorColor: root.tokens.textSecondary
                                }
                            }
                            background: Rectangle {
                                radius: 6
                                color: sectionHeaderButton.hovered
                                    ? root.tokens.buttonHover : "transparent"
                            }
                        }

                        // 摺疊動畫容器：收起時高度收到 0，展開時撐到清單
                        // 自然高度，收和放走同一段過渡。
                        Item {
                            id: sectionItemsClip
                            Layout.fillWidth: true
                            readonly property bool expanded:
                                actionEditor.isSectionOpen(actionSection.sectionTitle)
                            implicitHeight: expanded
                                ? sectionItemsColumn.implicitHeight : 0
                            clip: true
                            visible: height > 0
                            Behavior on implicitHeight {
                                NumberAnimation {
                                    duration: 160
                                    easing.type: Easing.OutCubic
                                }
                            }

                            ColumnLayout {
                                id: sectionItemsColumn
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                spacing: 2

                                Repeater {
                                    model: actionSection.modelData.items

                                    delegate: AbstractButton {
                                        required property string modelData
                                        objectName: "actionEditorAction_" + modelData
                                        // 目前這個手勢正在用的動作，字型加粗標記。
                                        readonly property bool current:
                                            actionEditor.isCurrentOption(modelData)
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 32
                                        hoverEnabled: true
                                        Accessible.name: qsTr(SettingsController.formatActionText(modelData))
                                        onClicked: actionEditor.applyOptionToActiveTrigger(
                                            modelData)

                                        contentItem: UiLabel {
                                            tokens: root.tokens
                                            kind: bodyKind
                                            leftPadding: 16
                                            rightPadding: 6
                                            elide: Text.ElideRight
                                            verticalAlignment: Text.AlignVCenter
                                            text: qsTr(SettingsController.formatActionText(modelData))
                                            color: parent.current ? root.tokens.accent : root.tokens.textPrimary
                                            font.weight: Font.Normal
                                        }
                                        background: Rectangle {
                                            radius: 6
                                            color: parent.current
                                                ? root.tokens.accentSoft
                                                : (parent.hovered ? root.tokens.buttonHover : "transparent")
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            }
        }

        // 錯誤提示和按鈕固定在面板底部，不跟着內容滾走；左右留出面板內邊距，
        // 按鈕不會頂到面板邊緣外面。
        footer: Item {
            // 底部留白與面板左右版心一致，注入方式那一行不貼着邊緣。
            implicitHeight: footerColumn.implicitHeight + tokens.dialogPadding

            ColumnLayout {
            id: footerColumn
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.leftMargin: tokens.dialogPadding
            anchors.rightMargin: tokens.dialogPadding
            spacing: tokens.spacingSmall

            UiLabel {
                id: actionEditorValidationError
                objectName: "actionEditorValidationError"
                tokens: root.tokens
                kind: noteKind
                Layout.fillWidth: true
                visible: text.length > 0
                text: actionEditor.validationRequested ? qsTr(actionEditor.validationError) : ""
                color: tokens.errorColor
                wrapMode: Text.WordWrap
                Accessible.name: text
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: tokens.spacingSmall

                // 注入方式是整顆按鍵共用的設定，單獨放在取消/完成這一行。
                UiLabel {
                    id: injectModeTitle
                    objectName: "actionEditorInjectModeTitle"
                    tokens: root.tokens
                    kind: bodyKind
                    text: qsTr("注入方式")
                    font.pixelSize: tokens.fontSizeControl
                    font.weight: Font.Normal
                    verticalAlignment: Text.AlignVCenter
                }
                InjectModeCombo {
                    id: injectModeCombo
                    objectName: "actionEditorInjectModeCombo"
                    tokens: root.tokens
                    // 寬度按最長選項給足，框裡和下拉選單裡都不截斷。
                    Layout.preferredWidth:
                        Math.ceil(popupIdealWidth) + leftPadding + rightPadding
                    model: SettingsController.injectModeOptions
                    Accessible.name: actionEditor.buttonName + qsTr("注入方式")
                    onActivated: {
                        const option = model[index]
                        const value = option ? String(option.value) : ""
                        // 驅動程式層級用不了的動作：這一項直接不可選，選了也停回原來的值，
                        // 不再彈任何解釋。
                        if (!option || option.available === false
                                || actionEditor.isModeBlocked(value)) {
                            injectModeCombo.syncFromMode(actionEditor.injectMode)
                            return
                        }
                        actionEditor.injectMode = value
                    }
                }

                Item { Layout.fillWidth: true }
                CompactButton {
                    objectName: "actionEditorSaveButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth2Chars
                    text: qsTr("完成")
                    // 沒有任何草稿改動時置灰：落盤只發生在真的改了東西之後。
                    enabled: actionEditor.rowIndex >= 0 && actionEditor.draftDirty
                    highlighted: true
                    onClicked: actionEditor.saveDraft()
                }
            }
            }
        }
    }

    // 編輯面板點「取消」的二級確認：面板裡的改動是草稿，確認後才丟棄，
    // ✕ 和「完成」都是儲存，只有這條路徑不落盤。
    SettingsDialog {
        id: actionEditorDiscardConfirmDialog
        tokens: root.tokens
        objectName: "actionEditorDiscardConfirmDialog"
        title: qsTr("放弃修改？")
        modal: true
        anchors.centerIn: parent
        width: Math.min(430, root.width - 28)
        standardButtons: Dialog.Ok | Dialog.Cancel
        onAccepted: {
            // 確認放棄：整個工作階段的緩衝一起清掉，關閉時不再暫存。
            actionEditor.pendingEdits = ({})
            actionEditor.closeFinalizesSession = true
            actionEditor.requestClose()
        }

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingLarge
            UiLabel {
                tokens: root.tokens
                kind: bodyKind
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                // 只改了目前這顆還是老話；改了多顆 / 多個應用程式就整個工作階段匯總。
                text: {
                    const summary = actionEditor.pendingEditSummary()
                    if (summary.rows <= 1)
                        return qsTr("这颗按键的修改还没保存，放弃后无法撤销。")
                    if (summary.apps > 1)
                        return qsTr("共修改了 %1 颗按键、%2 个应用，这些修改还没保存，放弃后无法撤销。")
                            .arg(summary.buttons).arg(summary.apps)
                    return qsTr("共修改了 %1 颗按键，这些修改还没保存，放弃后无法撤销。")
                        .arg(summary.buttons)
                }
            }
        }
    }

    // 手勢備註名：寫進目前手勢的草稿，卡片上優先顯示備註名；
    // 留空就回到預設（顯示動作本身）。
    SettingsDialog {
        id: actionEditorNoteDialog
        tokens: root.tokens
        objectName: "actionEditorNoteDialog"
        title: qsTr("备注")
        titleNote: qsTr("留空显示动作本身")
        modal: true
        preferredWidth: 360
        standardButtons: Dialog.Ok | Dialog.Cancel

        property string targetTrigger: "single_click"

        function openForActiveTrigger() {
            targetTrigger = actionEditor.activeTrigger
            noteField.text = targetTrigger === "single_click"
                ? actionEditor.primaryNote
                : targetTrigger === "double_click"
                    ? actionEditor.doubleNote : actionEditor.longNote
            open()
        }

        onOpened: {
            noteField.forceActiveFocus()
            noteField.selectAll()
        }

        onAccepted: {
            const value = noteField.text.trim()
            if (targetTrigger === "single_click")
                actionEditor.primaryNote = value
            else if (targetTrigger === "double_click")
                actionEditor.doubleNote = value
            else
                actionEditor.longNote = value
        }

        contentItem: ColumnLayout {
            spacing: root.tokens.spacingLarge

            CompactTextField {
                id: noteField
                objectName: "actionEditorNoteField"
                tokens: root.tokens
                Layout.fillWidth: true
                placeholderText: qsTr("留空显示动作本身")
                Accessible.name: qsTr("备注")
            }
        }
    }

    Item {
        id: rc003MappingLayout
        objectName: "rc003MappingLayout"
        anchors.fill: parent

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            Item {
                id: mappingPageHeader
                objectName: "mappingPageHeader"
                Layout.fillWidth: true
                Layout.preferredHeight: 60

                RowLayout {
                    id: mappingTitleRow
                    anchors.left: parent.left
                    anchors.right: parent.right
                    height: 40
                    spacing: 12

                    Label {
                        objectName: "mappingPageTitle"
                        text: qsTr("按键映射")
                        font.family: tokens.fontFamilyDisplay
                        font.pixelSize: tokens.fontSizePageTitle
                        font.weight: Font.Normal
                        color: tokens.textPrimary
                        Layout.alignment: Qt.AlignVCenter
                        HoverHandler { id: mappingTitleHover }
                    }
                    InfoBubbleBadge {
                        objectName: "mappingPageSubtitleBubble"
                        tokens: root.tokens
                        text: qsTr("为每个按键设置动作")
                        externalHovered: mappingTitleHover.hovered
                        Layout.alignment: Qt.AlignVCenter
                    }
                    Label {
                        objectName: "mappingPageSubtitle"
                        visible: false
                        text: qsTr("为每个按键设置动作")
                    }
                    Item { Layout.fillWidth: true }

                    MappingAppsBar {
                        id: mappingAppsBar
                        objectName: "mappingAppsBar"
                        tokens: root.tokens
                        chips: root.mappingChips
                        interactive: !SettingsController.configurationReadOnly
                        Layout.alignment: Qt.AlignVCenter
                        KeyNavigation.backtab: root.backTabTarget
                        KeyNavigation.tab: root.tabTarget
                        onAddRequested: mappingAppPickerDialog.open()
                        // 除「全域」外都能拖曳排序，包括外掛程式自帶的 OpenMexia。
                        onMoveRequested: function(fromIndex, toIndex) {
                            const chips = root.mappingChips
                            const target = Math.max(0,
                                Math.min(chips.length - 2, toIndex))
                            if (fromIndex === target || !chips[fromIndex + 1])
                                return
                            const result = SettingsController.moveMappingAppProfile(
                                chips[fromIndex + 1].id, target)
                            if (!result.ok && result.message)
                                root.mappingMessage = result.message
                        }
                        onRemoveRequested: function(profileId, profileName) {
                            const chips = root.mappingChips
                            for (let i = 1; i < chips.length; ++i) {
                                if (chips[i].id === profileId && chips[i].plugin) {
                                    pluginAppLockedDialog.open()
                                    return
                                }
                            }
                            removeMappingAppConfirmDialog.pendingProfileId = profileId
                            removeMappingAppConfirmDialog.pendingProfileName = profileName
                            removeMappingAppConfirmDialog.open()
                        }
                    }
                }
            }

            // 設計稿 .board：高 448；寬度跟隨視窗自適應，左右卡片貼邊、實物圖居中。
            Item {
                id: mappingList
                objectName: "mappingList"
                Layout.fillWidth: true
                Layout.preferredHeight: root.mappingBoardHeight
                Layout.alignment: Qt.AlignTop
                property int count: SettingsController.isRc003Device ? 13 : 15
                property int currentIndex: ButtonMappingModel.indexOfButton(
                    SettingsController.selectedButtonId
                )
                // 稿子 .kc：板寬 764 時卡片 300 =(764-140)/2-12。
                // 板變寬時左右卡片整體拉伸（內部三個手勢格隨之等分），
                // 中間始終給實物圖留 140 寬 + 兩側 12 的間隙。
                readonly property real sideCardWidth: Math.max(
                    root.mappingCardWidth,
                    (width - root.mappingPhotoColumnWidth) / 2 - 12
                )
                // 連線畫布：卡片內邊兩側各外擴 8 給圓頭/圓點留餘量。
                // 直接由板寬求（等價於 width − 2·sideCardWidth），不經 sideCardWidth，
                // 避免綁定求值先後導致寬度瞬時跳變而觸發 Canvas 重建。
                readonly property real connectorBandWidth: Math.max(1, Math.min(
                    root.mappingPhotoColumnWidth + 24,
                    width - 2 * root.mappingCardWidth
                ) + 16)
                // 取整，避免 Canvas 落在半像素上被重取樣變糊。
                readonly property real connectorBandX:
                    Math.round((width - connectorBandWidth) / 2)

                // 連線只存在於"卡片內邊 ↔ 實物圖"之間那條窄帶裡，而這條帶的寬度
                // （照片列 140 + 兩側間隙 12）不隨視窗變化。所以 Canvas 只覆蓋這條帶：
                // 拖視窗時它只是平移，不重建紋理、也不用重畫，連線始終可見且不閃。
                Item {
                    id: mappingLines
                    objectName: "mappingLines"
                    anchors.fill: parent
                    // 稿子 .wires 疊在 .stage 照片之上。
                    z: 2
                    // 漸隱/漸顯只在 "editing" 狀態裡設定，由根部 transitions 驅動程式。

                    // Canvas 的幾何（含位置）一變 Qt 就會自動重畫，所以讓外層 Item
                    // 平移，Canvas 自身在其中保持 (0,0) 不動。
                    Item {
                        x: mappingList.connectorBandX
                        width: mappingList.connectorBandWidth
                        height: parent.height

                        Canvas {
                            id: mappingLinesCanvas
                            anchors.fill: parent
                            antialiasing: true
                            onPaint: root.paintConnectors(mappingLinesCanvas, false)
                            onWidthChanged: root.scheduleConnectorRepaint()
                            onHeightChanged: root.scheduleConnectorRepaint()
                        }
                    }
                }

                Item {
                    id: activeMappingLine
                    objectName: "activeMappingLine"
                    anchors.fill: parent
                    z: 2
                    // 漸隱/漸顯只在 "editing" 狀態裡設定，由根部 transitions 驅動程式。

                    Item {
                        x: mappingList.connectorBandX
                        width: mappingList.connectorBandWidth
                        height: parent.height

                        Canvas {
                            id: activeMappingLineCanvas
                            anchors.fill: parent
                            antialiasing: true
                            onPaint: root.paintConnectors(activeMappingLineCanvas, true)
                            onWidthChanged: root.scheduleConnectorRepaint()
                            onHeightChanged: root.scheduleConnectorRepaint()
                        }
                    }
                }

                Connections {
                    target: SettingsController
                    function onSelectedButtonIdChanged() {
                        root.scheduleConnectorRepaint()
                        // 編輯態下偵測到的按鍵直接跳進它的編輯面板。
                        Qt.callLater(root.openEditorForDetectedButton,
                            SettingsController.selectedButtonId)
                    }
                    function onMappingEditTargetChanged() {
                        // 控制器先發信號再換模型，所以等模型換完再重新整理面板。
                        Qt.callLater(root.refreshOpenEditor)
                    }
                    function onActivePageIndexChanged() {
                        // 換頁不改變按鍵頁的版面配置：離開時只把面板藏起來，
                        // 回來時原樣開啟，遙控器/卡片/連線全程一動不動。
                        if (SettingsController.activePageIndex === 1) {
                            if (!actionEditor.hiddenByPageSwitch)
                                return
                            actionEditor.hiddenByPageSwitch = false
                            panelCloseTimer.stop()
                            actionEditor.open()
                            return
                        }
                        // 切出按鍵頁：持續偵測自動結束。
                        if (SettingsController.keyDetectionActive)
                            SettingsController.stopKeyDetection()
                        root.hideEditorForPageSwitch()
                    }
                }

                Item {
                    id: leftSideCards
                    objectName: "leftMappingCards"
                    x: 0
                    y: 0
                    width: mappingList.sideCardWidth
                    height: parent.height
                    z: 3
                    // 選取按鍵後卡片與連線一起淡出，把舞台讓給右側面板。
                    // 漸隱/漸顯只在 "editing" 狀態裡設定，由根部 transitions 驅動程式。
                    enabled: !root.mappingPanelExpanded
                    onXChanged: root.scheduleConnectorRepaint()
                    onYChanged: root.scheduleConnectorRepaint()
                    onWidthChanged: root.scheduleConnectorRepaint()
                    onHeightChanged: root.scheduleConnectorRepaint()

                    Repeater {
                        id: leftCardRepeater
                        model: ButtonMappingModel
                        onItemAdded: root.scheduleConnectorRepaint()
                        delegate: MappingCard {
                            required property int index
                            required property string buttonId
                            required property string displayName
                            required property string actionText
                            required property string doubleClickText
                            required property string longPressText
                            required property string singleNote
                            required property string doubleNote
                            required property string longNote
                            required property bool isSelected

                            visible: root.isLeftButton(buttonId)
                            enabled: true
                            exposeObjectNames: visible
                            tokens: root.tokens
                            cardId: buttonId
                            x: 0
                            y: visible ? root.cardY(buttonId) : 0
                            width: mappingList.sideCardWidth
                            height: root.mappingCardHeight
                            buttonName: root.shortButtonName(buttonId)
                            keyLabelWidth: root.mappingKeyLabelWidth
                            singleText: actionText
                            doubleText: doubleClickText
                            longText: longPressText
                            singleNoteText: singleNote
                            doubleNoteText: doubleNote
                            longNoteText: longNote
                            selected: isSelected
                            voiceAction: SettingsController.isVoiceActionText(actionText.trim())
                                || actionText.indexOf("已停用：旧语音配置") === 0
                            onXChanged: root.scheduleConnectorRepaint()
                            onYChanged: root.scheduleConnectorRepaint()
                            onWidthChanged: root.scheduleConnectorRepaint()
                            onHeightChanged: root.scheduleConnectorRepaint()
                            onVisibleChanged: root.scheduleConnectorRepaint()
                            Component.onCompleted: root.scheduleConnectorRepaint()
                            onClicked: {
                                SettingsController.selectButton(buttonId)
                                actionEditor.openForRow(
                                    index, buttonId, root.shortButtonName(buttonId), actionText,
                                    doubleClickText, longPressText,
                                    singleNote, doubleNote, longNote
                                )
                            }
                        }
                    }
                }

                Item {
                    id: photoSidebar
                    objectName: "photoSidebar"
                    // 稿子 .stage：left 312（= 卡片 300 + 12），140×448。
                    // 面板開啟時實物圖退到「板寬 − 面板寬」的區域裡居中，向左滑動。
                    // 位移放在 transform 裡：普通版面配置變化（切頁、改視窗大小）
                    // 不會帶出移動動畫，只有面板開關才滑。
                    // 面板展開時實物圖要退到的位置（向左為負）。這裡只按版面配置
                    // 寬度算、不看面板開關狀態：狀態過渡需要它當固定終點，
                    // 否則關閉瞬間它自己先變回 0，滑回動畫就被吃掉了。
                    readonly property real panelShiftX: {
                        const available = Math.max(root.mappingPhotoColumnWidth,
                            mappingList.width - root.mappingPanelWidth)
                        return (available - width) / 2
                            - (mappingList.width - width) / 2
                    }
                    x: (mappingList.width - width) / 2
                    transform: Translate {
                        id: panelShift
                        // 位移由根部 states/transitions 驅動程式，和面板滑入/滑出同一節奏。
                        x: 0
                        // 滑動改的是 transform，不會觸發版面配置 x/y 信號，連線
                        // 畫布得跟着每幀重畫，否則滑回後顯示的是過期內容。
                        onXChanged: root.scheduleConnectorRepaint()
                    }
                    y: 0
                    width: root.mappingPhotoColumnWidth
                    height: parent.height
                    z: 1

                    // .stage::before：底部 8px 的徑向漸變投影橢圓 96×14。
                    Rectangle {
                        width: 96
                        height: 14
                        radius: 7
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.bottom: parent.bottom
                        anchors.bottomMargin: 8
                        visible: SettingsController.photoAvailable
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0.0; color: "transparent" }
                            GradientStop {
                                position: 0.5
                                color: Qt.rgba(0, 0, 0, root.tokens.darkMode ? 0.6 : 0.20)
                            }
                            GradientStop { position: 1.0; color: "transparent" }
                        }
                        layer.enabled: GraphicsInfo.shaderType === GraphicsInfo.RhiShader
                        layer.effect: MultiEffect {
                            blurEnabled: true
                            blur: 0.6
                            blurMax: 8
                        }
                    }
                    onXChanged: root.scheduleConnectorRepaint()
                    onYChanged: root.scheduleConnectorRepaint()
                    onWidthChanged: root.scheduleConnectorRepaint()
                    onHeightChanged: root.scheduleConnectorRepaint()

                    Item {
                        id: photoFrame
                        objectName: "photoFrame"
                        // 稿子 .stage img：高 400，top 34，水平居中。
                        y: 34
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: SettingsController.isRc003Device ? 400 * 240 / 360 : parent.width
                        height: 400
                        onXChanged: root.scheduleConnectorRepaint()
                        onYChanged: root.scheduleConnectorRepaint()
                        onWidthChanged: root.scheduleConnectorRepaint()
                        onHeightChanged: root.scheduleConnectorRepaint()

                        Image {
                            id: photoImage
                            objectName: "photoImage"
                            anchors.horizontalCenter: parent.horizontalCenter
                            anchors.verticalCenter: parent.verticalCenter
                            width: SettingsController.isRc003Device ? height * 240 / 360
                                : height * sourceSize.width / Math.max(1, sourceSize.height)
                            height: parent.height
                            source: SettingsController.photoAvailable
                                ? SettingsController.photoSource : ""
                            visible: SettingsController.photoAvailable
                            fillMode: SettingsController.isRc003Device ? Image.Stretch : Image.PreserveAspectFit
                            smooth: true
                            mipmap: true
                            // drop-shadow(0 14px 18px rgba(0,0,0,.16))
                            // Google照片底部是整塊圓弧，貼圖內投影會被裁成一條硬邊灰帶，
                            // 所以只在小米那套實物圖上保留投影。
                            layer.enabled: SettingsController.photoAvailable
                                && SettingsController.isRc003Device
                                && GraphicsInfo.shaderType === GraphicsInfo.RhiShader
                            layer.effect: MultiEffect {
                                shadowEnabled: true
                                shadowColor: Qt.rgba(0, 0, 0, 0.16)
                                shadowBlur: 1.0
                                blurMax: 18
                                shadowHorizontalOffset: 0
                                shadowVerticalOffset: 14
                                autoPaddingEnabled: true
                            }
                            onXChanged: root.scheduleConnectorRepaint()
                            onYChanged: root.scheduleConnectorRepaint()
                            onWidthChanged: root.scheduleConnectorRepaint()
                            onHeightChanged: root.scheduleConnectorRepaint()
                        }

                        UiLabel {
                            anchors.centerIn: parent
                            width: parent.width
                            visible: !SettingsController.photoAvailable
                            tokens: root.tokens
                            kind: noteKind
                            text: qsTr("实物图缺失")
                            horizontalAlignment: Text.AlignHCenter
                        }

                        Repeater {
                            id: photoHotspotRepeater
                            model: ButtonMappingModel
                            onItemAdded: root.scheduleConnectorRepaint()
                            delegate: Item {
                                id: photoHotspot
                                objectName: "photoHotspot_" + buttonId

                                required property int index
                                required property string buttonId
                                required property real hotspotX
                                required property real hotspotY
                                required property real hotspotWidth
                                required property real hotspotHeight
                                required property bool isSelected
                                required property bool isVoice
                                required property string actionText
                                required property string doubleClickText
                                required property string longPressText
                                required property string singleNote
                                required property string doubleNote
                                required property string longNote

                                width: hotspotWidth * photoImage.paintedWidth
                                height: hotspotHeight * photoImage.paintedHeight
                                x: photoImage.x
                                    + (photoImage.width - photoImage.paintedWidth) / 2
                                    + hotspotX * photoImage.paintedWidth
                                    - width / 2
                                y: photoImage.y
                                    + (photoImage.height - photoImage.paintedHeight) / 2
                                    + hotspotY * photoImage.paintedHeight
                                    - height / 2
                                visible: SettingsController.photoAvailable
                                z: 2
                                onXChanged: root.scheduleConnectorRepaint()
                                onYChanged: root.scheduleConnectorRepaint()
                                onWidthChanged: root.scheduleConnectorRepaint()
                                onHeightChanged: root.scheduleConnectorRepaint()
                                onVisibleChanged: root.scheduleConnectorRepaint()
                                Component.onCompleted: root.scheduleConnectorRepaint()

                                // 編輯中的按鍵：只在面板開啟時顯示一塊貼鍵形的
                                // 亮綠描邊。圓鍵畫圓、方向鍵畫圓環上的弧段、
                                // 音量鍵畫搖杆的半邊，都嚴絲合縫地蓋住鍵帽。
                                Item {
                                    id: photoKeyHighlight
                                    objectName: "photoHotspotHighlight_"
                                        + photoHotspot.buttonId
                                    // 亮綠高亮：描邊用實色，填充帶一點不透明
                                    // 度；選取與懸浮預覽共用這一套高亮（懸浮
                                    // 時整塊半透明）。
                                    readonly property color keyGreen: "#4ade80"
                                    readonly property real hotX: photoHotspot.hotspotX
                                    readonly property real hotY: photoHotspot.hotspotY
                                    readonly property var spec: root.photoKeySpec(
                                        photoHotspot.buttonId, hotX, hotY,
                                        photoHotspot.hotspotWidth,
                                        photoHotspot.hotspotHeight,
                                        photoImage.paintedWidth > 0
                                            ? photoImage.paintedHeight
                                                / photoImage.paintedWidth : 1.5)
                                    readonly property string kind:
                                        spec ? String(spec.kind) : ""
                                    readonly property real unitW:
                                        photoImage.paintedWidth
                                    readonly property real unitH:
                                        photoImage.paintedHeight
                                    anchors.fill: parent
                                    // 懸浮預覽：編輯面板開啟時，滑鼠浮上
                                    // 未選取的按鍵也點亮同一塊鍵形高亮，
                                    // 整體壓低不透明度，讓"這裡可以點"
                                    // 的意見回饋更明確。面板開啟時 hover 被
                                    // Overlay 層截走，所以這裡用根部的
                                    // editorHoverButtonId（overlay 轉發層
                                    // 算出的命中按鍵）判斷；連線模式不點
                                    // 亮鍵形，也不顯示懸浮卡片。
                                    readonly property bool hoveredPreview:
                                        root.mappingPanelExpanded
                                        && !photoHotspot.isSelected
                                        && root.editorHoverButtonId
                                            === photoHotspot.buttonId
                                    visible: hoveredPreview
                                        || (photoHotspot.isSelected
                                            && root.mappingPanelExpanded)
                                    opacity: hoveredPreview ? 0.5 : 1.0

                                    // 圓鍵 / 普通矩形鍵。
                                    Rectangle {
                                        readonly property bool flatKey:
                                            photoKeyHighlight.kind === "circle"
                                            || photoKeyHighlight.kind === "rect"
                                        anchors.centerIn: parent
                                        anchors.horizontalCenterOffset: flatKey
                                            ? (photoKeyHighlight.spec.cx
                                                - photoKeyHighlight.hotX)
                                                * photoKeyHighlight.unitW : 0
                                        anchors.verticalCenterOffset: flatKey
                                            ? (photoKeyHighlight.spec.cy
                                                - photoKeyHighlight.hotY)
                                                * photoKeyHighlight.unitH : 0
                                        visible: flatKey
                                        width: flatKey
                                            ? photoKeyHighlight.spec.w
                                                * photoKeyHighlight.unitW : 0
                                        height: flatKey
                                            ? photoKeyHighlight.spec.h
                                                * photoKeyHighlight.unitH : 0
                                        radius: photoKeyHighlight.kind === "circle"
                                            ? width / 2 : Math.min(width, height) / 2
                                        color: Qt.rgba(
                                            photoKeyHighlight.keyGreen.r,
                                            photoKeyHighlight.keyGreen.g,
                                            photoKeyHighlight.keyGreen.b, 0.18)
                                        border.width: 2
                                        border.color: photoKeyHighlight.keyGreen
                                    }

                                    // 方向鍵：圓環上的一段弧。
                                    Shape {
                                        id: arcHighlight
                                        readonly property bool isArc:
                                            photoKeyHighlight.kind === "arc"
                                        anchors.centerIn: parent
                                        anchors.horizontalCenterOffset: isArc
                                            ? (photoKeyHighlight.spec.cx
                                                - photoKeyHighlight.hotX)
                                                * photoKeyHighlight.unitW : 0
                                        anchors.verticalCenterOffset: isArc
                                            ? (photoKeyHighlight.spec.cy
                                                - photoKeyHighlight.hotY)
                                                * photoKeyHighlight.unitH : 0
                                        visible: isArc
                                        width: isArc
                                            ? photoKeyHighlight.spec.rx * 2
                                                * photoKeyHighlight.unitW : 0
                                        height: isArc
                                            ? photoKeyHighlight.spec.ry * 2
                                                * photoKeyHighlight.unitH : 0

                                        ShapePath {
                                            fillColor: "transparent"
                                            strokeColor: photoKeyHighlight.keyGreen
                                            // 只描一條細弧線，跟圓鍵的 2px 描邊一致，
                                            // 不再把整段環帶塗成實心。
                                            strokeWidth: 2
                                            capStyle: ShapePath.RoundCap
                                            PathAngleArc {
                                                centerX: arcHighlight.width / 2
                                                centerY: arcHighlight.height / 2
                                                radiusX:
                                                    photoKeyHighlight.kind === "arc"
                                                        ? photoKeyHighlight.spec.rx
                                                            * photoKeyHighlight.unitW : 0
                                                radiusY:
                                                    photoKeyHighlight.kind === "arc"
                                                        ? photoKeyHighlight.spec.ry
                                                            * photoKeyHighlight.unitH : 0
                                                startAngle:
                                                    photoKeyHighlight.kind === "arc"
                                                        ? photoKeyHighlight.spec.start : 0
                                                sweepAngle:
                                                    photoKeyHighlight.kind === "arc"
                                                        ? photoKeyHighlight.spec.sweep : 0
                                            }
                                        }
                                    }
                                }

                                // 稿子 .wires .halo：r 7 的選取光暈，圓點由連線 Canvas 繪製。
                                Rectangle {
                                    objectName: "photoHotspotMarker_" + photoHotspot.buttonId
                                    anchors.centerIn: parent
                                    width: 14
                                    height: 14
                                    z: 1
                                    visible: photoHotspot.isSelected
                                        && !root.mappingPanelExpanded
                                    radius: 7
                                    color: tokens.halo
                                }

                                TapHandler {
                                    onTapped: {
                                        // 連線模式（面板關閉）下：點未選取的
                                        // 按鍵先選取，再點一下已選取的按鍵直接
                                        // 進編輯面板，不用非得點卡片。
                                        const wasSelected =
                                            SettingsController.selectedButtonId
                                            === photoHotspot.buttonId
                                        SettingsController.selectButton(
                                            photoHotspot.buttonId)
                                        // 面板開着時可以隨手點實物圖上的另一個
                                        // 按鍵，直接切到那顆按鍵的對應。
                                        if (actionEditor.visible
                                                || (wasSelected
                                                    && !root.mappingPanelOpen))
                                            actionEditor.openForRow(
                                                photoHotspot.index,
                                                photoHotspot.buttonId,
                                                root.shortButtonName(
                                                    photoHotspot.buttonId),
                                                photoHotspot.actionText,
                                                photoHotspot.doubleClickText,
                                                photoHotspot.longPressText,
                                                photoHotspot.singleNote,
                                                photoHotspot.doubleNote,
                                                photoHotspot.longNote)
                                    }
                                }
                            }
                        }

                        Connections {
                            target: photoImage
                            function onPaintedWidthChanged() {
                                root.scheduleConnectorRepaint()
                            }
                            function onPaintedHeightChanged() {
                                root.scheduleConnectorRepaint()
                            }
                        }
                    }

                }

                Item {
                    id: rightSideCards
                    objectName: "rightMappingCards"
                    x: parent.width - width
                    y: 0
                    width: mappingList.sideCardWidth
                    height: parent.height
                    z: 3
                    // 漸隱/漸顯只在 "editing" 狀態裡設定，由根部 transitions 驅動程式。
                    enabled: !root.mappingPanelExpanded
                    onXChanged: root.scheduleConnectorRepaint()
                    onYChanged: root.scheduleConnectorRepaint()
                    onWidthChanged: root.scheduleConnectorRepaint()
                    onHeightChanged: root.scheduleConnectorRepaint()

                    Repeater {
                        id: rightCardRepeater
                        model: ButtonMappingModel
                        onItemAdded: root.scheduleConnectorRepaint()
                        delegate: MappingCard {
                            required property int index
                            required property string buttonId
                            required property string displayName
                            required property string actionText
                            required property string doubleClickText
                            required property string longPressText
                            required property string singleNote
                            required property string doubleNote
                            required property string longNote
                            required property bool isSelected

                            visible: !root.isLeftButton(buttonId)
                            enabled: true
                            exposeObjectNames: visible
                            tokens: root.tokens
                            cardId: buttonId
                            x: 0
                            y: visible ? root.cardY(buttonId) : 0
                            width: mappingList.sideCardWidth
                            height: root.mappingCardHeight
                            buttonName: root.shortButtonName(buttonId)
                            keyLabelWidth: root.mappingKeyLabelWidth
                            singleText: actionText
                            doubleText: doubleClickText
                            longText: longPressText
                            singleNoteText: singleNote
                            doubleNoteText: doubleNote
                            longNoteText: longNote
                            selected: isSelected
                            voiceAction: SettingsController.isVoiceActionText(actionText.trim())
                                || actionText.indexOf("已停用：旧语音配置") === 0
                            onXChanged: root.scheduleConnectorRepaint()
                            onYChanged: root.scheduleConnectorRepaint()
                            onWidthChanged: root.scheduleConnectorRepaint()
                            onHeightChanged: root.scheduleConnectorRepaint()
                            onVisibleChanged: root.scheduleConnectorRepaint()
                            Component.onCompleted: root.scheduleConnectorRepaint()
                            onClicked: {
                                SettingsController.selectButton(buttonId)
                                actionEditor.openForRow(
                                    index, buttonId, root.shortButtonName(buttonId), actionText,
                                    doubleClickText, longPressText,
                                    singleNote, doubleNote, longNote
                                )
                            }
                        }
                    }
                }
            }

            Item { Layout.fillHeight: true }

            RowLayout {
                id: mappingActionsPanel
                objectName: "mappingActionsPanel"
                // 稿子 .toolbar：高 32，margin-top auto，gap 4。
                Layout.fillWidth: true
                Layout.preferredHeight: 32
                spacing: 4

                // 稿子 .toolbar 結構：左組（偵測/恢復預設）貼左，
                // 中間 .sp 彈性留白，右組（驅動程式狀態 + 安裝/解除安裝）貼右。
                CompactButton {
                    id: detectRealKeyButton
                    objectName: "detectRealKeyButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    // 「偵測按鍵」/「停止偵測」兩態同寬，切換時整行不跳動；
                    // 比 4 字寬多留 8px，够實心態的內邊距，文字不會被省略成「停止…」。
                    Layout.preferredWidth: tokens.buttonWidth4Chars + 8
                    text: SettingsController.keyDetectionActive
                        ? qsTr("停止检测") : qsTr("检测按键")
                    enabled: SettingsController.activeRemoteReady
                    highlighted: SettingsController.keyDetectionActive
                    onClicked: SettingsController.keyDetectionActive
                        ? SettingsController.stopKeyDetection()
                        : SettingsController.startKeyDetection()
                    Accessible.name: qsTr("检测真实遥控器按键")
                }
                CompactButton {
                    id: restoreMappingDefaultsButton
                    objectName: "restoreMappingDefaultsButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    Layout.preferredWidth: tokens.buttonWidth4Chars
                    flat: true
                    text: qsTr("恢复默认")
                    onClicked: restoreMappingDefaultsDialog.open()
                    KeyNavigation.tab: root.lastFocusItem
                }
                // 全域 + 各應用程式版面配置的整體備份：一個彈出視窗裡既能匯出也能匯入。
                CompactButton {
                    id: mappingBundleButton
                    objectName: "mappingBundleButton"
                    tokens: root.tokens
                    // 和「恢復預設」一致的文字按鈕樣式。
                    flat: true
                    text: qsTr("导入/导出")
                    enabled: !SettingsController.configurationReadOnly
                    onClicked: mappingBundleDialog.open()
                    Accessible.name: qsTr("导入或导出按键配置")
                }
                // 稿子 .sp：彈性留白，把驅動程式入口推到右側。
                Item { Layout.fillWidth: true }
                // 稿子 .drv：6px 空心圓 + 「驅動程式」+ 粗體狀態，margin-right 4。
                // 任意一種驅動程式裝上都算已安裝。
                RowLayout {
                    objectName: "inputDriverStatus"
                    Layout.preferredHeight: 24
                    Layout.rightMargin: 4
                    spacing: 6

                    Rectangle {
                        Layout.preferredWidth: 6
                        Layout.preferredHeight: 6
                        Layout.alignment: Qt.AlignVCenter
                        radius: 3
                        color: "transparent"
                        border.width: 1.5
                        border.color: tokens.textTertiary
                    }
                    UiLabel {
                        id: inputDriverTitle
                        objectName: "actionEditorInputDriverTitle"
                        tokens: root.tokens
                        kind: noteKind
                        text: qsTr("驱动")
                        font.pixelSize: tokens.fontSizeControl
                        color: tokens.textTertiary
                        verticalAlignment: Text.AlignVCenter
                        HoverHandler { id: inputDriverTitleHover }
                        CompactToolTip {
                            tokens: root.tokens
                            active: inputDriverTitleHover.hovered
                            text: qsTr("WinUHid 与 Interception 都是可选驱动，安装需要管理员权限；此处的按钮只启动随包的官方安装程序，绝不会静默安装")
                        }
                    }
                    UiLabel {
                        objectName: "inputDriverState"
                        tokens: root.tokens
                        kind: noteKind
                        text: SettingsController.winuhidDriverInstalled
                            || SettingsController.interceptionDriverInstalled
                            ? qsTr("已安装") : qsTr("未安装")
                        font.pixelSize: tokens.fontSizeControl
                        font.weight: Font.Normal
                        color: tokens.textSecondary
                        verticalAlignment: Text.AlignVCenter
                    }
                }
                CompactButton {
                    id: macroManagerButton
                    objectName: "macroManagerButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    flat: true
                    text: qsTr("管理键盘宏…")
                    Accessible.name: qsTr("管理键盘宏")
                    onClicked: macroEditorDialog.openManager()
                }
                // 兩種驅動程式統一收進二級彈出視窗裡管理：裝哪種、裝幾種、卸哪種都由用戶決定。
                CompactButton {
                    id: driverManagerButton
                    objectName: "driverManagerButton"
                    tokens: root.tokens
                    compactMinimumWidth: tokens.buttonWidth4Chars
                    flat: true
                    text: qsTr("驱动管理")
                    Accessible.name: qsTr("管理输入驱动")
                    onClicked: driverManagerDialog.open()
                    KeyNavigation.tab: root.tabTarget
                }
            }

        }

        // 操作意見回饋提示氣泡：浮在工具欄上方，不參與版面配置、不擠占按鈕。
        Rectangle {
            id: mappingMessageBubble
            objectName: "mappingMessageBubble"
            property bool dismissed: false
            anchors.horizontalCenter: parent.horizontalCenter
            // 與其它頁面的提示膠囊同一水平線：中線對齊底部工具按鈕行的中線
            //（按鈕行高 32、貼頁面下邊緣，中線距頁面底 16）。
            y: root.height - 16 - height / 2
            z: 20
            width: Math.min(parent.width - 40, mappingMessageLabel.implicitWidth + 22)
            height: root.messageBubbleHeight
            radius: height / 2
            visible: root.mappingMessage.length > 0 && !dismissed
            color: root.tokens.surface
            border.width: 1
            border.color: root.tokens.line

            onVisibleChanged: {
                if (visible) {
                    dismissed = false
                    mappingMessageDismissTimer.restart()
                }
            }
            Connections {
                target: root
                function onMappingMessageChanged() {
                    mappingMessageBubble.dismissed = false
                    mappingMessageDismissTimer.restart()
                }
            }

            UiLabel {
                id: mappingMessageLabel
                objectName: "mappingMessage"
                anchors.centerIn: parent
                tokens: root.tokens
                kind: noteKind
                width: Math.min(implicitWidth, 520)
                // 與其它頁面的提示膠囊一致：行高 1 + 垂直居中，膠囊內上下留白相同
                lineHeight: 1
                verticalAlignment: Text.AlignVCenter
                // 提示氣泡是短提示，不帶句尾句號
                text: qsTr(root.mappingMessage.replace(/。+$/, ""))
                color: root.tokens.textSecondary
                elide: Text.ElideRight
                maximumLineCount: 1
            }

            Timer {
                id: mappingMessageDismissTimer
                interval: 5000
                onTriggered: mappingMessageBubble.dismissed = true
            }
        }

        // 實物圖按鍵的懸浮卡片：預設不顯示，只有滑鼠浮在某顆鍵上時才
        // 跟着滑鼠出現，上中下三行分別是單擊 / 雙擊 / 長按。讀數直接綁
        // 模型；正在編輯的那顆鍵改讀面板裡的草稿，改了立刻同步。
        Item {
            id: photoHoverCard
            objectName: "photoHoverCard"
            readonly property int textCap: 220
            readonly property string buttonId: root.editorHoverButtonId
            // 內容鎖在最近一次懸浮到的按鍵上：面板關閉、卡片漸隱的這
            // 150ms 裡內容不會先塌成「未設定」。
            property string shownButtonId: ""
            onButtonIdChanged: if (buttonId.length > 0) shownButtonId = buttonId
            readonly property bool draftActive:
                actionEditor.buttonId === shownButtonId
            readonly property var modelRow: {
                const wanted = shownButtonId
                const count = photoHotspotRepeater.count
                for (let i = 0; i < count; ++i) {
                    const item = photoHotspotRepeater.itemAt(i)
                    if (item && item.buttonId === wanted)
                        return item
                }
                return null
            }
            readonly property string singleText: root.photoHoverText(
                draftActive ? actionEditor.primaryText
                            : (modelRow ? modelRow.actionText : ""),
                draftActive ? actionEditor.primaryNote
                            : (modelRow ? modelRow.singleNote : ""))
            readonly property string doubleText: root.photoHoverText(
                draftActive ? actionEditor.doubleText
                            : (modelRow ? modelRow.doubleClickText : ""),
                draftActive ? actionEditor.doubleNote
                            : (modelRow ? modelRow.doubleNote : ""))
            readonly property string longText: root.photoHoverText(
                draftActive ? actionEditor.longText
                            : (modelRow ? modelRow.longPressText : ""),
                draftActive ? actionEditor.longNote
                            : (modelRow ? modelRow.longNote : ""))
            // 卡片掛在 Overlay 層（見下方 parent），坐標也按 Overlay 換算。
            readonly property point cursorPoint:
                Overlay.overlay.mapFromItem(null,
                    root.editorHoverScenePos.x, root.editorHoverScenePos.y)
            // 卡片寬度按三行裡最長的那行算，超過上限就省略。
            readonly property real valueWidth: Math.min(textCap,
                Math.max(singleMetrics.advanceWidth,
                    Math.max(doubleMetrics.advanceWidth,
                        longMetrics.advanceWidth)) + 2)

            // 編輯面板是 Overlay 裡的 Popup.Item，普通頁面 Item 的 z 再高
            // 也會被它壓住；卡片必須同樣掛到 Overlay 層並取更高的 z。
            parent: Overlay.overlay
            z: 100
            enabled: false
            // 只有編輯狀態下、滑鼠浮在某顆鍵上時才顯示；關掉面板時漸隱。
            readonly property bool wantVisible:
                root.mappingPanelExpanded
                && buttonId.length > 0 && root.editorHoverScenePos.x >= 0
            // 關閉面板時 120ms 快速漸隱，讓連線卡片等它完全消失後再漸顯。
            opacity: wantVisible ? 1 : 0
            visible: wantVisible || opacity > 0
            Behavior on opacity {
                NumberAnimation {
                    duration: photoHoverCard.wantVisible ? 150 : 120
                    easing.type: Easing.OutCubic
                }
            }
            width: 12 + 22 + 8 + valueWidth + 12
            height: photoHoverCardColumn.implicitHeight + 20
            x: Math.max(8, Math.min(
                (parent ? parent.width : 0) - width - 8,
                cursorPoint.x + 18))
            y: Math.max(8, Math.min(
                (parent ? parent.height : 0) - height - 8,
                cursorPoint.y + 16))

            function isDisabledHoverValue(text) {
                const trimmed = (text || "").trim()
                return trimmed === "禁用" || trimmed === "停用" || trimmed === "已停用"
                    || trimmed === qsTr("禁用") || trimmed === qsTr("停用")
                    || trimmed.toLowerCase() === "disabled"
            }

            TextMetrics {
                id: singleMetrics
                font.family: root.tokens.fontFamily
                font.pixelSize: root.tokens.fontSizeMappingKey
                text: photoHoverCard.singleText.length > 0
                    ? (photoHoverCard.isDisabledHoverValue(photoHoverCard.singleText) ? "⊘" : photoHoverCard.singleText)
                    : "—"
            }
            TextMetrics {
                id: doubleMetrics
                font.family: root.tokens.fontFamily
                font.pixelSize: root.tokens.fontSizeMappingKey
                text: photoHoverCard.doubleText.length > 0
                    ? (photoHoverCard.isDisabledHoverValue(photoHoverCard.doubleText) ? "⊘" : photoHoverCard.doubleText)
                    : "—"
            }
            TextMetrics {
                id: longMetrics
                font.family: root.tokens.fontFamily
                font.pixelSize: root.tokens.fontSizeMappingKey
                text: photoHoverCard.longText.length > 0
                    ? (photoHoverCard.isDisabledHoverValue(photoHoverCard.longText) ? "⊘" : photoHoverCard.longText)
                    : "—"
            }

            Rectangle {
                anchors.fill: parent
                radius: 10
                color: root.tokens.surface
                // 柔和投影：RHI 下用 MultiEffect，軟體渲染時直接去掉。
                layer.enabled: GraphicsInfo.shaderType === GraphicsInfo.RhiShader
                layer.effect: MultiEffect {
                    shadowEnabled: true
                    shadowColor: "#40000000"
                    shadowBlur: 0.55
                    blurMax: 12
                    shadowVerticalOffset: 2
                }
            }

            Column {
                id: photoHoverCardColumn
                x: 12
                y: 10
                spacing: 6

                Row {
                    spacing: 8
                    SvgIcon {
                        name: "tapSingle"
                        size: 14
                        strokeWidth: 1.55
                        color: root.tokens.textTertiary
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Item {
                        width: photoHoverCard.valueWidth
                        height: 18
                        UiLabel {
                            anchors.fill: parent
                            visible: !photoHoverCard.isDisabledHoverValue(photoHoverCard.singleText)
                            tokens: root.tokens
                            kind: bodyKind
                            text: photoHoverCard.singleText.length > 0
                                ? photoHoverCard.singleText : "—"
                            color: photoHoverCard.singleText.length > 0
                                ? root.tokens.textPrimary : root.tokens.textTertiary
                            font.pixelSize: root.tokens.fontSizeMappingKey
                            lineHeight: 1
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                        }
                        SvgIcon {
                            visible: photoHoverCard.isDisabledHoverValue(photoHoverCard.singleText)
                            anchors.verticalCenter: parent.verticalCenter
                            name: "prohibited"
                            size: 14
                            strokeWidth: 1.6
                            color: root.tokens.textTertiary
                        }
                    }
                }
                Row {
                    spacing: 8
                    SvgIcon {
                        name: "tapDouble"
                        size: 14
                        strokeWidth: 1.55
                        color: root.tokens.textTertiary
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Item {
                        width: photoHoverCard.valueWidth
                        height: 18
                        UiLabel {
                            anchors.fill: parent
                            visible: !photoHoverCard.isDisabledHoverValue(photoHoverCard.doubleText)
                            tokens: root.tokens
                            kind: bodyKind
                            text: photoHoverCard.doubleText.length > 0
                                ? photoHoverCard.doubleText : "—"
                            color: photoHoverCard.doubleText.length > 0
                                ? root.tokens.textPrimary : root.tokens.textTertiary
                            font.pixelSize: root.tokens.fontSizeMappingKey
                            lineHeight: 1
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                        }
                        SvgIcon {
                            visible: photoHoverCard.isDisabledHoverValue(photoHoverCard.doubleText)
                            anchors.verticalCenter: parent.verticalCenter
                            name: "prohibited"
                            size: 14
                            strokeWidth: 1.6
                            color: root.tokens.textTertiary
                        }
                    }
                }
                Row {
                    spacing: 8
                    SvgIcon {
                        name: "longPress"
                        size: 14
                        strokeWidth: 1.55
                        color: root.tokens.textTertiary
                        anchors.verticalCenter: parent.verticalCenter
                    }
                    Item {
                        width: photoHoverCard.valueWidth
                        height: 18
                        UiLabel {
                            anchors.fill: parent
                            visible: !photoHoverCard.isDisabledHoverValue(photoHoverCard.longText)
                            tokens: root.tokens
                            kind: bodyKind
                            text: photoHoverCard.longText.length > 0
                                ? photoHoverCard.longText : "—"
                            color: photoHoverCard.longText.length > 0
                                ? root.tokens.textPrimary : root.tokens.textTertiary
                            font.pixelSize: root.tokens.fontSizeMappingKey
                            lineHeight: 1
                            verticalAlignment: Text.AlignVCenter
                            elide: Text.ElideRight
                        }
                        SvgIcon {
                            visible: photoHoverCard.isDisabledHoverValue(photoHoverCard.longText)
                            anchors.verticalCenter: parent.verticalCenter
                            name: "prohibited"
                            size: 14
                            strokeWidth: 1.6
                            color: root.tokens.textTertiary
                        }
                    }
                }
            }
        }

    }

}
