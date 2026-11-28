// Waiting of unknown length: a segment running to and fro on a track. Deliberately not
// filling up, so it never looks stuck at 100 %.
import QtQuick 2.15

Rectangle {
    id: track
    property color tint: "#1a73c8"
    width: 480; height: 16
    radius: height / 2
    color: Qt.rgba(tint.r, tint.g, tint.b, 0.18)
    clip: true

    Rectangle {
        id: segment
        width: track.width * 0.32; height: track.height
        radius: track.radius
        color: track.tint
        SequentialAnimation on x {
            loops: Animation.Infinite
            NumberAnimation { from: 0; to: track.width - segment.width; duration: 1100; easing.type: Easing.InOutSine }
            NumberAnimation { from: track.width - segment.width; to: 0; duration: 1100; easing.type: Easing.InOutSine }
        }
    }
}
