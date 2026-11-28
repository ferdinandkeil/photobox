// Labels for the four buttons below the monitor. Each lit button gets a pill with its label
// and a pointer exactly above the physical button. The buttons are not evenly spaced
// (measured on the box, fraction of the screen width): 4 at 11 %, 3 at 24 %, the camera lens
// in the middle, 2 at 77 %, 1 (red) at 90 %. Buttons 4 and 3 are close together: the pill
// of 3 moves to the right if needed, its pointer stays above the button.
import QtQuick 2.15

Item {
    id: bar
    property var s  // colours of the style (Theme.c)
    property var labels: []  // label of buttons 1–4, "" = button has no function
    property int holding: 0  // button held for a hold action: its pill fills up
    property real holdSeconds: 2
    property int timed: 0  // button whose pill fills up until it happens by itself
    property real timedSeconds: 30
    readonly property var positions: ({4: 0.11, 3: 0.24, 2: 0.77, 1: 0.90})
    height: 120

    Rectangle { anchors.fill: parent; color: bar.s.bar }

    Repeater {
        id: slots
        model: [4, 3, 2, 1]
        Item {
            id: slot
            anchors.fill: parent
            readonly property string label: bar.labels[modelData - 1] || ""
            readonly property real cx: bar.positions[modelData] * bar.width
            readonly property real pillRight: pill.x + pill.width
            readonly property var neighbour: index > 0 ? slots.itemAt(index - 1) : null
            readonly property real minX: modelData === 3 && neighbour && neighbour.visible
                                         ? neighbour.pillRight + 20 : 16
            readonly property real wanted: Math.max(minX, Math.min(cx - pill.width / 2,
                                                                   bar.width - 16 - pill.width))
            visible: label !== ""

            Rectangle {
                id: pill
                // as close above the button as possible, the pointer always under the pill
                x: Math.max(slot.cx - width + 34, Math.min(slot.cx - 34, slot.wanted))
                y: 14
                width: text.width + 56; height: 70
                radius: bar.s.pillRadius
                color: modelData === 1 ? bar.s.red : bar.s.pill
                Item {  // fills while the button is held ("Abbrechen") or time runs out
                    id: fill
                    // a growing window onto a full-size copy of the pill: the left end keeps
                    // exactly the pill's rounding, the right end is a straight cut
                    height: parent.height
                    clip: true
                    width: 0
                    Rectangle {
                        width: pill.width; height: pill.height
                        radius: pill.radius
                        color: Qt.lighter(pill.color, 1.6)
                        opacity: 0.6
                    }
                    readonly property bool held: bar.holding === modelData
                    readonly property bool timed: bar.timed === modelData && slot.visible
                    readonly property bool running: held || timed
                    onRunningChanged: {
                        if (running) {
                            grow.duration = (held ? bar.holdSeconds : bar.timedSeconds) * 1000
                            grow.restart()
                        } else { grow.stop(); width = 0 }
                    }
                    Component.onCompleted: runningChanged()
                    NumberAnimation on width {
                        id: grow
                        running: false
                        from: 0; to: pill.width
                    }
                }
                Text {
                    id: text
                    anchors.centerIn: parent
                    text: slot.label
                    color: modelData === 1 ? "#ffffff" : bar.s.pillFg
                    font.family: bar.s.body; font.pixelSize: 36; font.bold: true
                }
            }
            Canvas {
                x: slot.cx - 18; y: 83; width: 36; height: 26
                property color c: pill.color
                onCChanged: requestPaint()
                onPaint: {
                    var ctx = getContext("2d")
                    ctx.reset(); ctx.beginPath()
                    ctx.moveTo(0, 0); ctx.lineTo(36, 0); ctx.lineTo(18, 24); ctx.closePath()
                    ctx.fillStyle = c; ctx.fill()
                }
            }
        }
    }
}
