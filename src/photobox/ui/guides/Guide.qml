// A guide: a sequence of Steps shown one after the other, in a loop.
// The current step's picture fills the upper area, its caption sits below.
import QtQuick 2.15

Item {
    id: guide

    default property alias content: stepArea.data
    property bool autoplay: true
    property int current: 0
    readonly property var steps: {
        var list = []
        for (var i = 0; i < stepArea.children.length; ++i)
            if (stepArea.children[i].isGuideStep) list.push(stepArea.children[i])
        return list
    }
    readonly property var step: steps.length > 0 ? steps[Math.min(current, steps.length - 1)] : null
    readonly property color accent: "#1a73c8"

    function next() { current = (current + 1) % Math.max(1, steps.length); timer.restart() }
    function previous() {
        current = (current - 1 + steps.length) % Math.max(1, steps.length); timer.restart()
    }

    onStepsChanged: {
        for (var i = 0; i < steps.length; ++i) steps[i].number = i + 1
        activate()
    }
    onCurrentChanged: activate()
    function activate() {
        for (var i = 0; i < steps.length; ++i) steps[i].active = (i === current)
    }

    Timer {
        id: timer
        interval: guide.step ? guide.step.duration * 1000 : 5000
        running: guide.autoplay && guide.steps.length > 1
        repeat: true
        onTriggered: guide.next()
    }

    Rectangle {
        id: card
        anchors.fill: parent
        radius: 16
        color: "white"
    }

    Item {
        id: stepArea
        anchors { left: parent.left; right: parent.right; top: parent.top; bottom: caption.top
                  margins: 24 }
    }

    Row {
        id: caption
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 24 }
        // fixed: as high as the longest caption, so the picture never changes size
        height: Math.max(badge.height, guide.captionHeight)
        spacing: 20

        Rectangle {
            id: badge
            width: 64; height: 64; radius: 32
            color: guide.accent
            Text {
                anchors.centerIn: parent
                text: guide.step ? guide.step.number : ""
                color: "white"; font.pixelSize: 36; font.bold: true
            }
        }
        Column {
            id: texts
            width: caption.width - badge.width - caption.spacing
            spacing: 6
            Text {
                width: parent.width
                text: guide.step ? guide.step.title : ""
                wrapMode: Text.WordWrap
                color: "#111"; font.pixelSize: 36; font.bold: true
            }
            Text {
                width: parent.width
                text: guide.step ? guide.step.text : ""
                visible: text !== ""
                wrapMode: Text.WordWrap
                color: "#333"; font.pixelSize: 28
            }
        }
    }

    // Invisible copies of all captions to measure the highest one
    readonly property real captionHeight: {
        var h = 0
        for (var i = 0; i < measure.count; ++i) {
            var item = measure.itemAt(i)
            if (item) h = Math.max(h, item.height)
        }
        return h
    }
    Item {
        opacity: 0
        width: texts.width
        Repeater {
            id: measure
            model: guide.steps.length
            Column {
                width: parent.width
                spacing: texts.spacing
                Text {
                    width: parent.width
                    text: guide.steps[index].title
                    wrapMode: Text.WordWrap
                    font.pixelSize: 36; font.bold: true
                }
                Text {
                    width: parent.width
                    text: guide.steps[index].text
                    visible: text !== ""
                    wrapMode: Text.WordWrap
                    font.pixelSize: 28
                }
            }
        }
    }

    // Step dots: where in the guide we are
    Row {
        anchors { right: parent.right; top: parent.top; margins: 20 }
        spacing: 10
        visible: guide.steps.length > 1
        Repeater {
            model: guide.steps.length
            Rectangle {
                width: 16; height: 16; radius: 8
                color: index === guide.current ? guide.accent : "#ccc"
            }
        }
    }
}
