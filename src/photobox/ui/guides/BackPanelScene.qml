// Scene for opening the back of the box (own drawing). `phase`:
//   "unscrew": the two thumb nuts at the bottom centre are turned out and taken off
//   "lift":    the back panel is pushed up, the compartment with the printer opens
//   "close":   the panel slides down again, the thumb nuts are put on and turned in
import QtQuick 2.15

Sketch {
    id: scene
    property string phase: "unscrew"
    aspect: 1  // the box is square
    readonly property real t: parent && parent.time !== undefined ? parent.time : 0

    function ease(x) { x = Math.max(0, Math.min(1, x)); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2 }

    BoxBack {
        id: back
        // the thumb nuts are taken off before the panel can be pushed up
        nuts: scene.phase === "unscrew" ? 1 - Math.max(0, Math.min(1, (scene.t - 3000) / 500))
            : scene.phase === "close" ? Math.max(0, Math.min(1, (scene.t - 2000) / 400)) : 0
        unscrew: scene.phase === "unscrew" ? scene.ease((scene.t - 700) / 2200)
               : scene.phase === "close" ? 1 - scene.ease((scene.t - 2400) / 1800) : 1
        lift: scene.phase === "lift" ? scene.ease((scene.t - 600) / 1800)
            : scene.phase === "close" ? 1 - scene.ease((scene.t - 300) / 1600) : 0
    }
    // arrows around the screws: counter-clockwise to unscrew, clockwise to screw in
    Repeater {
        model: scene.phase === "unscrew" || scene.phase === "close" ? [0.44, 0.56] : []
        Canvas {
            readonly property bool out: scene.phase === "unscrew"
            readonly property real r: parent.width * 0.0363  // around a nut, no overlap
            width: r * 2.8; height: width
            x: back.mapX(modelData) * parent.width - width / 2
            y: (back.mapY(back.screwY) - 0.012) * parent.height - height / 2  // a little above the nut
            opacity: out ? Math.max(0, Math.min(1, (scene.t - 500) / 400, (3400 - scene.t) / 400))
                         : Math.max(0, Math.min(1, (scene.t - 2200) / 300, (4600 - scene.t) / 300))
            onWidthChanged: requestPaint()
            onOutChanged: requestPaint()
            onPaint: {
                var ctx = getContext("2d"), c = width / 2, R = width * 0.4
                // screen angles (y down): from a0 to a1, counter-clockwise on screen = decreasing
                var a0 = out ? -0.4 : -2.4, a1 = out ? -2.4 : -0.4
                ctx.reset()
                ctx.lineWidth = width * 0.07; ctx.strokeStyle = "#0078c2"; ctx.lineCap = "round"
                ctx.beginPath(); ctx.arc(c, c, R, a0, a1, out); ctx.stroke()
                // head at the end, pointing along the direction of travel
                var ex = c + R * Math.cos(a1), ey = c + R * Math.sin(a1)
                var sgn = out ? -1 : 1  // da/dt
                var dx = -Math.sin(a1) * sgn, dy = Math.cos(a1) * sgn  // unit tangent
                var h = width * 0.16, w = width * 0.1
                ctx.beginPath()
                ctx.moveTo(ex + dx * h, ey + dy * h)
                ctx.lineTo(ex - dy * w, ey + dx * w)
                ctx.lineTo(ex + dy * w, ey - dx * w)
                ctx.closePath(); ctx.fillStyle = "#0078c2"; ctx.fill()
            }
        }
    }
    BlockArrow {
        visible: scene.phase === "lift"
        fromX: 0.5; fromY: 0.56; toX: 0.5; toY: 0.24
        from: 300; to: 2800
    }
    BlockArrow {
        visible: scene.phase === "close"
        fromX: 0.5; fromY: 0.24; toX: 0.5; toY: 0.56
        from: 100; to: 2000
    }
}
