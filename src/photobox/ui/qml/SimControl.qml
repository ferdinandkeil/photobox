// Simulation control window: switch faults on ("cause present") and off ("fixed").
// Developer tool only, therefore plain layout.
import QtQuick 2.15
import QtQuick.Window 2.15

Window {
    width: 380
    height: 620
    visible: true
    title: "Photobox – Simulation"
    color: "#f0f0f0"

    Column {
        anchors { fill: parent; margins: 12 }
        spacing: 6

        Text { text: "Fehler einschalten = Ursache vorhanden"; font.bold: true; font.pixelSize: 15 }
        Text { text: "Ausschalten = behoben, dann roten Knopf drücken"; font.pixelSize: 13; color: "#555" }

        Repeater {
            model: simControl.faults
            delegate: Rectangle {
                width: parent.width
                height: 36
                radius: 4
                color: modelData.active ? "#ffb0b0" : "white"
                border.color: "#bbb"
                Text {
                    anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
                    text: (modelData.active ? "● " : "○ ") + modelData.device + ": " + modelData.label
                    font.pixelSize: 14
                }
                MouseArea {
                    anchors.fill: parent
                    onClicked: simControl.setFault(modelData.id, !modelData.active)
                }
            }
        }
    }
}
