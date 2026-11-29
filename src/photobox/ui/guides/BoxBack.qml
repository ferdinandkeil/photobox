// Back of the photobox (own drawing after photos): the back panel is held by two thumb
// screws at the bottom centre; unscrewed, it slides up and opens the compartment with the
// printer, the power strip and the Raspberry Pi. Coordinates relative to the drawing.
//   unscrew: 0..1  thumb screws turned out (counter-clockwise)
//   lift:    0..1  panel pushed up
//   highlight: ring around the screws
import QtQuick 2.15

Item {
    id: box
    property real unscrew: 0
    property real lift: 0
    property bool highlight: false
    readonly property SketchStyle s: SketchStyle {}
    readonly property real lw: Math.max(1.5, width * 0.006)
    readonly property real liftHeight: 0.26  // of the drawing height

    anchors.fill: parent

    // ---- compartment behind the panel (visible when it is lifted) -------------------------
    Canvas {
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d"), W = width, H = height
            ctx.reset(); ctx.lineWidth = box.lw; ctx.lineJoin = "round"
            function rect(x, y, w, h, fill, stroke, r) {
                ctx.beginPath()
                if (r) { ctx.moveTo(x * W + r, y * H); ctx.arcTo((x + w) * W, y * H, (x + w) * W, (y + h) * H, r)
                         ctx.arcTo((x + w) * W, (y + h) * H, x * W, (y + h) * H, r)
                         ctx.arcTo(x * W, (y + h) * H, x * W, y * H, r); ctx.arcTo(x * W, y * H, (x + w) * W, y * H, r)
                         ctx.closePath() }
                else ctx.rect(x * W, y * H, w * W, h * H)
                if (fill) { ctx.fillStyle = fill; ctx.fill() }
                if (stroke) { ctx.strokeStyle = stroke; ctx.stroke() }
            }
            // back wall and floor of the compartment
            rect(0.14, 0.64, 0.72, 0.3, "#dcdcdc", box.s.line)
            rect(0.14, 0.9, 0.72, 0.04, "#e2e2e2", box.s.line)
            // printer on the right (light blue: this is what the operator needs)
            rect(0.57, 0.71, 0.25, 0.16, box.s.part, box.s.dark, 6)
            rect(0.6, 0.735, 0.08, 0.04, "#ffffff", box.s.dark, 3)
            rect(0.77, 0.8, 0.03, 0.025, box.s.dark, null)
            // power strip with its red switch
            rect(0.2, 0.83, 0.33, 0.06, "#ffffff", box.s.line, 4)
            for (var i = 0; i < 4; ++i) rect(0.23 + i * 0.065, 0.845, 0.035, 0.03, "#f4f4f4", box.s.line, 3)
            rect(0.49, 0.847, 0.025, 0.025, "#d32f2f", null)
            // Raspberry Pi with the red add-on board, cables
            rect(0.3, 0.72, 0.14, 0.08, "#e06060", box.s.line, 3)
            ctx.beginPath(); ctx.moveTo(0.2 * W, 0.8 * H)
            ctx.bezierCurveTo(0.17 * W, 0.7 * H, 0.26 * W, 0.68 * H, 0.3 * W, 0.75 * H)
            ctx.moveTo(0.44 * W, 0.76 * H); ctx.bezierCurveTo(0.5 * W, 0.74 * H, 0.52 * W, 0.8 * H, 0.57 * W, 0.79 * H)
            ctx.strokeStyle = "#3a3a3c"; ctx.lineWidth = box.lw * 1.6; ctx.stroke()
            // power inlet (blue plug) at the bottom right, it stays when the panel moves
            ctx.lineWidth = box.lw
            rect(0.77, 0.875, 0.06, 0.05, "#ffffff", box.s.line, 3)
            rect(0.785, 0.882, 0.03, 0.036, "#2f5fbf", box.s.dark, 3)
            ctx.beginPath(); ctx.moveTo(0.8 * W, 0.918 * H); ctx.lineTo(0.8 * W, 1.0 * H)
            ctx.strokeStyle = "#222"; ctx.lineWidth = box.lw * 2.4; ctx.stroke()
        }
    }

    // ---- the back panel with its two thumb screws ------------------------------------------
    Item {
        id: panel
        anchors.fill: parent
        transform: Translate { y: -box.lift * box.liftHeight * box.height }

        Canvas {
            anchors.fill: parent
            onWidthChanged: requestPaint()
            onPaint: {
                var ctx = getContext("2d"), W = width, H = height
                ctx.reset(); ctx.lineWidth = box.lw; ctx.lineJoin = "round"
                // panel with a notch for the power inlet at the bottom right
                var x0 = 0.12 * W, x1 = 0.88 * W, y0 = 0.04 * H, y1 = 0.94 * H
                ctx.beginPath()
                ctx.moveTo(x0, y0); ctx.lineTo(x1, y0); ctx.lineTo(x1, y1)
                ctx.lineTo(0.84 * W, y1); ctx.lineTo(0.84 * W, 0.865 * H); ctx.lineTo(0.76 * W, 0.865 * H)
                ctx.lineTo(0.76 * W, y1); ctx.lineTo(x0, y1); ctx.closePath()
                ctx.fillStyle = "#f4f3ef"; ctx.fill(); ctx.strokeStyle = box.s.line; ctx.stroke()
                // the two halves of the panel
                ctx.beginPath(); ctx.moveTo(0.5 * W, y0); ctx.lineTo(0.5 * W, y1); ctx.stroke()
                // holes of the fixing screws at the top
                var holes = [[0.17, 0.1], [0.83, 0.1], [0.3, 0.06], [0.7, 0.06]]
                for (var i = 0; i < holes.length; ++i) {
                    ctx.beginPath(); ctx.arc(holes[i][0] * W, holes[i][1] * H, 0.008 * W, 0, 2 * Math.PI)
                    ctx.fillStyle = box.s.line; ctx.fill()
                }
            }
        }

        Repeater {
            model: [0.44, 0.56]
            Item {  // thumb screw: knurled head, turns counter-clockwise and comes out
                width: box.width * 0.06; height: width
                x: modelData * box.width - width / 2
                y: 0.905 * box.height - height / 2
                scale: 1 + 0.15 * box.unscrew
                Canvas {
                    anchors.fill: parent
                    rotation: -720 * box.unscrew
                    onWidthChanged: requestPaint()
                    onPaint: {
                        var ctx = getContext("2d"), r = width / 2
                        ctx.reset()
                        ctx.beginPath(); ctx.arc(r, r, r * 0.95, 0, 2 * Math.PI)
                        ctx.fillStyle = "#c9cbcf"; ctx.fill()
                        ctx.lineWidth = Math.max(1, r * 0.08); ctx.strokeStyle = box.s.dark; ctx.stroke()
                        for (var k = 0; k < 16; ++k) {  // knurl
                            var a = k * Math.PI / 8
                            ctx.beginPath()
                            ctx.moveTo(r + Math.cos(a) * r * 0.75, r + Math.sin(a) * r * 0.75)
                            ctx.lineTo(r + Math.cos(a) * r * 0.95, r + Math.sin(a) * r * 0.95)
                            ctx.stroke()
                        }
                        ctx.beginPath(); ctx.arc(r, r, r * 0.25, 0, 2 * Math.PI)
                        ctx.fillStyle = "#8a8c90"; ctx.fill()
                    }
                }
            }
        }
    }

    // ---- frame in front: side rails and top edge of the cabinet ----------------------------
    Canvas {
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d"), W = width, H = height
            ctx.reset(); ctx.lineWidth = box.lw; ctx.lineJoin = "round"
            ctx.fillStyle = "#f6f6f4"; ctx.strokeStyle = box.s.line
            ctx.beginPath(); ctx.rect(0.06 * W, 0.0 * H, 0.06 * W, 0.96 * H); ctx.fill(); ctx.stroke()
            ctx.beginPath(); ctx.rect(0.88 * W, 0.0 * H, 0.06 * W, 0.96 * H); ctx.fill(); ctx.stroke()
        }
    }

    Rectangle {  // ring around the thumb screws
        visible: box.highlight
        width: box.width * 0.24; height: box.height * 0.11
        x: 0.5 * box.width - width / 2; y: 0.905 * box.height - height / 2
        radius: height / 2
        color: "transparent"
        border { color: "#e53935"; width: Math.max(3, box.width * 0.008) }
        SequentialAnimation on scale {
            running: box.highlight; loops: Animation.Infinite
            NumberAnimation { from: 1; to: 1.12; duration: 600; easing.type: Easing.InOutQuad }
            NumberAnimation { from: 1.12; to: 1; duration: 600; easing.type: Easing.InOutQuad }
        }
    }
}
