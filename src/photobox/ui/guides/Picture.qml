// An illustration from assets/guides, scaled to fit. Children (Arrow, Highlight, …) are
// placed in coordinates relative to the drawing: 0..1 across its width and height.
// Without the image file a placeholder with the name is shown; the box stays usable.
import QtQuick 2.15

Item {
    id: picture
    property string name
    property bool active: parent && parent.active !== undefined ? parent.active : true
    default property alias overlays: drawing.data

    anchors.fill: parent

    Image {
        id: image
        anchors.fill: parent
        source: picture.name ? guideAssets + "/" + picture.name + ".png" : ""
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        asynchronous: false
    }

    // Area actually covered by the drawing (letterboxed inside the item)
    Item {
        id: drawing
        property bool active: picture.active
        x: (picture.width - width) / 2
        y: (picture.height - height) / 2
        width: image.status === Image.Ready ? image.paintedWidth : picture.width * 0.8
        height: image.status === Image.Ready ? image.paintedHeight : picture.height * 0.8
    }

    Rectangle {
        visible: image.status !== Image.Ready
        anchors.fill: drawing
        color: "#f2f2f2"
        border { color: "#bbb"; width: 3 }
        radius: 12
        Text {
            anchors.centerIn: parent
            width: parent.width * 0.9
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            text: "Abbildung fehlt: " + picture.name
            color: "#777"; font.pixelSize: 28
        }
    }
}
