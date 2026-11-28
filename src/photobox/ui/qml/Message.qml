// Placeholder view: title and text, centered.
import QtQuick 2.15

Item {
    property alias title: titleText.text
    property alias text: bodyText.text
    property color accent: "white"

    Column {
        anchors.centerIn: parent
        width: parent.width * 0.8
        spacing: 30
        Text {
            id: titleText
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: accent
            font.pixelSize: 64; font.bold: true
        }
        Text {
            id: bodyText
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: "white"
            font.pixelSize: 36
        }
    }
}
