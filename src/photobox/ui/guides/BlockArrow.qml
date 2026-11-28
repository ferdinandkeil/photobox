// A broad arrow with white halo as in the Canon guides, from (fromX, fromY) to (toX, toY)
// relative to the drawing; shown from `from` to `to` ms of the step.
import QtQuick 2.15

Canvas {
    id: canvas
    property real fromX
    property real fromY
    property real toX
    property real toY
    property real from: -1e9
    property real to: 1e9
    property real fade: 500
    readonly property SketchStyle s: SketchStyle {}
    readonly property real t: parent.time

    anchors.fill: parent
    opacity: Math.max(0, Math.min(1, (t - from) / fade, (to - t) / fade))
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        var W = width, H = height
        ctx.reset()
        var x1 = fromX * W, y1 = fromY * H, x2 = toX * W, y2 = toY * H
        var len = Math.sqrt((x2 - x1) * (x2 - x1) + (y2 - y1) * (y2 - y1))
        var w = 0.035 * W, head = 0.07 * W
        ctx.translate(x1, y1)
        ctx.rotate(Math.atan2(y2 - y1, x2 - x1))
        ctx.beginPath()
        ctx.moveTo(0, -w / 2); ctx.lineTo(len - head, -w / 2); ctx.lineTo(len - head, -head * 0.6)
        ctx.lineTo(len, 0); ctx.lineTo(len - head, head * 0.6); ctx.lineTo(len - head, w / 2)
        ctx.lineTo(0, w / 2); ctx.closePath()
        ctx.lineJoin = "miter"
        ctx.lineWidth = 0.012 * W
        ctx.strokeStyle = s.white; ctx.stroke()
        ctx.fillStyle = s.arrow; ctx.fill()
    }
}
