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
            anchors { left: parent.left; right: parent.right; top: parent.top; bottom: buttonBar.top }
            sourceComponent: {
                switch (bridge.state) {
                case "startup": return startupView
                case "checking": return checkingView
                case "ready": return readyView
                case "countdown": return countdownView
                case "capturing": return capturingView
                case "assembling": return assemblingView
                case "saving": return assemblingView
                case "result": return resultView
                case "printing": return printingView
                case "error": return errorView
                case "verifying": return verifyingView
                case "fixed": return fixedView
                }
                return checkingView
            }
        }

        ButtonBar {
            id: buttonBar
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        }
    }

    // ---- views ---------------------------------------------------------------------------

    Component {
        id: startupView
        Item {
            Text {
                id: startupTitle
                anchors { top: parent.top; left: parent.left; right: parent.right; topMargin: 30 }
                horizontalAlignment: Text.AlignHCenter
                text: "Photobox vorbereiten"
                color: "white"; font.pixelSize: 56; font.bold: true
            }
            Loader {
                source: bridge.guideUrl("startup")
                anchors { top: startupTitle.bottom; bottom: parent.bottom; left: parent.left
                          right: parent.right; margins: 30 }
            }
        }
    }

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
                anchors { fill: parent; margins: 30 }
                source: bridge.collageUrl
                cache: false
                fillMode: Image.PreserveAspectFit
            }
        }
    }

    Component {
        id: printingView
        Message { title: "Wird gedruckt …"; text: "Das Foto kommt gleich aus dem Drucker." }
    }

    Component {
        id: verifyingView
        Message { title: "Einen Moment …"; text: bridge.checkText }
    }

    Component {
        id: fixedView
        Column {
            anchors.centerIn: parent
            spacing: 20
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "✔"
                color: "#50d050"; font.pixelSize: 200; font.bold: true
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Behoben – es geht weiter!"
                color: "white"; font.pixelSize: 56; font.bold: true
            }
        }
    }

    Component {
        id: errorView
        Item {
            Rectangle {
                visible: bridge.notFixed
                anchors { top: parent.top; horizontalCenter: parent.horizontalCenter; topMargin: 40 }
                width: notFixedText.width + 60; height: notFixedText.height + 24
                radius: 12
                color: "#b71c1c"
                Text {
                    id: notFixedText
                    anchors.centerIn: parent
                    text: "Noch nicht behoben"
                    color: "white"; font.pixelSize: 40; font.bold: true
                }
            }
            Message {
                visible: !bridge.errorGuideUrl
                anchors.fill: parent
                title: bridge.errorTitle
                text: bridge.errorText
                accent: "#ff5050"
            }
            // With a guide: title on top, the animated guide below
            Text {
                id: guideTitle
                visible: !!bridge.errorGuideUrl
                anchors { top: parent.top; left: parent.left; right: parent.right
                          topMargin: bridge.notFixed ? 120 : 30 }
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                text: bridge.errorTitle
                color: "#ff5050"; font.pixelSize: 56; font.bold: true
            }
            Loader {
                active: !!bridge.errorGuideUrl
                source: bridge.errorGuideUrl
                anchors { top: guideTitle.bottom; bottom: parent.bottom; left: parent.left
                          right: parent.right; margins: 30 }
            }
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
