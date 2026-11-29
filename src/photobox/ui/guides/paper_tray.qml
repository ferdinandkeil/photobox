// Guide: paper cassette missing or not pushed in completely. In the box the cassette goes
// through a slot in the side wall (SideWallScene).
import QtQuick 2.15

Guide {
    Step {
        title: "Papierkassette ganz einschieben"
        text: "Durch den Schlitz in der Seitenwand bis zum Anschlag schieben, sie muss fest sitzen. Der Drucker druckt dann von selbst weiter."
        duration: 4.5
        SideWallScene {}
    }
}
