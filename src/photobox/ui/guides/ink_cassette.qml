// Guide: insert the ink cassette (SELPHY CP1300, user guide p. 16). The cassette can be
// changed while the printer is on; afterwards it continues printing by itself.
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
        title: "Leere Tintenkassette herausnehmen"
        text: "Die Verriegelung nach oben schieben und die Kassette herausziehen."
        duration: 6
        Scene {
            name: "ink_remove"
            Layer { image: "printer" }
            Slide {
                image: "cassette"
                axis: [-0.94, -0.33]
                keys: [[0, -0.45], [1800, -0.45], [3400, 0], [4300, 0.3]]
                fadeIn: 0
                to: 4800
            }
            Layer { image: "front" }
            Layer { image: "detail" }
            Slide {
                image: "lever"
                axis: [0, -1]
                keys: [[0, 0.03], [500, 0.03], [1300, 0]]
                fadeIn: 0
            }
            Layer { image: "arrow_lock"; from: 300; to: 1900 }
            Layer { image: "arrow_out"; from: 1700; to: 4600 }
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
    Step {
        title: "Rückwand schließen"
        text: "Die Rückwand nach unten schieben und die beiden Rändelmuttern wieder aufschrauben."
        duration: 5
        BackPanelScene { phase: "close" }
    }
}
