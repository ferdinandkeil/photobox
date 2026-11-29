// Main window: one view per state of the flow, the button labels below.
// Guest screens follow the chosen style (Theme.qml); operator screens (checklist, check,
// errors) have the neutral service look in every style, so that they stand out.
import QtQuick 2.15
import QtQuick.Window 2.15

Window {
    id: root
    width: 1280
    height: 1024
    visible: true
    color: "black"
    title: "Photobox"

    // Set from Python: true on the device (fullscreen, no simulation bar)
    property bool simulation: true

    readonly property int barHeight: simulation ? 90 : 0

    Theme { id: theme; name: bridge.style; dark: bridge.darkReady && bridge.state === "ready" }
    readonly property var s: theme.c
    readonly property var service: theme.service
    readonly property bool serviceScreen: ["startup", "checking", "error", "verifying", "fixed"]
                                          .indexOf(bridge.state) >= 0

    Item {
        id: screen
        anchors { left: parent.left; right: parent.right; top: parent.top; bottom: simBar.top }
        focus: true

        // Keys 1–4 act as the four buttons in the simulation
        Keys.onPressed: function (event) {
            if (event.key === Qt.Key_Escape && !event.isAutoRepeat) {
                escHold.start()  // to the desktop, only with a keyboard attached
                event.accepted = true
                return
            }
            if (!root.simulation || event.isAutoRepeat) return
            if (event.key >= Qt.Key_1 && event.key <= Qt.Key_4) {
                bridge.pressButton(event.key - Qt.Key_0)
                event.accepted = true
            }
        }
        Keys.onReleased: function (event) {
            if (event.key === Qt.Key_Escape && !event.isAutoRepeat) {
                escHold.stop()
                event.accepted = true
                return
            }
            if (!root.simulation || event.isAutoRepeat) return
            if (event.key >= Qt.Key_1 && event.key <= Qt.Key_4) {
                bridge.releaseButton(event.key - Qt.Key_0)
                event.accepted = true
            }
        }

        Rectangle {  // background: style or service look
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: root.serviceScreen ? root.service.bgTop : root.s.bgTop }
                GradientStop { position: 1; color: root.serviceScreen ? root.service.bgBottom : root.s.bgBottom }
            }
        }

        Decoration {  // only on the start screen; it must not cover titles, guides or photos
            anchors { left: parent.left; right: parent.right; top: parent.top; bottom: buttonBar.top }
            kind: bridge.state === "ready" ? root.s.deco : "none"
            dark: !!root.s.isDark
        }

        Loader {
            anchors { left: parent.left; right: parent.right; top: parent.top; bottom: buttonBar.top }
            sourceComponent: {
                switch (bridge.state) {
                case "startup": return startupView
                case "checking": return checkingView
                case "ready": return readyView
                case "countdown": return countdownView
                case "capturing": return capturingView
                case "assembling": return assemblingView
                case "saving": return savingView
                case "result": return resultView
                case "printing": return printingView
                case "error": return errorView
                case "verifying": return verifyingView
                case "fixed": return fixedView
                }
                return checkingView
            }
        }

        ButtonBar {
            id: buttonBar
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            s: root.s
            labels: bridge.labels
            holding: bridge.holding
            holdSeconds: bridge.holdSeconds
            // on the result, "Fertig" fills up until the box returns to ready by itself
            timed: bridge.state === "result" ? 4 : 0
            timedSeconds: bridge.resultSeconds
        }

        Rectangle {  // short hint above the buttons, e.g. "Zum Abbrechen gedrückt halten"
            visible: bridge.hint !== ""
            anchors { bottom: buttonBar.top; horizontalCenter: parent.horizontalCenter; bottomMargin: 16 }
            width: hintText.width + 60; height: 64
            radius: 32
            color: "#e6222222"
            Text {
                id: hintText
                anchors.centerIn: parent
                text: bridge.hint
                color: "white"
                font.family: root.s.body; font.pixelSize: 32; font.bold: true
            }
        }
    }

    // ---- Esc held for 3 s: leave to the desktop ---------------------------------------
    Item {
        id: escHold
        property real progress: 0
        function start() { fill.restart() }
        function stop() { fill.stop(); progress = 0 }
        NumberAnimation {
            id: fill
            target: escHold; property: "progress"
            from: 0; to: 1; duration: 3000
            onFinished: bridge.leaveToDesktop()
        }
    }
    Rectangle {
        visible: escHold.progress > 0
        anchors.centerIn: parent
        width: 620; height: 190; radius: 24
        color: "#ee222222"
        z: 100
        Column {
            anchors.centerIn: parent
            spacing: 26
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Zum Desktop: Esc gedrückt halten"
                color: "white"; font.family: root.service.body; font.pixelSize: 34; font.bold: true
            }
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                width: 480; height: 16; radius: 8; color: "#555"
                Rectangle {
                    width: Math.max(16, parent.width * escHold.progress); height: parent.height
                    radius: 8; color: "#4a9bf0"
                }
            }
        }
    }

    // ---- views ---------------------------------------------------------------------------

    // Title and text centred, in the style (guest screens) or the service look
    component Message: Item {
        property alias title: titleText.text
        property alias text: bodyText.text
        property bool service: root.serviceScreen
        property color titleColor: service ? root.service.fg : root.s.fg
        Column {
            anchors.centerIn: parent
            width: parent.width * 0.85
            spacing: 28
            Text {
                id: titleText
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                color: titleColor
                font.family: service ? root.service.head : root.s.head
                font.pixelSize: service ? 64 : root.s.headSize * 0.7
                font.bold: true
            }
            Text {
                id: bodyText
                width: parent.width
                visible: text !== ""
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                color: service ? root.service.fgSoft : root.s.fgSoft
                font.family: service ? root.service.body : root.s.body
                font.pixelSize: 40
            }
        }
    }

    // Operator screen with a guide: title in the font of the guide captions, guide below
    component GuidePage: Item {
        property alias title: guideTitle.text
        property alias color: guideTitle.color
        property string guide
        Text {
            id: guideTitle
            anchors { top: parent.top; left: parent.left; right: parent.right; topMargin: 26 }
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            color: root.service.fg
            font.pixelSize: 54; font.bold: true  // application font, as the guide captions
        }
        Loader {
            active: parent.guide !== ""
            source: parent.guide
            anchors { top: guideTitle.bottom; bottom: parent.bottom; left: parent.left
                      right: parent.right; margins: 26 }
        }
    }

    Component {
        id: startupView
        GuidePage { title: "Photobox vorbereiten"; guide: bridge.guideUrl("startup") }
    }

    Component {
        id: checkingView
        Item {
            ProgressBar {
                anchors.centerIn: parent; tint: "#1a73c8"
                progress: bridge.progress; step: bridge.progressStep
            }
        }
    }

    Component {
        id: readyView
        Item {
          Column {
            anchors.centerIn: parent
            spacing: 28
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.s.readyTitle
                color: root.s.fg
                font.family: root.s.head; font.pixelSize: root.s.headSize; font.bold: true
            }
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Drück den roten Knopf und schau in die Kamera."
                color: root.s.fgSoft
                font.family: root.s.body; font.pixelSize: 40
            }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 18
                Repeater {
                    model: [bridge.shots === 1 ? "1 Foto" : bridge.shots + " Fotos",
                            bridge.shots > 1 ? "Collage" : "",
                            bridge.printingEnabled ? "Sofort gedruckt" : ""].filter(function (x) { return x })
                    Rectangle {
                        radius: root.s.radius; color: root.s.chip
                        width: chipText.width + 48; height: 64
                        Text {
                            id: chipText
                            anchors.centerIn: parent
                            text: modelData
                            color: root.s.chipFg
                            font.family: root.s.body; font.pixelSize: 30
                        }
                    }
                }
            }
          }
        }
    }

    Component {
        id: countdownView
        Item {
            LivePreview { anchors.fill: parent }
            Rectangle {
                anchors.centerIn: parent
                width: 300; height: 300; radius: 150
                color: root.s.overlay; border.color: root.s.accent; border.width: 10
                Text {
                    anchors.centerIn: parent
                    text: bridge.countdown
                    color: root.s.overlayFg
                    font.family: root.s.head; font.pixelSize: 200; font.bold: true
                }
            }
            Rectangle {
                anchors { top: parent.top; horizontalCenter: parent.horizontalCenter; topMargin: 26 }
                radius: root.s.radius; color: root.s.overlay
                width: shotText.width + 60; height: 70
                Text {
                    id: shotText
                    anchors.centerIn: parent
                    text: "Foto " + (bridge.shot + 1) + " von " + bridge.shots
                    color: root.s.overlayFg
                    font.family: root.s.body; font.pixelSize: 36; font.bold: true
                }
            }
            Rectangle {  // the camera lens sits centred below the screen
                anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: 16 }
                radius: root.s.radius; color: root.s.overlay
                width: lensText.width + 60; height: 64
                Text {
                    id: lensText
                    anchors.centerIn: parent
                    text: "↓  Hier in die Kamera schauen  ↓"
                    color: root.s.overlayFg
                    font.family: root.s.body; font.pixelSize: 30; font.bold: true
                }
            }
        }
    }

    Component {
        id: capturingView
        Rectangle { color: "white" }   // flash effect on screen
    }

    Component {
        id: assemblingView
        Item {
            Column {
                anchors.centerIn: parent
                spacing: 40
                ProgressBar {
                    anchors.horizontalCenter: parent.horizontalCenter; tint: root.s.accent
                    progress: bridge.progress; step: bridge.progressStep
                    creep: 1000
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "Die Fotos werden zusammengesetzt …"
                    color: root.s.fgSoft
                    font.family: root.s.body; font.pixelSize: 40
                }
            }
        }
    }

    // The collage in a frame of the style
    component CollageFrame: Rectangle {
        color: "white"
        radius: root.s.photoRadius
        border.color: root.s.photoBorder
        border.width: root.s.photoBorder === "transparent" ? 0 : 6
        Image {
            anchors { fill: parent; margins: 14 }
            source: bridge.collageUrl
            cache: false
            fillMode: Image.PreserveAspectFit
        }
    }

    Component {
        id: resultView
        Item {
            Text {
                id: resultTitle
                anchors { top: parent.top; horizontalCenter: parent.horizontalCenter; topMargin: 20 }
                text: root.s.resultTitle
                color: root.s.fg
                font.family: root.s.head; font.pixelSize: root.s.headSize * 0.6; font.bold: true
            }
            CollageFrame {
                anchors { top: resultTitle.bottom; bottom: parent.bottom; horizontalCenter: parent.horizontalCenter
                          topMargin: 16; bottomMargin: 16 }
                width: height * 1.5
            }
        }
    }

    Component {
        id: savingView
        Item {
            Column {
                id: savingHead
                anchors { top: parent.top; horizontalCenter: parent.horizontalCenter; topMargin: 30 }
                spacing: 14
                ProgressBar {
                    anchors.horizontalCenter: parent.horizontalCenter; tint: root.s.accent
                    progress: bridge.progress; step: bridge.progressStep
                    creep: 1000
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "Die Fotos werden gespeichert …"
                    color: root.s.fgSoft
                    font.family: root.s.body; font.pixelSize: 32
                }
            }
            CollageFrame {
                anchors { top: savingHead.bottom; bottom: parent.bottom; horizontalCenter: parent.horizontalCenter
                          topMargin: 16; bottomMargin: 16 }
                width: height * 1.5
            }
        }
    }

    Component {
        id: printingView
        Item {
            PrinterAnimation {
                anchors.centerIn: parent
                s: root.s
                image: bridge.collageUrl
            }
        }
    }

    Component {
        id: verifyingView
        Item {
            Column {
                anchors.centerIn: parent
                spacing: 40
                BusyBar { anchors.horizontalCenter: parent.horizontalCenter; tint: "#1a73c8" }
                Text {  // what is being checked, for the operator
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: bridge.checkText
                    color: root.service.fgSoft
                    font.family: root.service.body; font.pixelSize: 34
                }
            }
        }
    }

    Component {
        id: fixedView
        Item {
            Column {
                anchors.centerIn: parent
                spacing: 36
                Canvas {  // green disc, the tick drawn in
                    id: tick
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 220; height: 220
                    property real progress: 0
                    NumberAnimation on progress { from: 0; to: 1; duration: 800; easing.type: Easing.OutCubic }
                    onProgressChanged: requestPaint()
                    onPaint: {
                        var ctx = getContext("2d")
                        ctx.reset()
                        ctx.beginPath(); ctx.arc(110, 110, 106, 0, 2 * Math.PI)
                        ctx.fillStyle = root.service.ok; ctx.fill()
                        // tick: two strokes, drawn according to progress
                        var p1 = [62, 114], p2 = [96, 148], p3 = [160, 80]
                        var l1 = Math.hypot(p2[0] - p1[0], p2[1] - p1[1])
                        var l2 = Math.hypot(p3[0] - p2[0], p3[1] - p2[1])
                        var d = progress * (l1 + l2)
                        ctx.beginPath(); ctx.moveTo(p1[0], p1[1])
                        if (d <= l1) ctx.lineTo(p1[0] + (p2[0] - p1[0]) * d / l1, p1[1] + (p2[1] - p1[1]) * d / l1)
                        else {
                            ctx.lineTo(p2[0], p2[1])
                            var e = (d - l1) / l2
                            ctx.lineTo(p2[0] + (p3[0] - p2[0]) * e, p2[1] + (p3[1] - p2[1]) * e)
                        }
                        ctx.lineWidth = 22; ctx.lineCap = "round"; ctx.lineJoin = "round"
                        ctx.strokeStyle = "white"; ctx.stroke()
                    }
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "Behoben – es geht weiter!"
                    color: root.service.fg; font.family: root.service.head; font.pixelSize: 56; font.bold: true
                }
            }
        }
    }

    Component {
        id: errorView
        Item {
            Rectangle {
                id: notFixedBanner
                visible: bridge.notFixed
                anchors { top: parent.top; horizontalCenter: parent.horizontalCenter; topMargin: 20 }
                width: notFixedText.width + 60; height: notFixedText.height + 20
                radius: 12
                color: root.service.error
                Text {
                    id: notFixedText
                    anchors.centerIn: parent
                    text: "Noch nicht behoben"
                    color: "white"; font.pixelSize: 36; font.bold: true
                }
            }
            GuidePage {
                visible: !!bridge.errorGuideUrl
                anchors { fill: parent; topMargin: bridge.notFixed ? 70 : 0 }
                title: bridge.errorTitle
                color: root.service.error
                guide: bridge.errorGuideUrl
            }
            Message {
                visible: !bridge.errorGuideUrl
                anchors.fill: parent
                titleColor: root.service.error
                title: bridge.errorTitle
                text: bridge.errorText
            }
        }
    }

    // ---- simulation bar: button lights (right to left as on the box) and flash -------------

    Rectangle {
        id: simBar
        visible: root.simulation
        height: root.barHeight
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        color: "#202020"

        Row {
            anchors.centerIn: parent
            spacing: 30
            Repeater {
                model: [4, 3, 2, 1]
                delegate: Column {
                    spacing: 4
                    Rectangle {
                        width: 50; height: 50; radius: 25
                        anchors.horizontalCenter: parent.horizontalCenter
                        border.color: "#888"; border.width: 2
                        color: bridge.lights[modelData - 1]
                               ? (modelData === 1 ? "#ff3030" : "#ffd040") : "#333"
                        MouseArea {
                            anchors.fill: parent
                            onPressed: bridge.pressButton(modelData)
                            onReleased: bridge.releaseButton(modelData)
                        }
                    }
                    Text {
                        text: "Taste " + modelData
                        color: "#aaa"; font.pixelSize: 14
                        anchors.horizontalCenter: parent.horizontalCenter
                    }
                }
            }
            Rectangle { width: 2; height: 60; color: "#555" }
            Column {
                spacing: 4
                Rectangle {
                    width: 50; height: 50; radius: 8
                    anchors.horizontalCenter: parent.horizontalCenter
                    color: Qt.rgba(1, 1, 1, bridge.flash)
                    border.color: "#888"; border.width: 2
                }
                Text {
                    text: "Blitz " + Math.round(bridge.flash * 100) + " %"
                    color: "#aaa"; font.pixelSize: 14
                    anchors.horizontalCenter: parent.horizontalCenter
                }
            }
        }
    }
}
