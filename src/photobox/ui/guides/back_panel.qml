// Guide (its steps are also part of other guides): open the back of the box to reach the
// printer; closing it again is the last step of those guides.
import QtQuick 2.15

Guide {
    Step {
        title: "Rändelschrauben lösen"
        text: "Die beiden Schrauben unten in der Mitte der Rückwand herausdrehen."
        duration: 4.5
        BackPanelScene { phase: "unscrew" }
    }
    Step {
        title: "Rückwand nach oben schieben"
        text: "Die Rückwand ein Stück nach oben schieben, dahinter steht der Drucker."
        duration: 4.5
        BackPanelScene { phase: "lift" }
    }
}
