// A drawing of our own (no user guide illustration), in the style of the Canon guides:
// grey lines, the part to handle in light blue, blue arrows. Children are Canvas based
// parts (e.g. PiBoard, UsbStick, BlockArrow) placed in coordinates relative to the drawing.
// `turn` rotates the whole drawing (degrees, multiples of 90); `aspect` is the aspect ratio
// of the drawing as designed, before turning.
import QtQuick 2.15

Item {
    id: sketch
    property real aspect: 1.6
    property int turn: 0
    default property alias parts: content.data

    readonly property bool sideways: Math.abs(turn) % 180 === 90
    readonly property real shownAspect: sideways ? 1 / aspect : aspect

    anchors.fill: parent

    Item {
        id: frame
        width: Math.min(sketch.width, sketch.height * sketch.shownAspect)
        height: width / sketch.shownAspect
        anchors.centerIn: parent
        clip: true

        Item {
            id: content
            readonly property real time: sketch.parent && sketch.parent.time !== undefined ? sketch.parent.time : 0
            width: sketch.sideways ? frame.height : frame.width
            height: sketch.sideways ? frame.width : frame.height
            anchors.centerIn: parent
            rotation: sketch.turn
        }
    }
}
