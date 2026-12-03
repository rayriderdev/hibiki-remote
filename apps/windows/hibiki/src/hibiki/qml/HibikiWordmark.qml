import QtQuick

// 品牌字標：「響」
Item {
    id: root

    property color color: "black"
    property real markHeight: 10.5
    readonly property int resolvedPixelSize: Math.max(15, Math.round(markHeight * 1.48))

    implicitWidth: wordmarkText.implicitWidth
    implicitHeight: Math.max(markHeight, wordmarkText.implicitHeight)
    width: implicitWidth
    height: implicitHeight

    Text {
        id: wordmarkText
        anchors.verticalCenter: parent.verticalCenter
        text: "響"
        color: root.color
        font.family: "Microsoft JhengHei UI"
        font.pixelSize: root.resolvedPixelSize
        font.weight: Font.Bold
        renderType: Text.NativeRendering
    }
}
