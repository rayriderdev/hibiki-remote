import QtQuick

// 品牌字標：「HiBiKi AI」
Item {
    id: root

    property var tokens: null
    property color color: "black"
    property real markHeight: 10.5
    readonly property int resolvedPixelSize: Math.max(18, Math.round(markHeight * 1.72))

    implicitWidth: wordmarkText.implicitWidth
    implicitHeight: Math.max(markHeight, wordmarkText.implicitHeight)
    width: implicitWidth
    height: implicitHeight

    Text {
        id: wordmarkText
        anchors.verticalCenter: parent.verticalCenter
        text: "HiBiKi AI"
        color: root.color
        font.family: root.tokens ? root.tokens.fontFamilyDisplay : "WDXL Lubrifont TC"
        font.pixelSize: root.resolvedPixelSize
        font.weight: Font.Normal
        font.letterSpacing: 0.8
        renderType: Text.NativeRendering
    }
}
