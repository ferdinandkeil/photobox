// Guide: insert a new ink cassette (SELPHY CP1300). The cassette can be changed while the
// printer is on; afterwards it continues printing by itself.
import QtQuick 2.15

Guide {
    Step {
        title: "Format der Tintenkassette prüfen"
        text: "Auf dem Etikett muss Postkarte stehen, passend zum Papier."
        Picture {
            name: "ink_cassette"
        }
    }
    Step {
        title: "Klappe an der rechten Seite öffnen"
        text: "Die Klappe nach unten aufklappen. Eine leere Kassette herausziehen."
        Picture {
            name: "ink_open"
            Arrow { fromX: 0.70; fromY: 0.30; toX: 0.82; toY: 0.66 }
        }
    }
    Step {
        title: "Neue Tintenkassette einschieben"
        text: "In Pfeilrichtung einschieben, bis sie einrastet."
        duration: 6
        Picture {
            name: "ink_insert"
            Arrow { fromX: 1.0; fromY: 0.95; toX: 0.84; toY: 0.84 }
        }
    }
    Step {
        title: "Klappe schließen"
        text: "Klappe hochklappen, bis sie anliegt. Der Drucker druckt dann von selbst weiter."
        Picture {
            name: "ink_close"
            Arrow { fromX: 0.80; fromY: 0.80; toX: 0.73; toY: 0.42 }
        }
    }
}
