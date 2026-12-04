import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// 一組設定（稿裡的 .sec-title + .card）：
//   標題 20 高、12px / 600 text3，後接 1px 細線，細線右側可放 .link（titleActions）；
//   標題下 8px 是白底圓角 14 卡片，左右 padding 16。
ColumnLayout {
    id: root

    property var tokens
    property color fillColor: tokens.surface
    property int horizontalPadding: 16
    property int verticalPadding: 0
    property int contentSpacing: 0
    property string titleText: ""
    property string titleObjectName: ""
    default property alias contentData: sectionContent.data
    property alias titleActions: titleActionHolder.data

    Layout.fillWidth: true
    spacing: 8

    RowLayout {
        Layout.fillWidth: true
        Layout.preferredHeight: 24
        spacing: 8
        visible: root.titleText.length > 0

        Label {
            objectName: root.titleObjectName
            text: root.titleText
            color: root.tokens.textSecondary
            font.family: root.tokens.fontFamily
            font.pixelSize: root.tokens.fontSizeSection
            font.weight: Font.Normal
            verticalAlignment: Text.AlignVCenter
            Layout.preferredHeight: 24
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignVCenter
            Layout.preferredHeight: 1
            color: root.tokens.line
        }

        RowLayout {
            id: titleActionHolder
            spacing: 4
            visible: children.length > 0
            Layout.preferredHeight: 20
            // 嵌套的 RowLayout 在父 RowLayout 裡預設會平分剩餘寬度：沒有 .link 時
            // 它雖然寬 0，卻仍占掉一半，細線只能畫到中間。顯式關掉後它只按內容
            // 取寬，細線就能一直畫到右邊緣；有 .link 時細線正好停在它左邊 8px。
            Layout.fillWidth: false
        }
    }

    Rectangle {
        id: card
        Layout.fillWidth: true
        implicitHeight: sectionContent.implicitHeight + root.verticalPadding * 2
        radius: root.tokens.cornerRadiusCard
        color: root.fillColor
        border.width: root.tokens.hairlineWidth
        border.color: root.tokens.cardBorder
        clip: true

        // 深色星雲模式卡片頂部微光邊線，增加玻璃層次感（純軟體繪製零 GPU 開銷）
        Rectangle {
            visible: root.tokens && root.tokens.darkMode
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.leftMargin: 16
            anchors.rightMargin: 16
            height: 1
            color: root.tokens.cardTopHighlight
        }

        ColumnLayout {
            id: sectionContent
            anchors.fill: parent
            anchors.leftMargin: root.horizontalPadding
            anchors.rightMargin: root.horizontalPadding
            anchors.topMargin: root.verticalPadding
            anchors.bottomMargin: root.verticalPadding
            spacing: root.contentSpacing
        }
    }
}
