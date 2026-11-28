// Guide: printer not found (SELPHY CP1300, user guide p. 20): switch it on. All cables
// (power adapter, mains, USB) are fixed inside the box.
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
}
