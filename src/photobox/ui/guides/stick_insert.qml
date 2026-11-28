// Guide: USB stick missing. Own drawing after a photo of the box: the stick goes into the
// middle USB block of the Raspberry Pi, next to the network jack (normally unused).
import QtQuick 2.15

Guide {
    Step {
        id: insert
        title: "USB-Stick einstecken"
        text: "In den mittleren USB-Block am Raspberry Pi stecken, neben dem Netzwerkanschluss."
        duration: 4.5
        Sketch {
            aspect: 1.1
            Item {  // room above the board for the stick pulled out
                anchors { fill: parent; topMargin: parent.height * 0.25 }
                UsbStick {
                    // slides in from above between 0.5 and 2 s
                    offset: {
                        var p = Math.max(0, Math.min(1, (insert.time - 500) / 1500))
                        return 0.3 * (1 - (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2))
                    }
                    opacity: Math.min(1, insert.time / 300)
                }
                PiBoard {}
            }
            BlockArrow { fromX: 0.65; fromY: 0.08; toX: 0.65; toY: 0.4; from: 300; to: 3000 }
        }
    }
}
