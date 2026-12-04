import QtQuick

// 品牌字標：「Hibiki AI輸入外掛」
Item {
    id: root

    property var tokens: null
    property color color: "black"
    property real markHeight: 10.5
    readonly property int resolvedPixelSize: Math.max(17, Math.round(markHeight * 1.62))

    implicitWidth: wordmarkText.implicitWidth
    implicitHeight: Math.max(markHeight, wordmarkText.implicitHeight)
    width: implicitWidth
    height: implicitHeight

    Text {
        id: wordmarkText
        anchors.verticalCenter: parent.verticalCenter
        text: qsTr("Hibiki AI输入外挂")
        color: root.color
        font.family: root.tokens ? root.tokens.fontFamilyDisplay : "WDXL Lubrifont TC"
        font.pixelSize: root.resolvedPixelSize
        font.weight: Font.Bold
        font.letterSpacing: 0.4
        renderType: Text.NativeRendering
    }
}
