// USB stick seen from above, plug pointing right. Its plug tip sits at (tipX, centerY)
// relative to the drawing; `offset` moves it left (out of the port) in drawing widths.
import QtQuick 2.15

Canvas {
    id: canvas
    property real tipX: 0.45
    property real centerY: 0.51
    property real offset: 0
    property string label: "photobox"
    readonly property SketchStyle s: SketchStyle {}

    anchors.fill: parent
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    transform: Translate { x: -canvas.offset * canvas.width }

    onPaint: {
        var ctx = getContext("2d")
        var W = width, H = height
        ctx.reset()
        ctx.lineWidth = Math.max(1.5, W * 0.004)
        ctx.lineJoin = "round"
        var plugW = 0.07, bodyW = 0.2, h = 0.12
        var px = (tipX - plugW) * W, y = (centerY - h / 2) * H
        // metal plug
        ctx.beginPath()
        ctx.rect(px, y + 0.15 * h * H, plugW * W, 0.7 * h * H)
        ctx.fillStyle = s.metal; ctx.fill()
        ctx.strokeStyle = s.dark; ctx.stroke()
        // body with rounded back
        var bx = px - bodyW * W, r = 0.3 * h * H
        ctx.beginPath()
        ctx.moveTo(px, y); ctx.lineTo(bx + r, y); ctx.arcTo(bx, y, bx, y + r, r)
        ctx.lineTo(bx, y + h * H - r); ctx.arcTo(bx, y + h * H, bx + r, y + h * H, r)
        ctx.lineTo(px, y + h * H); ctx.closePath()
        ctx.fillStyle = s.white; ctx.fill()
        ctx.strokeStyle = s.dark; ctx.stroke()
        // label
        ctx.fillStyle = s.dark
        ctx.font = "bold " + Math.round(0.045 * H) + "px sans-serif"
        ctx.textAlign = "center"; ctx.textBaseline = "middle"
        ctx.fillText(label, bx + bodyW * W / 2, y + h * H / 2)
    }
}
