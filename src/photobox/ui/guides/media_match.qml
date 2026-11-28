// Guide: paper and ink cassette do not match (SELPHY CP1300, user guide p. 3, 16-17).
// The box prints postcards: both cassettes must be for postcard size.
import QtQuick 2.15

Guide {
    Step {
        title: "Format der Tintenkassette prüfen"
        text: "Auf dem Formatetikett muss Postkarte stehen."
        duration: 4.5
        Picture { name: "ink_cassette" }
    }
    Step {
        title: "Format der Papierkassette prüfen"
        text: "Die Papierkassette und das Papier müssen für Postkarten sein."
        duration: 4.5
        Scene {
            name: "paper_lids"
            Layer { image: "tray" }
        }
    }
    Step {
        title: "Passende Kassette einsetzen"
        text: "Die falsche Kassette gegen eine für Postkarten tauschen. Der Drucker bleibt eingeschaltet."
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
}
