// USB stick seen from above, plug pointing down into the middle USB block. `offset` moves it
// up (out of the port) in drawing heights.
import QtQuick 2.15

Canvas {
    id: canvas
    property real centerX: 0.485
    property real tipY: 0.31
    property real offset: 0
    property string label: "photobox"
    readonly property SketchStyle s: SketchStyle {}

    anchors.fill: parent
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    transform: Translate { y: -canvas.offset * canvas.height }

    onPaint: {
        var ctx = getContext("2d")
        var W = width, H = height
        ctx.reset()
        ctx.lineWidth = Math.max(1.5, W * 0.005)
        ctx.lineJoin = "round"
        var w = 0.13 * W, plugH = 0.06 * H, bodyH = 0.22 * H
        var x = centerX * W - w / 2, py = tipY * H - plugH
        // metal plug
        ctx.beginPath()
        ctx.rect(x + 0.15 * w, py, 0.7 * w, plugH)
        ctx.fillStyle = s.metal; ctx.fill()
        ctx.strokeStyle = s.dark; ctx.stroke()
        // body with rounded top
        var by = py - bodyH, r = 0.3 * w
        ctx.beginPath()
        ctx.moveTo(x, py); ctx.lineTo(x, by + r); ctx.arcTo(x, by, x + r, by, r)
        ctx.lineTo(x + w - r, by); ctx.arcTo(x + w, by, x + w, by + r, r)
        ctx.lineTo(x + w, py); ctx.closePath()
        ctx.fillStyle = s.white; ctx.fill()
        ctx.strokeStyle = s.dark; ctx.stroke()
        // label along the stick
        ctx.save()
        ctx.translate(x + w / 2, by + bodyH / 2)
        ctx.rotate(Math.PI / 2)  // reads upright when the sketch is turned left
        ctx.fillStyle = s.dark
        ctx.font = "bold " + Math.round(Math.min(0.28 * w, 0.17 * bodyH)) + "px sans-serif"
        ctx.textAlign = "center"; ctx.textBaseline = "middle"
        ctx.fillText(label, 0, 0)
        ctx.restore()
    }
}
