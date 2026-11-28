// Guide: USB stick full (DCF numbers up to 9999 used). Take it out, save and delete the
// photos on a computer, put it back. Own drawing after a photo of the box.
import QtQuick 2.15

Guide {
    Step {
        id: remove
        title: "USB-Stick abziehen"
        text: "Den Stick aus dem mittleren USB-Block am Raspberry Pi ziehen."
        duration: 4
        Sketch {
            aspect: 0.625  // width : height before turning, square board + room
            turn: -90
            Item {  // square, at the bottom: above it is room for the stick pulled out
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                height: width
                UsbStick {
                    offset: {
                        var p = Math.max(0, Math.min(1, (remove.time - 500) / 1500))
                        return 0.3 * (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2)
                    }
                }
                PiBoard {}
            }
            BlockArrow { fromX: 0.485; fromY: 0.19; toX: 0.485; toY: 0.02; from: 300; to: 3000 }
        }
    }
    Step {
        id: save
        title: "Fotos sichern und Stick leeren"
        text: "Am Computer den Ordner DCIM vom Stick kopieren und danach auf dem Stick löschen."
        duration: 6
        Sketch {
            aspect: 0.625  // width : height before turning, square board + room
            turn: -90
            Item {
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter }
                height: width
                // the files fly out behind the stick (in the turned drawing: to the left and up)
                FlyingFiles {
                    originX: 0.5; originY: 0.4
                    dirX: 0.6; dirY: -1
                    turn: 90
                    time: save.time
                }
                UsbStick { centerX: 0.5; tipY: 0.62 }
            }
        }
    }
    Step {
        id: insert
        title: "USB-Stick wieder einstecken"
        text: "In denselben Anschluss stecken, im mittleren USB-Block unter dem Netzwerkanschluss."
        duration: 4.5
        Sketch {
            aspect: 0.625  // width : height before turning, square board + room
            turn: -90
            Item {  // square, at the bottom: above it is room for the stick pulled out
                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                height: width
                UsbStick {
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
