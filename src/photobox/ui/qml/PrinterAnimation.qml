// A small printer (own drawing) from which the collage comes out, again and again.
import QtQuick 2.15

Item {
    id: anim
    property var s  // style (Theme.s)
    property url image
    width: 560; height: 520

    // the photo slides out of the slot below the printer's front
    Item {
        id: paperArea
        x: 110; y: 190; width: 340; height: 330
        clip: true
        Rectangle {
            id: paper
            width: 300; height: 200
            x: 20
            color: "white"
            border.color: "#cfcfcf"; border.width: 2
            Image {
                anchors { fill: parent; margins: 10 }
                source: anim.image
                cache: false
                fillMode: Image.PreserveAspectFit
            }
            SequentialAnimation on y {
                loops: Animation.Infinite
                NumberAnimation { from: -210; to: 20; duration: 2600; easing.type: Easing.InOutQuad }
                PauseAnimation { duration: 900 }
                NumberAnimation { to: -210; duration: 0 }
                PauseAnimation { duration: 300 }
            }
        }
    }

    // printer body (drawn above the paper's start so the photo seems to come out of the slot)
    Rectangle {
        x: 40; y: 40; width: 480; height: 170
        radius: 28
        color: "white"
        border.color: "#6e6e70"; border.width: 4
        Rectangle {  // screen
            x: 40; y: 34; width: 120; height: 70; radius: 10
            color: anim.s ? anim.s.chip : "#e2ecf8"
            border.color: "#6e6e70"; border.width: 3
        }
        Rectangle {  // power light
            x: 400; y: 50; width: 22; height: 22; radius: 11
            color: anim.s ? anim.s.accent : "#1a73c8"
            SequentialAnimation on opacity {
                loops: Animation.Infinite
                NumberAnimation { from: 1; to: 0.3; duration: 600 }
                NumberAnimation { from: 0.3; to: 1; duration: 600 }
            }
        }
        Rectangle {  // paper slot
            x: 70; y: 140; width: 340; height: 14; radius: 7
            color: "#3a3a3c"
        }
    }
}
