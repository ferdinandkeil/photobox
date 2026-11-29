// Back of the photobox (own drawing after photos): the box is square; the back panel is held
// by two thumb screws at the bottom centre; unscrewed, it slides up and opens the compartment
// with the printer, the power strip and the Raspberry Pi. Coordinates relative to the drawing,
// which is square as well (Sketch aspect 1).
// The box including its side rails is square: drawn in a frame of x 0.08 … 0.92, y 0.1 … 0.82
// and mapped to x 0.14 … 0.86, y 0.18 … 0.9 of the drawing (see mapX, mapY).
//   unscrew: 0..1  thumb screws turned out (counter-clockwise)
//   lift:    0..1  panel pushed up
import QtQuick 2.15

Item {
    id: box
    property real unscrew: 0
    property real nuts: 1  // 0..1 visibility of the thumb nuts (0 = taken off)
    property real lift: 0
    readonly property SketchStyle s: SketchStyle {}
    readonly property real lw: Math.max(1.5, width * 0.006)
    readonly property real liftHeight: 0.24  // of the drawing height
    // the square panel: x 0.14 … 0.86, y 0.1 … 0.82; screws on its bottom edge
    readonly property real screwY: 0.79
    readonly property real sx: 0.72 / 0.84  // squeezes the drawing frame horizontally
    function mapX(x) { return 0.5 + (x - 0.5) * sx }
    function mapY(y) { return y + 0.08 }
    function frame(ctx, W, H) {  // apply the mapping to a canvas
        ctx.translate(W * (0.5 - 0.5 * sx), H * 0.08)
        ctx.scale(sx, 1)
    }

    anchors.fill: parent

    // ---- compartment behind the panel (visible when it is lifted) -------------------------
    Canvas {
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d"), W = width, H = height
            ctx.reset(); box.frame(ctx, W, H); ctx.lineWidth = box.lw; ctx.lineJoin = "round"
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
            // flush with the inner edges of the side rails and the bottom of the panel
            rect(0.14, 0.58, 0.72, 0.24, "#dcdcdc", box.s.line)
            rect(0.14, 0.79, 0.72, 0.03, "#e2e2e2", box.s.line)
            // printer on the right (light blue: this is what the operator needs)
            rect(0.57, 0.63, 0.24, 0.13, box.s.part, box.s.dark, 6)
            rect(0.6, 0.65, 0.08, 0.035, "#ffffff", box.s.dark, 3)
            rect(0.76, 0.71, 0.03, 0.02, box.s.dark, null)
            // power strip with its red switch
            rect(0.21, 0.73, 0.32, 0.05, "#ffffff", box.s.line, 4)
            for (var i = 0; i < 4; ++i) rect(0.24 + i * 0.063, 0.742, 0.034, 0.026, "#f4f4f4", box.s.line, 3)
            rect(0.49, 0.744, 0.024, 0.022, "#d32f2f", null)
            // Raspberry Pi with the red add-on board, cables
            rect(0.31, 0.63, 0.13, 0.07, "#e06060", box.s.line, 3)
            ctx.beginPath(); ctx.moveTo(0.21 * W, 0.71 * H)
            ctx.bezierCurveTo(0.18 * W, 0.62 * H, 0.27 * W, 0.6 * H, 0.31 * W, 0.66 * H)
            ctx.moveTo(0.44 * W, 0.67 * H); ctx.bezierCurveTo(0.5 * W, 0.65 * H, 0.52 * W, 0.7 * H, 0.57 * W, 0.7 * H)
            ctx.strokeStyle = "#3a3a3c"; ctx.lineWidth = box.lw * 1.6; ctx.stroke()
            // power inlet (blue plug) at the bottom right, it stays when the panel moves
            ctx.lineWidth = box.lw
            rect(0.76, 0.765, 0.055, 0.045, "#ffffff", box.s.line, 3)
            rect(0.774, 0.771, 0.028, 0.033, "#2f5fbf", box.s.dark, 3)
            ctx.beginPath(); ctx.moveTo(0.788 * W, 0.804 * H); ctx.lineTo(0.788 * W, 0.98 * H)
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
                ctx.reset(); box.frame(ctx, W, H); ctx.lineWidth = box.lw; ctx.lineJoin = "round"
                // square panel with a notch for the power inlet at the bottom right
                var x0 = 0.14 * W, x1 = 0.86 * W, y0 = 0.1 * H, y1 = 0.82 * H
                ctx.beginPath()
                ctx.moveTo(x0, y0); ctx.lineTo(x1, y0); ctx.lineTo(x1, y1)
                ctx.lineTo(0.825 * W, y1); ctx.lineTo(0.825 * W, 0.755 * H); ctx.lineTo(0.75 * W, 0.755 * H)
                ctx.lineTo(0.75 * W, y1); ctx.lineTo(x0, y1); ctx.closePath()
                ctx.fillStyle = "#f4f3ef"; ctx.fill(); ctx.strokeStyle = box.s.line; ctx.stroke()
                // the two halves of the panel
                ctx.beginPath(); ctx.moveTo(0.5 * W, y0); ctx.lineTo(0.5 * W, y1); ctx.stroke()
                // holes of the fixing screws at the top
                var holes = [[0.19, 0.15], [0.81, 0.15], [0.31, 0.12], [0.69, 0.12]]
                for (var i = 0; i < holes.length; ++i) {
                    ctx.beginPath(); ctx.arc(holes[i][0] * W, holes[i][1] * H, 0.008 * W, 0, 2 * Math.PI)
                    ctx.fillStyle = box.s.line; ctx.fill()
                }
                // holes for the threaded bolts of the thumb nuts, visible once the nuts are off
                // (round on screen: the canvas is squeezed horizontally)
                var r = 0.007 * W
                for (var k = 0; k < 2; ++k) {
                    var cx = [0.44, 0.56][k] * W, cy = box.screwY * H
                    ctx.beginPath(); ctx.ellipse(cx - r / box.sx, cy - r, 2 * r / box.sx, 2 * r)
                    ctx.fillStyle = "#3a3a3c"; ctx.fill()
                    ctx.strokeStyle = box.s.line; ctx.stroke()
                }
            }
        }

        Repeater {
            model: [0.44, 0.56]
            Item {  // thumb nut: knurled, turns counter-clockwise, comes out and is taken off
                width: box.width * 0.06; height: width
                x: box.mapX(modelData) * box.width - width / 2
                y: box.mapY(box.screwY) * box.height - height / 2
                scale: 1 + 0.15 * box.unscrew
                opacity: box.nuts
                visible: opacity > 0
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

    // ---- frame in front: side rails of the cabinet -----------------------------------------
    Canvas {
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d"), W = width, H = height
            ctx.reset(); box.frame(ctx, W, H); ctx.lineWidth = box.lw; ctx.lineJoin = "round"
            ctx.fillStyle = "#f6f6f4"; ctx.strokeStyle = box.s.line
            // flush with the closed panel at the top and the bottom
            ctx.beginPath(); ctx.rect(0.08 * W, 0.1 * H, 0.06 * W, 0.72 * H); ctx.fill(); ctx.stroke()
            ctx.beginPath(); ctx.rect(0.86 * W, 0.1 * H, 0.06 * W, 0.72 * H); ctx.fill(); ctx.stroke()
        }
    }
}
