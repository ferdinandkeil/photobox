// Animated arrow from (fromX, fromY) to (toX, toY), relative to the parent (a Picture's
// drawing). While active it moves repeatedly a little in its direction.
import QtQuick 2.15

Item {
    id: arrow
    property real fromX
    property real fromY
    property real toX
    property real toY
    property color color: "#1a73c8"
    property real thickness: 0.035  // relative to the drawing width
    property bool active: parent && parent.active !== undefined ? parent.active : true

    readonly property real x1: fromX * parent.width
    readonly property real y1: fromY * parent.height
    readonly property real dx: toX * parent.width - x1
    readonly property real dy: toY * parent.height - y1
    readonly property real length: Math.sqrt(dx * dx + dy * dy)
    readonly property real w: Math.max(6, thickness * parent.width)
    property real shift: 0  // animated, along the direction

    x: x1; y: y1
    width: length; height: 0
    transformOrigin: Item.TopLeft
    rotation: Math.atan2(dy, dx) * 180 / Math.PI

    Item {
        x: arrow.shift * arrow.length * 0.25
        opacity: 1 - arrow.shift * 0.6
        Rectangle {  // shaft
            x: 0; y: -arrow.w / 2
            width: arrow.length - arrow.w * 1.5; height: arrow.w
            radius: arrow.w / 2
            color: arrow.color
        }
        Item {  // head: the visible half of a square turned by 45°
            x: arrow.length - width; y: -height / 2
            width: arrow.w * 2; height: arrow.w * 4
            clip: true
            Rectangle {
                width: arrow.w * 2 * Math.SQRT2; height: width
                x: -width / 2; y: (parent.height - height) / 2
                rotation: 45
                color: arrow.color
            }
        }
    }

    SequentialAnimation on shift {
        running: arrow.active
        loops: Animation.Infinite
        alwaysRunToEnd: false
        NumberAnimation { from: 0; to: 1; duration: 900; easing.type: Easing.InOutQuad }
        NumberAnimation { from: 1; to: 0; duration: 0 }
        PauseAnimation { duration: 300 }
    }
}
