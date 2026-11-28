// Moves its content repeatedly from an offset (offsetX, offsetY, relative to the parent's
// size) to its place, e.g. a cassette being pushed in. Content is positioned by the guide.
import QtQuick 2.15

Item {
    id: slide
    property real offsetX
    property real offsetY
    property int travel: 1200  // ms
    property bool active: parent && parent.active !== undefined ? parent.active : true
    property real progress: 1

    anchors.fill: parent
    transform: Translate {
        x: (1 - slide.progress) * slide.offsetX * slide.width
        y: (1 - slide.progress) * slide.offsetY * slide.height
    }

    SequentialAnimation on progress {
        running: slide.active
        loops: Animation.Infinite
        NumberAnimation { from: 0; to: 1; duration: slide.travel; easing.type: Easing.OutCubic }
        PauseAnimation { duration: 1500 }
    }
}
