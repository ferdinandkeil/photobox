// A drawing of our own (no user guide illustration), in the style of the Canon guides:
// grey lines, the part to handle in light blue, blue arrows. Children are Canvas based
// parts (e.g. PiBoard, UsbStick, BlockArrow) placed in coordinates relative to the drawing.
import QtQuick 2.15

Item {
    id: sketch
    property real aspect: 1.6
    default property alias parts: drawing.data

    anchors.fill: parent

    Item {
        id: drawing
        readonly property real time: sketch.parent && sketch.parent.time !== undefined ? sketch.parent.time : 0
        width: Math.min(sketch.width, sketch.height * sketch.aspect)
        height: width / sketch.aspect
        anchors.centerIn: parent
        clip: true
    }
}
