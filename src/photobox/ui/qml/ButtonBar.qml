// Labels for the four buttons below the monitor, in their physical order:
// button 4 on the left … button 1 (red) on the right. Empty slots stay invisible.
import QtQuick 2.15

Item {
    id: bar
    height: 110

    Row {
        anchors.fill: parent
        Repeater {
            model: [4, 3, 2, 1]
            delegate: Item {
                width: bar.width / 4
                height: bar.height
                readonly property string label: bridge.labels[modelData - 1]
                readonly property bool red: modelData === 1

                Rectangle {
                    visible: label !== ""
                    anchors { fill: parent; margins: 12 }
                    radius: 16
                    color: red ? "#c62828" : "#2e2e2e"
                    border.color: red ? "#ff8080" : "#ffd040"
                    border.width: 3
                    Text {
                        anchors.centerIn: parent
                        text: label
                        color: "white"
                        font.pixelSize: 36; font.bold: true
                    }
                }
                // Arrow pointing down to the physical button
                Text {
                    visible: label !== ""
                    anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: -6 }
                    text: "▼"
                    color: red ? "#ff8080" : "#ffd040"
                    font.pixelSize: 22
                }
            }
        }
    }
}
