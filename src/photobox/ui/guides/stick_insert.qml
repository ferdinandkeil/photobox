// Guide: USB stick missing. Own drawing after a photo of the box: the stick goes into the
// middle USB block of the Raspberry Pi, next to the network jack (normally unused).
import QtQuick 2.15

Guide {
    Step {
        id: insert
        title: "USB-Stick einstecken"
        text: "In den mittleren USB-Block am Raspberry Pi stecken, unter dem Netzwerkanschluss."
        duration: 4.5
        Sketch {
            aspect: 0.625  // width : height before turning, square board + room
            turn: -90
            Item {  // square, at the bottom: above it is room for the stick pulled out
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                height: width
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
            BlockArrow { fromX: 0.485; fromY: 0.02; toX: 0.485; toY: 0.19; from: 300; to: 3000 }
        }
    }
}
