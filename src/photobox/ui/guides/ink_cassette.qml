// Guide: insert the ink cassette (SELPHY CP1300, user guide p. 16). The cassette can be
// changed while the printer is on; afterwards it continues printing by itself.
import QtQuick 2.15

Guide {
    Step {
        title: "Format der Tintenkassette prüfen"
        text: "Das Formatetikett muss zum Papier passen: Postkarte."
        duration: 4.5
        Picture { name: "ink_cassette" }
    }
    Step {
        title: "Abdeckung des Tintenkassettenfachs öffnen"
        text: "Die Klappe an der rechten Geräteseite nach unten aufklappen."
        duration: 3.8
        Scene {
            name: "ink_flap"
            Layer { image: "printer" }
            Flap { from: 0; to: 90 }
            Layer { image: "arrow_open"; from: 250; to: 3400 }
        }
    }
    Step {
        title: "Tintenkassette einsetzen"
        text: "In Richtung des Pfeils auf der Kassette einschieben, bis sie vollständig drin ist und einrastet."
        duration: 5.8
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
        title: "Abdeckung schließen"
        text: "Klappe hochklappen, bis sie anliegt. Der Drucker druckt dann von selbst weiter."
        duration: 4.2
        Scene {
            name: "ink_flap"
            Layer { image: "printer" }
            Flap { from: 90; to: 0 }
            Layer { image: "arrow_close"; from: 250; to: 3400 }
        }
    }
}
