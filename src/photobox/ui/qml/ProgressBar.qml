// Progress of a task measured in steps (devices checked, photos read, files written).
// Between two steps the bar creeps on slowly towards, but never past, the next step: it never
// stands still and never runs ahead of the real progress.
import QtQuick 2.15

Rectangle {
    id: track
    property color tint: "#1a73c8"
    property real progress: 0  // 0..1, reached steps
    property real step: 0.1  // size of one step
    property int creep: 1500  // ms to approach the next step
    width: 480; height: 16
    radius: height / 2
    color: Qt.rgba(tint.r, tint.g, tint.b, 0.18)

    property real shown: 0
    onProgressChanged: {
        anim.stop()
        catchUp.to = Math.max(shown, progress)
        approach.to = Math.min(Math.max(shown, progress) + 0.85 * step, 0.98)
        anim.start()
    }
    Component.onCompleted: progressChanged()

    SequentialAnimation {
        id: anim
        NumberAnimation { id: catchUp; target: track; property: "shown"; duration: 250; easing.type: Easing.OutQuad }
        NumberAnimation { id: approach; target: track; property: "shown"; duration: track.creep; easing.type: Easing.OutCubic }
    }

    Rectangle {
        width: Math.max(track.height, track.width * track.shown); height: track.height
        radius: track.radius
        color: track.tint
    }
}
