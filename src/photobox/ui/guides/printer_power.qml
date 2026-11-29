// Guide: printer not found (SELPHY CP1300, user guide p. 20): adapter cable plugged in,
// printer switched on. Mains and USB cables are fixed inside the box.
import QtQuick 2.15

Guide {
    Step {
        title: "Rückwand öffnen: Rändelmuttern abschrauben"
        text: "Die beiden Rändelmuttern unten in der Mitte der Rückwand ganz abschrauben."
        duration: 4.5
        BackPanelScene { phase: "unscrew" }
    }
    Step {
        title: "Rückwand nach oben schieben"
        text: "Die Rückwand ein Stück nach oben schieben, dahinter steht der Drucker."
        duration: 4.5
        BackPanelScene { phase: "lift" }
    }
    Step {
        title: "Adapterkabel am Drucker prüfen"
        text: "Das Kabel vom Netzteil muss fest im SELPHY-Drucker stecken."
        duration: 4.5
        Scene {
            name: "power_cable"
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
        title: "Rückwand schließen"
        text: "Die Rückwand nach unten schieben und die beiden Rändelmuttern wieder aufschrauben."
        duration: 5
        BackPanelScene { phase: "close" }
    }
}
