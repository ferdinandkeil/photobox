// A drawing split into layers (assets/guides/<name>/<layer>.png, all of the same size) with
// its geometry from <name>.json. Children are layers (Layer, Flap, Slide) filling the drawing.
import QtQuick 2.15

Item {
    id: scene
    property string name
    readonly property var meta: guideScenes[name] || null
    default property alias layers: drawing.data

    anchors.fill: parent

    Item {
        id: drawing
        readonly property string name: scene.name
        readonly property var meta: scene.meta
        readonly property real time: scene.parent && scene.parent.time !== undefined ? scene.parent.time : 0
        readonly property real aspect: meta ? meta.width / meta.height : 1.5
        width: Math.min(scene.width, scene.height * aspect)
        height: width / aspect
        anchors.centerIn: parent
        clip: true  // moving parts disappear at the edge of the drawing
        visible: scene.meta !== null
    }

    Rectangle {
        visible: scene.meta === null
        anchors.fill: drawing
        color: "#f2f2f2"
        border { color: "#bbb"; width: 3 }
        radius: 12
        Text {
            anchors.centerIn: parent
            width: parent.width * 0.9
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            text: "Abbildung fehlt: " + scene.name
            color: "#777"; font.pixelSize: 28
        }
    }
}
