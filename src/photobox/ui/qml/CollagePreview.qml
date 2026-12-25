// Window of photobox-collage-preview: the collage as it would be printed, with a side panel
// to switch style, background and motif and to type the motif text. Plain QtQuick only.
import QtQuick 2.15
import QtQuick.Window 2.15

Window {
    id: win
    visible: true
    width: 1560; height: 860
    color: "#5f6368"
    title: "Photobox: Collage-Vorschau"

    readonly property string uiFont: "Nunito"
    readonly property var styleLabels: ({
        "standard": "Standard", "disco": "Disco", "hochzeit": "Hochzeit",
        "geburtstag": "Geburtstag", "babyparty": "Babyparty", "rocknroll": "Rock'n'Roll", "weihnachten": "Weihnachten"
    })

    FontLoader { source: "../fonts/Nunito-Regular.ttf" }
    FontLoader { source: "../fonts/Nunito-Bold.ttf" }

    // A selectable chip: highlighted when `selected`
    component Chip: Rectangle {
        property string label
        property bool selected: false
        signal clicked()
        implicitWidth: Math.min(chipText.implicitWidth + 28, 290)
        implicitHeight: 36
        radius: 18
        color: selected ? "#1a73c8" : (area.containsMouse ? "#e2ecf8" : "#ffffff")
        border.color: selected ? "#1a73c8" : "#c9ced6"
        Text {
            id: chipText
            anchors.centerIn: parent
            width: Math.min(implicitWidth, parent.width - 20)
            elide: Text.ElideMiddle
            text: parent.label
            font.family: win.uiFont; font.pixelSize: 16; font.bold: parent.selected
            color: parent.selected ? "#ffffff" : "#1d2433"
        }
        MouseArea {
            id: area
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: parent.clicked()
        }
    }

    component Heading: Text {
        font.family: win.uiFont; font.pixelSize: 15; font.bold: true
        color: "#5b6472"; font.capitalization: Font.AllUppercase
    }

    // ---- collage --------------------------------------------------------------------------
    Item {
        anchors { left: parent.left; top: parent.top; bottom: parent.bottom; right: panel.left }
        anchors.margins: 20
        Image {
            id: collage
            anchors { left: parent.left; right: parent.right; top: parent.top; bottom: notes.top }
            anchors.bottomMargin: 10
            source: preview.url
            cache: false
            asynchronous: false
            fillMode: Image.PreserveAspectFit
        }
        Text {
            id: notes
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: text ? implicitHeight : 0
            text: preview.warnings
            wrapMode: Text.Wrap
            font.family: win.uiFont; font.pixelSize: 15
            color: "#ffd27a"
        }
    }

    // ---- settings panel -------------------------------------------------------------------
    Rectangle {
        id: panel
        anchors { right: parent.right; top: parent.top; bottom: parent.bottom }
        width: 340
        color: "#f7f4ee"

        Flickable {
            anchors.fill: parent
            anchors.margins: 20
            contentHeight: column.height
            clip: true

            Column {
                id: column
                width: parent.width
                spacing: 10

                Heading { text: "Stil" }
                Flow {
                    width: parent.width; spacing: 8
                    Repeater {
                        model: preview.styles
                        Chip {
                            label: win.styleLabels[modelData] || modelData
                            selected: preview.style === modelData
                            onClicked: preview.style = modelData
                        }
                    }
                }

                Item { width: 1; height: 10 }
                Heading { text: "Hintergrund" }
                Flow {
                    width: parent.width; spacing: 8
                    Repeater {
                        model: preview.choices
                        Chip {
                            label: modelData.label
                            selected: preview.background === modelData.value
                            onClicked: preview.background = modelData.value
                        }
                    }
                }

                Item { width: 1; height: 10 }
                Heading { text: "Motiv" }
                Flow {
                    width: parent.width; spacing: 8
                    Repeater {
                        model: preview.choices
                        Chip {
                            label: modelData.label
                            selected: preview.motif === modelData.value
                            onClicked: preview.motif = modelData.value
                        }
                    }
                }

                Item { width: 1; height: 10 }
                Heading { text: "Motivtext" }
                Rectangle {
                    width: parent.width; height: 44
                    radius: 8
                    color: "#ffffff"
                    border.color: input.activeFocus ? "#1a73c8" : "#c9ced6"
                    border.width: input.activeFocus ? 2 : 1
                    TextInput {
                        id: input
                        anchors.fill: parent
                        anchors.leftMargin: 12; anchors.rightMargin: 12
                        verticalAlignment: TextInput.AlignVCenter
                        clip: true
                        selectByMouse: true
                        font.family: win.uiFont; font.pixelSize: 18
                        color: "#1d2433"
                        text: preview.text
                        onTextEdited: preview.text = text
                    }
                    Text {  // hint while empty: the style's own text
                        anchors.fill: input
                        verticalAlignment: Text.AlignVCenter
                        visible: !input.text
                        elide: Text.ElideRight
                        text: preview.style, preview.defaultText()
                        font: input.font
                        color: "#9aa1ab"
                    }
                }
                Text {
                    width: parent.width
                    wrapMode: Text.Wrap
                    text: "| beginnt eine neue Zeile. Leer: Text des Stils. "
                        + "Den Text zeigen nur SVG-Motive mit Textfeld."
                    font.family: win.uiFont; font.pixelSize: 14
                    color: "#5b6472"
                }
            }
        }
    }
}
