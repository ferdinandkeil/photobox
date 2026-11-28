// The Raspberry Pi of the box seen from above as it is mounted (after a photo): ports at the
// top (left a USB block with the camera cable, middle the USB block for the stick, right the
// network jack), the red add-on board with buttons, flash and clock module on top.
import QtQuick 2.15

Canvas {
    id: canvas
    property bool highlight: true  // mark the USB block for the stick
    readonly property SketchStyle s: SketchStyle {}

    anchors.fill: parent
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    function rect(ctx, x, y, w, h, fill, stroke, r) {
        var W = width, H = height
        x *= W; y *= H; w *= W; h *= H; r = (r || 0) * W
        ctx.beginPath()
        if (r > 0) {
            ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r)
            ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath()
        } else {
            ctx.rect(x, y, w, h)
        }
        if (fill) { ctx.fillStyle = fill; ctx.fill() }
        ctx.strokeStyle = stroke; ctx.stroke()
    }

    function circle(ctx, x, y, r, fill, stroke) {
        ctx.beginPath()
        ctx.arc(x * width, y * height, r * width, 0, 2 * Math.PI)
        if (fill) { ctx.fillStyle = fill; ctx.fill() }
        ctx.strokeStyle = stroke; ctx.stroke()
    }

    onPaint: {
        var ctx = getContext("2d")
        var W = width, H = height
        ctx.reset()
        ctx.lineWidth = Math.max(1.5, W * 0.005)
        ctx.lineJoin = "round"

        // camera cable in the left USB block, leaving upwards
        ctx.beginPath()
        ctx.moveTo(0.335 * W, 0.2 * H); ctx.bezierCurveTo(0.335 * W, 0.08 * H, 0.25 * W, 0.05 * H, 0.2 * W, 0)
        ctx.lineWidth = 0.05 * W; ctx.strokeStyle = s.line; ctx.stroke()
        ctx.lineWidth = 0.038 * W; ctx.strokeStyle = s.white; ctx.stroke()
        ctx.lineWidth = Math.max(1.5, W * 0.005)
        rect(ctx, 0.29, 0.14, 0.09, 0.12, s.white, s.line, 0.008)

        // Raspberry Pi board and its ports
        rect(ctx, 0.24, 0.3, 0.52, 0.66, s.white, s.line, 0.025)
        rect(ctx, 0.27, 0.24, 0.13, 0.17, s.metal, s.line)
        rect(ctx, 0.42, 0.24, 0.13, 0.17, highlight ? s.part : s.metal, highlight ? s.dark : s.line)
        rect(ctx, 0.58, 0.24, 0.15, 0.18, s.metal, s.line)
        // two ports per USB block
        var blocks = [0.27, 0.42]
        for (var b = 0; b < blocks.length; ++b) {
            var hl = highlight && b === 1
            rect(ctx, blocks[b] + 0.015, 0.26, 0.04, 0.06, s.white, hl ? s.dark : s.line)
            rect(ctx, blocks[b] + 0.075, 0.26, 0.04, 0.06, s.white, hl ? s.dark : s.line)
        }

        // add-on board on top
        rect(ctx, 0.26, 0.43, 0.48, 0.5, s.white, s.line, 0.02)
        for (var k = 0; k < 20; ++k) {  // GPIO header along the left edge
            rect(ctx, 0.275, 0.46 + k * 0.022, 0.018, 0.018, null, s.line)
            rect(ctx, 0.297, 0.46 + k * 0.022, 0.018, 0.018, null, s.line)
        }
        rect(ctx, 0.43, 0.45, 0.2, 0.05, null, s.line)  // terminal block, top
        rect(ctx, 0.35, 0.86, 0.17, 0.05, null, s.line)  // terminal block, bottom
        rect(ctx, 0.37, 0.53, 0.25, 0.28, null, s.line, 0.01)  // clock module
        circle(ctx, 0.495, 0.66, 0.08, null, s.line)  // coin cell
        for (var c = 0; c < 4; ++c)  // button connectors on the right
            rect(ctx, 0.7, 0.5 + c * 0.09, 0.09, 0.07, s.white, s.line)
        for (var m = 0; m < 4; ++m)  // mounting screws
            circle(ctx, [0.285, 0.715, 0.285, 0.715][m], [0.46, 0.46, 0.9, 0.9][m], 0.015, null, s.line)
    }
}
