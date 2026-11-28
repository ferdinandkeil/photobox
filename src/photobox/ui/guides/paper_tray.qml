// Guide: paper cassette missing or not pushed in completely (SELPHY CP1300, user guide p. 18).
import QtQuick 2.15

Guide {
    Step {
        title: "Klappe vorne öffnen"
        text: "Die Klappe für die Papierkassette nach unten aufklappen."
        duration: 4
        Scene {
            name: "paper_cover"
            Layer { image: "printer" }
            Flap { from: 0; to: 90 }
            Layer { image: "arrow"; from: 250; to: 3400 }
        }
    }
    Step {
        title: "Papierkassette ganz einschieben"
        text: "Bis zum Anschlag in das Fach schieben, sie muss fest sitzen. Der Drucker druckt dann von selbst weiter."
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
