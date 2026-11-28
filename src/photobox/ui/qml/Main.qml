// Main window. Phase 1: placeholder views per state. Final design follows in phase 6.
import QtQuick 2.15
import QtQuick.Window 2.15

Window {
    id: root
    width: 1280
    height: 1024
    visible: true
    color: "black"
    title: "Photobox"

    // Set from Python: true on the device (fullscreen, no simulation bar)
    property bool simulation: true

    readonly property int barHeight: simulation ? 90 : 0

    Item {
        id: screen
        anchors { left: parent.left; right: parent.right; top: parent.top; bottom: simBar.top }
        focus: true

        // Keys 1–4 act as the four buttons in the simulation
        Keys.onPressed: function (event) {
            if (!root.simulation) return
            if (event.key >= Qt.Key_1 && event.key <= Qt.Key_4) {
                bridge.pressButton(event.key - Qt.Key_0)
                event.accepted = true
            }
        }

        Loader {
            anchors.fill: parent
            sourceComponent: {
                switch (bridge.state) {
                case "checking": return checkingView
                case "ready": return readyView
                case "countdown": return countdownView
                case "capturing": return capturingView
                case "assembling": return assemblingView
                case "result": return resultView
                case "printing": return printingView
                case "error": return errorView
                }
                return checkingView
            }
        }
    }

    // ---- views ---------------------------------------------------------------------------

    Component {
        id: checkingView
        Message { title: "Einen Moment …"; text: "Kamera, Drucker und USB-Stick werden geprüft." }
    }

    Component {
        id: readyView
        Message {
            title: "Bereit!"
            text: "Drücke den roten Knopf, um zu starten."
        }
    }

    Component {
        id: countdownView
        Item {
            LivePreview { anchors.fill: parent }
            Text {
                anchors.centerIn: parent
                text: bridge.countdown
                color: "white"; style: Text.Outline; styleColor: "black"
                font.pixelSize: 320; font.bold: true
            }
            Text {
                anchors { top: parent.top; horizontalCenter: parent.horizontalCenter; topMargin: 20 }
                text: "Foto " + (bridge.shot + 1) + " von " + bridge.shots
                color: "white"; style: Text.Outline; styleColor: "black"
                font.pixelSize: 40; font.bold: true
            }
        }
    }

    Component {
        id: capturingView
        Rectangle { color: "white" }   // flash effect on screen
    }

    Component {
        id: assemblingView
        Message { title: "Gleich fertig …"; text: "Die Fotos werden zusammengesetzt." }
    }

    Component {
        id: resultView
        Item {
            Image {
                anchors { fill: parent; margins: 40; bottomMargin: 140 }
                source: bridge.collageUrl
                cache: false
                fillMode: Image.PreserveAspectFit
            }
            Text {
                anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 40 }
                text: "Knopf 4: drucken · Knopf 2: fertig"
                color: "white"; font.pixelSize: 36
            }
        }
    }

    Component {
        id: printingView
        Message { title: "Wird gedruckt …"; text: "Das Foto kommt gleich aus dem Drucker." }
    }

    Component {
        id: errorView
        Message {
            title: bridge.errorTitle
            text: bridge.errorText
                  + (bridge.errorGuide ? "\n\n[Anleitung: " + bridge.errorGuide + "]" : "")
                  + "\n\nRoter Knopf: erledigt"
                  + (bridge.errorCanCancel ? " · Knopf 2: abbrechen" : "")
            accent: "#ff5050"
        }
    }

    // ---- simulation bar: button lights (right to left as on the box) and flash -------------

    Rectangle {
        id: simBar
        visible: root.simulation
        height: root.barHeight
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        color: "#202020"

        Row {
            anchors.centerIn: parent
            spacing: 30
            Repeater {
                model: [4, 3, 2, 1]
                delegate: Column {
                    spacing: 4
                    Rectangle {
                        width: 50; height: 50; radius: 25
                        anchors.horizontalCenter: parent.horizontalCenter
                        border.color: "#888"; border.width: 2
                        color: bridge.lights[modelData - 1]
                               ? (modelData === 1 ? "#ff3030" : "#ffd040") : "#333"
                        MouseArea { anchors.fill: parent; onClicked: bridge.pressButton(modelData) }
                    }
                    Text {
                        text: "Taste " + modelData
                        color: "#aaa"; font.pixelSize: 14
                        anchors.horizontalCenter: parent.horizontalCenter
                    }
                }
            }
            Rectangle { width: 2; height: 60; color: "#555" }
            Column {
                spacing: 4
                Rectangle {
                    width: 50; height: 50; radius: 8
                    anchors.horizontalCenter: parent.horizontalCenter
                    color: Qt.rgba(1, 1, 1, bridge.flash)
                    border.color: "#888"; border.width: 2
                }
                Text {
                    text: "Blitz " + Math.round(bridge.flash * 100) + " %"
                    color: "#aaa"; font.pixelSize: 14
                    anchors.horizontalCenter: parent.horizontalCenter
                }
            }
        }
    }
}
