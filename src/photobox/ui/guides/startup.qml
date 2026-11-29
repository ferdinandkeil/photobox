// Checklist after switching the box on: printer on, paper cassette in, lens cap off.
// Shown until the operator presses "Los".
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
    Step {
        title: "Papierkassette einsetzen"
        text: "Mit Papier, ganz in das Fach geschoben. Die äußere Abdeckung bleibt offen."
        duration: 4.5
        Scene {
            name: "paper_insert"
            Layer { image: "printer" }
            Slide {
                image: "tray"
                axis: [0.82, -0.57]
                keys: [[0, 0.3], [500, 0.3], [2000, 0]]
            }
            Layer { image: "front" }
            Layer { image: "arrow"; from: 300; to: 2800 }
        }
    }
    Step {
        title: "Objektivdeckel abnehmen"
        text: "Dann den Knopf „Los“ drücken."
        duration: 5
        Scene {
            name: "lens_cap"
            Layer { image: "base" }
            Slide {
                image: "cap"
                axis: [-0.75, 0.66]
                keys: [[0, 0], [2000, 0], [3400, -0.14]]
                fadeIn: 0
                to: 3900
            }
            Layer { image: "arrow_1"; from: 300; to: 2200 }
            Layer { image: "arrow_2"; from: 1900; to: 3600 }
        }
    }
}
