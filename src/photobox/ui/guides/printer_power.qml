// Guide: printer not found (SELPHY CP1300, user guide p. 20): switched on, power plugged in.
// The cable between printer and power adapter and the USB cable are fixed inside the box.
import QtQuick 2.15

Guide {
    Step {
        title: "Drucker einschalten"
        text: "Die Ein-Taste gedrückt halten, bis „Canon“ auf dem Bildschirm des Druckers erscheint."
        duration: 5
        Scene {
            name: "power_on"
            Layer { image: "base" }
            Layer { image: "button"; from: 700; fade: 200 }
            Slide {
                image: "arrow"
                axis: [0, 1]
                keys: [[0, 0.05], [300, 0.05], [900, 0]]
                fadeIn: 300
                to: 2600
            }
            Layer { image: "screen"; from: 2000; fade: 400 }
            Layer { image: "frame"; from: 2200 }
        }
    }
    Step {
        title: "Netzteil und Steckdose prüfen"
        text: "Das Netzkabel muss im Netzteil und in der Steckdose stecken."
        duration: 4.5
        Scene {
            name: "power_outlet"
            Layer { image: "base" }
            Slide {
                image: "arrow"
                axis: [-0.9, -0.44]
                keys: [[0, 0.04], [400, 0.04], [1200, 0]]
                fadeIn: 400
                to: 4000
            }
        }
    }
}
