// Symbol of an image file: a page with folded corner, mountains and sun.
import QtQuick 2.15

Canvas {
    id: canvas
    readonly property SketchStyle s: SketchStyle {}

    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        var w = width, h = height, f = 0.28 * w
        ctx.reset()
        ctx.lineWidth = Math.max(1.5, w * 0.05)
        ctx.lineJoin = "round"
        ctx.strokeStyle = s.dark
        // page with folded corner
        ctx.beginPath()
        ctx.moveTo(0.1 * w, 0.05 * h); ctx.lineTo(0.9 * w - f, 0.05 * h); ctx.lineTo(0.9 * w, 0.05 * h + f)
        ctx.lineTo(0.9 * w, 0.95 * h); ctx.lineTo(0.1 * w, 0.95 * h); ctx.closePath()
        ctx.fillStyle = s.white; ctx.fill(); ctx.stroke()
        ctx.beginPath()
        ctx.moveTo(0.9 * w - f, 0.05 * h); ctx.lineTo(0.9 * w - f, 0.05 * h + f); ctx.lineTo(0.9 * w, 0.05 * h + f)
        ctx.stroke()
        // picture: sun and mountains
        ctx.beginPath()
        ctx.arc(0.36 * w, 0.42 * h, 0.08 * w, 0, 2 * Math.PI)
        ctx.fillStyle = s.part; ctx.fill(); ctx.stroke()
        ctx.beginPath()
        ctx.moveTo(0.18 * w, 0.82 * h); ctx.lineTo(0.42 * w, 0.58 * h); ctx.lineTo(0.55 * w, 0.7 * h)
        ctx.lineTo(0.66 * w, 0.6 * h); ctx.lineTo(0.82 * w, 0.82 * h); ctx.closePath()
        ctx.fillStyle = s.part; ctx.fill(); ctx.stroke()
    }
}
