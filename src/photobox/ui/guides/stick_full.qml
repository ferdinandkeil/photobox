// Guide: USB stick full (DCF numbers up to 9999 used). Take it out, save and delete the
// photos on a computer, put it back. Own drawing after a photo of the box.
import QtQuick 2.15

Guide {
    Step {
        id: remove
        title: "USB-Stick abziehen"
        text: "Den Stick aus dem oberen USB-Anschluss links am Raspberry Pi ziehen."
        duration: 4
        Sketch {
            UsbStick {
                offset: {
                    var p = Math.max(0, Math.min(1, (remove.time - 500) / 1500))
                    return 0.25 * (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2)
                }
            }
            PiBoard { highlight: 1 }
            BlockArrow { fromX: 0.3; fromY: 0.4; toX: 0.04; toY: 0.4; from: 300; to: 3000 }
        }
    }
    Step {
        title: "Fotos sichern und Stick leeren"
        text: "Am Computer den Ordner DCIM vom Stick kopieren und danach auf dem Stick löschen."
        duration: 5
        Sketch {
            UsbStick { tipX: 0.62; centerY: 0.5 }
        }
    }
    Step {
        id: insert
        title: "USB-Stick wieder einstecken"
        text: "In denselben Anschluss stecken, direkt unter dem Netzwerkanschluss."
        duration: 4.5
        Sketch {
            UsbStick {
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
