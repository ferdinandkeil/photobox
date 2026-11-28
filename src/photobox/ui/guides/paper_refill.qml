// Guide: refill paper (SELPHY CP1300, user guide p. 17-18 and 24). The cassette can be taken
// out while the printer is on; afterwards it continues printing by itself.
import QtQuick 2.15

Guide {
    Step {
        title: "Papierkassette herausziehen"
        text: "Die Kassette gerade aus dem Drucker ziehen. Der Drucker bleibt eingeschaltet."
        duration: 4.5
        Scene {
            name: "paper_remove"
            Layer { image: "printer" }
            Slide {
                image: "tray"
                axis: [0.93, -0.37]
                keys: [[0, -0.25], [700, -0.25], [2200, 0], [3200, 0.2]]
                fadeIn: 0
                to: 4000
            }
            Layer { image: "front" }
            Layer { image: "arrow"; from: 600; to: 3200 }
        }
    }
    Step {
        title: "Abdeckungen öffnen"
        text: "Zuerst die äußere Abdeckung (1), dann die innere Abdeckung (2) aufklappen."
        duration: 4.8
        Scene {
            name: "paper_lids"
            Layer { image: "tray" }
            Layer { image: "arrow_1"; from: 300; to: 2600 }
            Layer { image: "arrow_2"; from: 2200; to: 4600 }
        }
    }
    Step {
        title: "Papier einlegen"
        text: "Mit der glänzenden Seite nach oben einlegen, höchstens 18 Blatt."
        duration: 4.5
        Scene {
            name: "paper_load"
            Layer { image: "tray" }
            Slide {
                image: "paper"
                axis: [0, 1]
                keys: [[0, 0.12], [600, 0.12], [1900, 0]]
                fadeIn: 300
            }
            Layer { image: "arrow"; from: 300; to: 2600 }
        }
    }
    Step {
        title: "Innere Abdeckung schließen"
        text: "Zuklappen, bis sie einrastet. Die äußere Abdeckung bleibt offen."
        duration: 4
        Scene {
            name: "paper_inner_close"
            Layer { image: "tray" }
            Layer { image: "arrow"; from: 300; to: 3200 }
        }
    }
    Step {
        title: "Papierkassette einschieben"
        text: "Ganz in das Fach schieben. Der Drucker druckt dann von selbst weiter."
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
}
