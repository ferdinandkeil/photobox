// Scene for opening the back of the box (own drawing). `phase`:
//   "unscrew": the two thumb screws at the bottom centre are turned out
//   "lift":    the back panel is pushed up, the compartment with the printer opens
//   "close":   the panel slides down again and the screws are turned in
import QtQuick 2.15

Sketch {
    id: scene
    property string phase: "unscrew"
    aspect: 0.82
    readonly property real t: parent && parent.time !== undefined ? parent.time : 0

    function ease(x) { x = Math.max(0, Math.min(1, x)); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2 }

    BoxBack {
        highlight: scene.phase === "unscrew" || (scene.phase === "close" && scene.t > 2200)
        unscrew: scene.phase === "unscrew" ? scene.ease((scene.t - 700) / 2200)
               : scene.phase === "close" ? 1 - scene.ease((scene.t - 2400) / 1800) : 1
        lift: scene.phase === "lift" ? scene.ease((scene.t - 600) / 1800)
            : scene.phase === "close" ? 1 - scene.ease((scene.t - 300) / 1600) : 0
    }
    // counter-clockwise arrows at the screws
    Repeater {
        model: scene.phase === "unscrew" ? [0.44, 0.56] : []
        Canvas {
            readonly property real r: scene.width > 0 ? parent.width * 0.05 : 0
            width: r * 2.6; height: width
            x: modelData * parent.width - width / 2
            y: 0.905 * parent.height - height / 2
            opacity: Math.max(0, Math.min(1, (scene.t - 500) / 400, (3400 - scene.t) / 400))
            onWidthChanged: requestPaint()
            onPaint: {
                var ctx = getContext("2d"), c = width / 2, R = width * 0.42
                ctx.reset()
                ctx.lineWidth = width * 0.07; ctx.strokeStyle = "#0078c2"; ctx.lineCap = "round"
                ctx.beginPath(); ctx.arc(c, c, R, -0.3, -2.2, true); ctx.stroke()
                var ax = c + R * Math.cos(-2.2), ay = c + R * Math.sin(-2.2)
                ctx.beginPath()
                ctx.moveTo(ax - width * 0.1, ay - width * 0.02); ctx.lineTo(ax + width * 0.02, ay + width * 0.12)
                ctx.lineTo(ax + width * 0.08, ay - width * 0.07); ctx.closePath()
                ctx.fillStyle = "#0078c2"; ctx.fill()
            }
        }
    }
    BlockArrow {
        visible: scene.phase === "lift"
        fromX: 0.5; fromY: 0.5; toX: 0.5; toY: 0.18
        from: 300; to: 2800
    }
    BlockArrow {
        visible: scene.phase === "close"
        fromX: 0.5; fromY: 0.18; toX: 0.5; toY: 0.5
        from: 100; to: 2000
    }
}
