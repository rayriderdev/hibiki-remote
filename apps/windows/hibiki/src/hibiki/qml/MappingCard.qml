import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Shapes

// 設計稿 .kc：300×56，36px 鍵帽 + 三個手勢格（small 標籤 + 24px 值塊）。
AbstractButton {
    id: root

    property var tokens
    property string cardId: ""
    property string buttonName: ""
    property real keyLabelWidth: 36
    property string singleText: ""
    property string doubleText: ""
    property string longText: ""
    property string singleNoteText: ""
    property string doubleNoteText: ""
    property string longNoteText: ""
    property bool selected: false
    property bool voiceAction: false
    property bool exposeObjectNames: true
    property bool showKeyCap: false
    // 放在右側面板裡當手勢選擇器時開啟：點某個格就切到那個手勢。
    property bool selectableGestures: false
    property string activeGesture: "single_click"
    signal gesturePicked(string gesture)

    hoverEnabled: true
    implicitWidth: 300
    implicitHeight: 56
    leftPadding: 8
    rightPadding: 8
    topPadding: 0
    bottomPadding: 0
    objectName: exposeObjectNames ? "editMapping_" + cardId : ""
    Accessible.name: buttonName + qsTr("按键映射")

    function displayBinding(text) {
        const shortcuts = {
            "Escape": "Esc",
            "Return": "Enter",
            "回车": "Enter",
            "Delete": "Del",
            "Delete（退格）": "Del",
            "退格": "Del",
            "方向上": "↑",
            "方向下": "↓",
            "方向左": "←",
            "方向右": "→",
            "系统音量 +": "Vol +",
            "系统音量 −": "Vol -",
            "语音修改上一句": "修正上句",
            "語音修改上一句": "修正上句",
            "文字选取模式": "選字模式",
            "文字選取模式": "選字模式"
        }
        if (shortcuts[text])
            return shortcuts[text]
        if (text && text.indexOf("键盘宏：") === 0)
            return qsTr("宏") + "·" + text.slice(4)
        if (text && text.indexOf("鍵盤巨集：") === 0)
            return qsTr("宏") + "·" + text.slice(5)
        return text ? text.replace(/\s*\+\s*/g, " + ") : ""
    }

    // 只有純 ASCII 鍵碼用等寬字型，中文和箭頭用介面字型。
    function isKeyCode(text) {
        return /^[A-Za-z0-9 +\-]+$/.test(text)
    }

    component ValueBlock: Item {
        id: block
        property string text: ""
        property bool empty: false
        property bool disabled: false
        property bool mono: false
        property bool active: false
        property string labelObjectName: ""
        property alias label: valueLabel

        Layout.fillWidth: true
        Layout.preferredHeight: 24
        implicitHeight: 24

        Rectangle {
            anchors.fill: parent
            visible: !block.empty
            radius: 7
            color: block.active
                ? root.tokens.accentSoft
                : root.selected ? root.tokens.surface : root.tokens.surfaceMuted
            border.width: block.active || root.selected
                ? root.tokens.hairlineWidth : 0
            border.color: block.active ? root.tokens.accent : root.tokens.accentLine
        }

        Shape {
            anchors.fill: parent
            visible: block.empty
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: root.tokens.borderStrong
                strokeWidth: root.tokens.hairlineWidth
                strokeStyle: ShapePath.DashLine
                dashPattern: [3, 2]
                fillColor: "transparent"
                PathRectangle {
                    x: 0.5
                    y: 0.5
                    width: block.width - 1
                    height: block.height - 1
                    radius: 6.5
                }
            }
        }

        UiLabel {
            id: valueLabel
            objectName: block.labelObjectName
            visible: !block.disabled
            anchors.fill: parent
            anchors.leftMargin: 4
            anchors.rightMargin: 4
            tokens: root.tokens
            kind: bodyKind
            text: block.empty ? "—" : qsTr(block.text)
            color: block.empty ? root.tokens.textTertiary : root.tokens.textPrimary
            font.family: block.mono ? root.tokens.fontFamilyMono : root.tokens.fontFamily
            font.pixelSize: root.tokens.fontSizeMappingKey
            font.weight: Font.Normal
            lineHeight: 1.0
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }

        SvgIcon {
            visible: block.disabled
            anchors.centerIn: parent
            name: "prohibited"
            size: 15
            strokeWidth: 1.6
            color: block.active ? root.tokens.accent : root.tokens.textTertiary
            Accessible.name: qsTr("禁用")
        }
    }

    component GestureCell: ColumnLayout {
        id: cell
        property string gestureId: ""
        property string gestureLabel: ""
        property string gestureIcon: ""
        property string bindingText: ""
        property string noteText: ""
        property string valueObjectName: ""
        readonly property bool active:
            root.selectableGestures && root.activeGesture === cell.gestureId
        readonly property bool empty:
            !bindingText || bindingText.trim().length === 0
            || bindingText.trim() === "未设置"
            || bindingText.trim() === qsTr("未设置")
        readonly property bool disabledAction: {
            if (empty)
                return false
            const trimmed = bindingText.trim()
            return trimmed === "禁用" || trimmed === "停用" || trimmed === "已停用"
                || trimmed === qsTr("禁用") || trimmed === qsTr("停用")
                || trimmed.toLowerCase() === "disabled"
        }
        readonly property bool usingNote:
            !empty && !disabledAction && noteText && noteText.trim().length > 0
            && noteText.trim() !== "未命名"
            && noteText.trim() !== qsTr("未命名")
        readonly property string shownText: empty
            ? "—"
            : usingNote
                ? noteText.trim() : root.displayBinding(bindingText.trim())

        Layout.fillWidth: true
        Layout.preferredWidth: 1
        Layout.alignment: Qt.AlignVCenter
        spacing: 2
        // 面板裡沒選取的手勢格淡一些；滑鼠拂過時提亮，引導點擊切換。
        opacity: !root.selectableGestures || cell.active
            ? 1.0 : (cellHover.hovered ? 0.85 : 0.45)
        Behavior on opacity { NumberAnimation { duration: 120 } }

        // 面板裡當手勢開關用：點這個格就是把動作寫給這個手勢。
        TapHandler {
            enabled: root.selectableGestures
            onTapped: root.gesturePicked(cell.gestureId)
        }
        HoverHandler {
            id: cellHover
            enabled: root.selectableGestures
            cursorShape: Qt.PointingHandCursor
        }

        Item {
            id: gestureTitle
            Layout.fillWidth: true
            Layout.preferredHeight: 16

            SvgIcon {
                anchors.centerIn: parent
                name: cell.gestureIcon
                size: 15
                strokeWidth: 1.55
                color: cell.active ? root.tokens.accent : root.tokens.textTertiary
                Accessible.name: cell.gestureLabel
            }

            HoverHandler { id: gestureHover }
            CompactToolTip {
                tokens: root.tokens
                active: gestureHover.hovered
                text: cell.empty
                    ? cell.gestureLabel
                    : cell.disabledAction
                        ? cell.gestureLabel + " · " + qsTr("禁用")
                        : cell.usingNote
                            ? cell.gestureLabel + " · " + cell.noteText.trim() + " · " + qsTr(cell.bindingText.trim())
                            : cell.gestureLabel + " · " + qsTr(cell.bindingText.trim())
            }
        }

        ValueBlock {
            id: valueBlock
            text: cell.shownText
            empty: cell.empty
            disabled: cell.disabledAction
            mono: !cell.empty && !cell.disabledAction && !cell.usingNote && root.isKeyCode(cell.shownText)
            active: cell.active
            labelObjectName: cell.valueObjectName
        }
    }

    component VoicePausedCell: ColumnLayout {
        Layout.fillWidth: true
        Layout.preferredWidth: 2
        Layout.columnSpan: 2
        Layout.alignment: Qt.AlignVCenter
        spacing: 2

        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 16

            Row {
                anchors.centerIn: parent
                spacing: 4

                SvgIcon {
                    name: "tapDouble"
                    size: 14
                    strokeWidth: 1.55
                    color: root.tokens.textTertiary
                }
                UiLabel {
                    tokens: root.tokens
                    kind: noteKind
                    text: "/"
                    color: root.tokens.textTertiary
                    font.pixelSize: root.tokens.fontSizeSmall
                    lineHeight: 1.0
                    anchors.verticalCenter: parent.verticalCenter
                }
                SvgIcon {
                    name: "longPress"
                    size: 14
                    strokeWidth: 1.55
                    color: root.tokens.textTertiary
                }
            }

            HoverHandler { id: voicePausedHover }
            CompactToolTip {
                tokens: root.tokens
                active: voicePausedHover.hovered
                text: qsTr("双击 / 长按")
            }
        }
        ValueBlock {
            text: qsTr("语音模式下暂停")
            empty: false
            labelObjectName: root.exposeObjectNames
                ? "mappingVoicePausedText_" + root.cardId : ""
        }
    }

    background: Rectangle {
        radius: root.tokens.cornerRadiusCard
        color: root.selected ? root.tokens.accentSoft : root.tokens.surface
        border.width: root.selected && root.tokens.darkMode ? 1.5 : root.tokens.hairlineWidth
        border.color: root.selected
            ? (root.tokens.darkMode ? "#C084FC" : root.tokens.accent)
            : root.hovered
                ? root.tokens.borderStrong : root.tokens.cardBorder

        // 深色星雲模式卡片頂部微光邊線
        Rectangle {
            visible: root.tokens && root.tokens.darkMode
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: 12
            anchors.rightMargin: 12
            height: 1
            color: root.selected ? Qt.rgba(0.60, 0.90, 1.0, 0.45) : root.tokens.cardTopHighlight
        }

        // 選取外圈：0 0 0 4px halo
        Rectangle {
            visible: root.selected
            anchors.fill: parent
            anchors.margins: -4
            z: -1
            radius: parent.radius + 4
            color: "transparent"
            border.width: 4
            border.color: root.tokens.halo
        }
    }

    contentItem: GridLayout {
        columns: root.showKeyCap ? 4 : 3
        columnSpacing: 6
        rowSpacing: 0

        // 鍵帽 .k：已由連線指向實體按鍵，預設隱藏以精簡卡片版面。
        Rectangle {
            visible: root.showKeyCap
            Layout.preferredWidth: 36
            Layout.preferredHeight: 36
            Layout.alignment: Qt.AlignVCenter
            radius: 10
            color: root.selected ? root.tokens.accent : root.tokens.borderStrong
            Rectangle {
                anchors.fill: parent
                anchors.bottomMargin: 2
                radius: 10
                color: root.selected ? root.tokens.accent : root.tokens.surfaceMuted
                border.width: root.tokens.hairlineWidth
                border.color: root.selected ? root.tokens.accent : root.tokens.line
            }

            MappingKeyLabel {
                objectName: root.exposeObjectNames ? "mappingKeyCell_" + root.cardId : ""
                tokens: root.tokens
                anchors.fill: parent
                anchors.bottomMargin: 2
                text: qsTr(root.buttonName)
                color: root.selected ? root.tokens.accentText : root.tokens.textPrimary
                Accessible.name: text
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
        }

        GestureCell {
            objectName: root.exposeObjectNames ? "mappingSingleCell_" + root.cardId : ""
            gestureId: "single_click"
            gestureLabel: qsTr("单击")
            gestureIcon: "tapSingle"
            bindingText: root.singleText
            noteText: root.singleNoteText
            valueObjectName: root.exposeObjectNames
                ? "mappingSinglePrimaryText_" + root.cardId : ""
        }

        GestureCell {
            objectName: root.exposeObjectNames ? "mappingDoubleCell_" + root.cardId : ""
            visible: !root.voiceAction
            gestureId: "double_click"
            gestureLabel: qsTr("双击")
            gestureIcon: "tapDouble"
            bindingText: root.doubleText
            noteText: root.doubleNoteText
            valueObjectName: root.exposeObjectNames
                ? "mappingDoublePrimaryText_" + root.cardId : ""
        }

        GestureCell {
            objectName: root.exposeObjectNames ? "mappingLongCell_" + root.cardId : ""
            visible: !root.voiceAction
            gestureId: "long_press"
            gestureLabel: qsTr("长按")
            gestureIcon: "longPress"
            bindingText: root.longText
            noteText: root.longNoteText
            valueObjectName: root.exposeObjectNames
                ? "mappingLongPrimaryText_" + root.cardId : ""
        }

        VoicePausedCell {
            objectName: root.exposeObjectNames
                ? "mappingVoicePausedCell_" + root.cardId : ""
            visible: root.voiceAction
        }
    }
}
