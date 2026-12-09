import QtQuick
import QtQuick.Shapes

// 線條圖示：與高保真稿 v2 的 SVG 一一對應（viewBox 20，stroke 1.5，圓頭圓角）。
Item {
    id: root

    property string name: ""
    property real size: 20
    property color color: "black"
    property real strokeWidth: 1.5
    // 線條繪製進度 0..1，預設 1 為完整圖示；用於切換時的描線動畫
    property real drawProgress: 1

    // rect / circle 已改寫為等價的 path
    readonly property var paths: ({
        "link": "M8.25 6.5H6.5a3.5 3.5 0 0 0 0 7h1.75M11.75 6.5h1.75a3.5 3.5 0 0 1 0 7h-1.75M7.25 10h5.5",
        "remote": "M10 2.5h0a3.5 3.5 0 0 1 3.5 3.5v8a3.5 3.5 0 0 1 -3.5 3.5h0a3.5 3.5 0 0 1 -3.5 -3.5v-8a3.5 3.5 0 0 1 3.5 -3.5z"
            + "M8.75 6.5a1.25 1.25 0 1 0 2.5 0a1.25 1.25 0 1 0 -2.5 0z"
            + "M8.75 13.5h2.5",
        "keys": "M5 5h10a2.5 2.5 0 0 1 2.5 2.5v5a2.5 2.5 0 0 1 -2.5 2.5h-10a2.5 2.5 0 0 1 -2.5 -2.5v-5a2.5 2.5 0 0 1 2.5 -2.5z"
            + "M6 8.5h.01M10 8.5h.01M14 8.5h.01M6.5 12h7",
        "mic": "M10 2.5a2.5 2.5 0 0 1 2.5 2.5v4a2.5 2.5 0 0 1 -5 0v-4a2.5 2.5 0 0 1 2.5 -2.5z"
            + "M4.75 9.5a5.25 5.25 0 0 0 10.5 0M10 14.75v2.75",
        "refresh": "M16 10a6 6 0 1 1 -1.76 -4.24M16 3.5v3h-3",
        "plus": "M10 4.5v11M4.5 10h11",
        "prev": "M12 5l-5 5 5 5",
        "next": "M8 5l5 5 -5 5",
        "chevron": "M6 8l4 4 4 -4",
        "chevronUp": "M6 12l4 -4 4 4",
        "close": "M5.5 5.5l9 9M14.5 5.5l-9 9",
        "min": "M5 10h10",
        "max": "M6.5 5h7a1.5 1.5 0 0 1 1.5 1.5v7a1.5 1.5 0 0 1 -1.5 1.5h-7a1.5 1.5 0 0 1 -1.5 -1.5v-7a1.5 1.5 0 0 1 1.5 -1.5z",
        "restore": "M7.5 5h6a1.5 1.5 0 0 1 1.5 1.5v6"
            + "M6.5 7.5h4.5a1.5 1.5 0 0 1 1.5 1.5v4.5a1.5 1.5 0 0 1 -1.5 1.5h-4.5a1.5 1.5 0 0 1 -1.5 -1.5v-4.5a1.5 1.5 0 0 1 1.5 -1.5z",
        "globe": "M3 10a7 7 0 1 0 14 0a7 7 0 1 0 -14 0z"
            + "M3 10h14M10 3c2 2.2 3 4.5 3 7s-1 4.8 -3 7c-2 -2.2 -3 -4.5 -3 -7s1 -4.8 3 -7z",
        "external": "M15 11v3.5a1.5 1.5 0 0 1 -1.5 1.5h-8A1.5 1.5 0 0 1 4 14.5v-8A1.5 1.5 0 0 1 5.5 5H9M12 4h4v4M16 4l-6.5 6.5",
        "check": "M5 10.5l3.2 3.2L15 7",
        "help": "M7.5 8.2a2.5 2.5 0 1 1 5 0c0 1.7-2.5 1.5-2.5 3.2M10 14.6h.01",
        // OpenMexia 的八角星標：四根穿過中心的短線。
        "openmexia": "M10 4v12M4 10h12M5.76 5.76l8.48 8.48M14.24 5.76l-8.48 8.48",
        "moveVertical": "M10 3.5v13"
            + "M7.5 6 10 3.5l2.5 2.5M7.5 14 10 16.5l2.5 -2.5",
        // 首次啟動引導圖示（星芒羅盤）
        "guide": "M10 3v2.2M10 14.8V17M3 10h2.2M14.8 10H17"
            + "M10 6.2l1.2 2.6L14 10l-2.8 1.2L10 13.8l-1.2-2.6L6 10l2.8-1.2z",
        // 拖曳排序手柄：兩列三行點陣。
        "dragHandle": "M7.25 6h.01M12.75 6h.01M7.25 10h.01M12.75 10h.01"
            + "M7.25 14h.01M12.75 14h.01",
        // 按鍵手勢與狀態圖示（單擊／雙擊／長按／禁止通行）
        "tapSingle": "M10 4.5a5.5 5.5 0 1 0 0 11a5.5 5.5 0 1 0 0 -11z"
            + "M10 8.8a1.2 1.2 0 1 0 0 2.4a1.2 1.2 0 1 0 0 -2.4z",
        "tapDouble": "M6.3 6.5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0 -7zM6.3 10h.01"
            + "M13.7 6.5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0 -7zM13.7 10h.01",
        "longPress": "M6.5 6.5h7a3.5 3.5 0 0 1 0 7h-7a3.5 3.5 0 0 1 0 -7z"
            + "M6.8 10h6.4",
        "prohibited": "M10 3.5a6.5 6.5 0 1 0 0 13a6.5 6.5 0 1 0 0 -13z"
            + "M5.4 5.4l9.2 9.2"
    })

    implicitWidth: size
    implicitHeight: size
    width: size
    height: size

    Shape {
        width: 20
        height: 20
        preferredRendererType: Shape.CurveRenderer
        transform: Scale {
            xScale: root.size / 20
            yScale: root.size / 20
        }

        ShapePath {
            strokeColor: root.color
            strokeWidth: root.strokeWidth
            fillColor: "transparent"
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            trim.end: root.drawProgress
            PathSvg { path: root.paths[root.name] || "" }
        }
    }
}
