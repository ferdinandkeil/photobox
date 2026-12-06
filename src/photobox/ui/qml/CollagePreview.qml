// Window of photobox-collage-preview: the collage as it would be printed, updated on changes.
import QtQuick 2.15
import QtQuick.Window 2.15

Window {
    visible: true
    width: 1248; height: 832
    color: "#666666"
    title: "Photobox: Collage-Vorschau"

    Image {
        anchors.fill: parent
        anchors.margins: 20
        source: preview.url
        cache: false
        fillMode: Image.PreserveAspectFit
    }
}
