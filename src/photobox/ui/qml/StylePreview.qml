// Control window of photobox-style-preview: choose style and screen (also with the arrow
// keys: up/down style, left/right screen).
import QtQuick 2.15
import QtQuick.Window 2.15

Window {
    id: win
    width: 330; height: 860
    x: 1300; y: 0
    visible: true
    color: "#202020"
    title: "Stil-Vorschau"

    function step(list, current, delta) {
        return list[(list.indexOf(current) + delta + list.length) % list.length]
    }

    Item {
        anchors.fill: parent
        focus: true
        Keys.onPressed: function (e) {
            if (e.key === Qt.Key_Up) bridge.style = win.step(bridge.styles, bridge.style, -1)
            else if (e.key === Qt.Key_Down) bridge.style = win.step(bridge.styles, bridge.style, 1)
            else if (e.key === Qt.Key_Left) bridge.screen = win.step(bridge.screens, bridge.screen, -1)
            else if (e.key === Qt.Key_Right) bridge.screen = win.step(bridge.screens, bridge.screen, 1)
            else if (e.key === Qt.Key_D) bridge.darkReady = !bridge.darkReady
        }
    }

    Column {
        anchors { fill: parent; margins: 14 }
        spacing: 6
        Text { text: "Stil  (↑ ↓)"; color: "#aaa"; font.pixelSize: 16 }
        Repeater {
            model: bridge.styles
            Rectangle {
                width: parent.width; height: 34; radius: 6
                color: modelData === bridge.style ? "#1a73c8" : "#3a3a3a"
                Text { anchors.centerIn: parent; text: modelData; color: "white"; font.pixelSize: 17 }
                MouseArea { anchors.fill: parent; onClicked: bridge.style = modelData }
            }
        }
        Rectangle {
            width: parent.width; height: 34; radius: 6
            color: bridge.darkReady ? "#555" : "#3a3a3a"
            Text { anchors.centerIn: parent; color: "white"; font.pixelSize: 17
                   text: "Bereit dunkel: " + (bridge.darkReady ? "an" : "aus") + "  (D)" }
            MouseArea { anchors.fill: parent; onClicked: bridge.darkReady = !bridge.darkReady }
        }
        Item { width: 1; height: 10 }
        Text { text: "Bildschirm  (← →)"; color: "#aaa"; font.pixelSize: 16 }
        Repeater {
            model: bridge.screens
            Rectangle {
                width: parent.width; height: 34; radius: 6
                color: modelData === bridge.screen ? "#e2661f" : "#3a3a3a"
                Text { anchors.centerIn: parent; text: modelData; color: "white"; font.pixelSize: 17 }
                MouseArea { anchors.fill: parent; onClicked: bridge.screen = modelData }
            }
        }
    }
}
