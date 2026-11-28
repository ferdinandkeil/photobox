// Pulsing ring around a detail at (centerX, centerY) with the given radius, relative to the
// parent (a Picture's drawing): radius is a fraction of the drawing width.
import QtQuick 2.15

Rectangle {
    id: ring
    property real centerX
    property real centerY
    property real size: 0.1
    property bool active: parent && parent.active !== undefined ? parent.active : true

    width: size * 2 * parent.width; height: width
    x: centerX * parent.width - width / 2
    y: centerY * parent.height - height / 2
    radius: width / 2
    color: "transparent"
    border { color: "#e53935"; width: Math.max(4, width * 0.06) }

    SequentialAnimation on scale {
        running: ring.active
        loops: Animation.Infinite
        NumberAnimation { from: 1.0; to: 1.2; duration: 600; easing.type: Easing.InOutQuad }
        NumberAnimation { from: 1.2; to: 1.0; duration: 600; easing.type: Easing.InOutQuad }
    }
}
