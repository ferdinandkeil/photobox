// Image file symbols leaving a point one after the other, flying in a direction and fading
// out, in a loop. Coordinates relative to the parent; `turn` keeps them upright in a turned
// Sketch.
import QtQuick 2.15

Item {
    id: flight
    property real originX: 0.5
    property real originY: 0.5
    property real dirX: 1  // direction of flight (drawing coordinates)
    property real dirY: 0
    property real distance: 0.6  // relative to the parent's width
    property real size: 0.16
    property int count: 6
    property real period: 2400  // ms per file
    property real start: 400  // ms before the first file leaves
    property real turn: 0
    property real time: 0

    anchors.fill: parent

    Repeater {
        model: flight.count
        FileIcon {
            readonly property real delay: flight.start + index * flight.period / flight.count * 1.5
            readonly property real p: flight.time < delay ? -1 : ((flight.time - delay) % flight.period) / flight.period
            readonly property real len: Math.sqrt(flight.dirX * flight.dirX + flight.dirY * flight.dirY)
            // spread the files a little around the main direction
            readonly property real spread: (index % 3 - 1) * 0.25
            width: flight.size * flight.width
            height: width * 1.25
            x: flight.originX * flight.width - width / 2
               + p * flight.distance * flight.width * (flight.dirX - spread * flight.dirY) / len
            y: flight.originY * flight.height - height / 2
               + p * flight.distance * flight.width * (flight.dirY + spread * flight.dirX) / len
            scale: p < 0 ? 0 : 0.5 + 0.5 * Math.min(1, p * 3)
            opacity: p < 0 ? 0 : Math.min(1, p * 8, (1 - p) * 2.5)
            rotation: flight.turn
        }
    }
}
