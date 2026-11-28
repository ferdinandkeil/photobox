// Raspberry Pi 3 seen from above, ports on the left: network on top, below two USB blocks.
// `highlight`: 1 = upper USB block, 2 = lower USB block, 0 = none.
import QtQuick 2.15

Canvas {
    id: canvas
    property int highlight: 1
    readonly property SketchStyle s: SketchStyle {}

    anchors.fill: parent
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    function box(ctx, x, y, w, h, fill, stroke) {
        var W = width, H = height
        ctx.beginPath()
        ctx.rect(x * W, y * H, w * W, h * H)
        ctx.fillStyle = fill
        ctx.fill()
        ctx.strokeStyle = stroke
        ctx.stroke()
    }

    onPaint: {
        var ctx = getContext("2d")
        var W = width, H = height
        ctx.reset()
        ctx.lineWidth = Math.max(1.5, W * 0.004)
        ctx.lineJoin = "round"
        // board with rounded corners
        var x0 = 0.42 * W, y0 = 0.1 * H, x1 = 0.97 * W, y1 = 0.92 * H, r = 0.02 * W
        ctx.beginPath()
        ctx.moveTo(x0 + r, y0); ctx.lineTo(x1 - r, y0); ctx.arcTo(x1, y0, x1, y0 + r, r)
        ctx.lineTo(x1, y1 - r); ctx.arcTo(x1, y1, x1 - r, y1, r)
        ctx.lineTo(x0 + r, y1); ctx.arcTo(x0, y1, x0, y1 - r, r)
        ctx.lineTo(x0, y0 + r); ctx.arcTo(x0, y0, x0 + r, y0, r)
        ctx.closePath()
        ctx.fillStyle = s.white; ctx.fill()
        ctx.strokeStyle = s.line; ctx.stroke()
        // mounting holes
        var holes = [[0.47, 0.16], [0.47, 0.86], [0.92, 0.16], [0.92, 0.86]]
        for (var i = 0; i < holes.length; ++i) {
            ctx.beginPath()
            ctx.arc(holes[i][0] * W, holes[i][1] * H, 0.012 * W, 0, 2 * Math.PI)
            ctx.stroke()
        }
        // 40-pin header along the right edge
        for (var k = 0; k < 20; ++k) {
            box(ctx, 0.935, 0.22 + k * 0.03, 0.012, 0.022, s.white, s.line)
            box(ctx, 0.95, 0.22 + k * 0.03, 0.012, 0.022, s.white, s.line)
        }
        // processor
        box(ctx, 0.66, 0.42, 0.13, 0.17, s.white, s.line)
        // network jack with its red cable, and the two USB blocks, over the left edge
        ctx.beginPath()
        ctx.moveTo(0.3 * W, 0.25 * H); ctx.bezierCurveTo(0.15 * W, 0.25 * H, 0.1 * W, 0.12 * H, 0, 0.1 * H)
        ctx.lineWidth = 0.03 * W; ctx.strokeStyle = s.line; ctx.stroke()
        ctx.lineWidth = 0.022 * W; ctx.strokeStyle = s.cable; ctx.stroke()
        ctx.lineWidth = Math.max(1.5, W * 0.004)
        box(ctx, 0.27, 0.17, 0.09, 0.16, s.cable, s.line)
        box(ctx, 0.35, 0.14, 0.2, 0.22, s.metal, s.line)
        var blocks = [[0.4, 1], [0.66, 2]]
        for (var b = 0; b < blocks.length; ++b) {
            var hl = blocks[b][1] === highlight
            box(ctx, 0.36, blocks[b][0], 0.19, 0.22, hl ? s.part : s.metal, hl ? s.dark : s.line)
            // the two stacked ports show as two lines on top
            ctx.beginPath()
            ctx.moveTo(0.37 * W, (blocks[b][0] + 0.07) * H); ctx.lineTo(0.54 * W, (blocks[b][0] + 0.07) * H)
            ctx.moveTo(0.37 * W, (blocks[b][0] + 0.15) * H); ctx.lineTo(0.54 * W, (blocks[b][0] + 0.15) * H)
            ctx.strokeStyle = hl ? s.dark : s.line
            ctx.stroke()
        }
    }
}
