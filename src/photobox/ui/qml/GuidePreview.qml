// Guide preview window for the PC: ← / → step, space pauses, R reloads.
// The QML files are reloaded automatically when they change.
import QtQuick 2.15
import QtQuick.Window 2.15

Window {
    id: root
    width: 1280
    height: 1024
    visible: true
    color: "black"
    title: "Anleitung: " + preview.name

    Item {
        anchors.fill: parent
        focus: true
        Keys.onPressed: function (event) {
            var guide = loader.item
            if (event.key === Qt.Key_R) preview.reload()
            if (!guide) return
            if (event.key === Qt.Key_Right) guide.next()
            else if (event.key === Qt.Key_Left) guide.previous()
            else if (event.key === Qt.Key_Space) guide.autoplay = !guide.autoplay
            else return
            event.accepted = true
        }

        // Same geometry as the error view of the box: title, guide, button bar
        Text {
            id: title
            anchors { top: parent.top; left: parent.left; right: parent.right; topMargin: 30 }
            horizontalAlignment: Text.AlignHCenter
            text: preview.title
            color: "#ff5050"; font.pixelSize: 56; font.bold: true
        }
        Loader {
            id: loader
            source: preview.url
            anchors { top: title.bottom; bottom: bar.top; left: parent.left; right: parent.right
                      margins: 30 }
            onLoaded: { item.current = preview.startStep; item.autoplay = preview.autoplay }
        }
        Text {
            id: bar
            anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 20 }
            height: 80
            verticalAlignment: Text.AlignVCenter
            text: loader.status === Loader.Error ? "QML-Fehler, siehe Konsole"
                  : "← → Schritt   Leertaste Pause" + (loader.item && !loader.item.autoplay ? " (angehalten)" : "")
                    + "   R neu laden"
            color: "#888"; font.pixelSize: 22
        }
    }
}
