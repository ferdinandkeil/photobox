// Guide: USB stick missing. Own drawing after a photo of the box: the stick goes into the
// upper USB block on the left side of the Raspberry Pi (below the network jack, which is
// normally unused).
import QtQuick 2.15

Guide {
    Step {
        id: insert
        title: "USB-Stick einstecken"
        text: "In den oberen USB-Anschluss links am Raspberry Pi stecken, direkt unter dem Netzwerkanschluss."
        duration: 4.5
        Sketch {
            UsbStick {
                // slides in from the left between 0.5 and 2 s
                offset: {
                    var p = Math.max(0, Math.min(1, (insert.time - 500) / 1500))
                    return 0.25 * (1 - (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2))
                }
                opacity: Math.min(1, insert.time / 300)
            }
            PiBoard { highlight: 1 }
            BlockArrow { fromX: 0.04; fromY: 0.4; toX: 0.3; toY: 0.4; from: 300; to: 3000 }
        }
    }
}
