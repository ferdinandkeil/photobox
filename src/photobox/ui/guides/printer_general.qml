// Guide: unknown printer error. A short checklist: paper cassette, ink cassette, restart.
import QtQuick 2.15

Guide {
    Step {
        title: "Papierkassette prüfen"
        text: "Sie muss Papier enthalten und ganz in das Fach geschoben sein."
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
        title: "Tintenkassette prüfen"
        text: "Sie muss eingerastet sein, die Klappe an der rechten Seite geschlossen."
        duration: 5
        Scene {
            name: "ink_insert"
            Layer { image: "printer" }
            Slide {
                image: "cassette"
                keys: [[0, 0.41], [500, 0.41], [1800, 0], [2200, 0], [3900, -0.41]]
            }
            Layer { image: "front" }
            Layer { image: "arrow"; from: 300; to: 3000 }
        }
    }
    Step {
        title: "Drucker aus- und wieder einschalten"
        text: "Die Ein-Taste gedrückt halten, bis der Drucker aus ist. Dann wieder einschalten, bis „Canon“ erscheint."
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
