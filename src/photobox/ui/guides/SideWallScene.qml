// Side wall of the box with the slot of the paper cassette (own drawing after photos); the
// cassette from the user guide (paper_insert/tray) is pushed in through the slot, or pulled
// out with `pullOut`. The drawing uses the oblique projection of the guide illustration:
// u = direction of insertion, v = along the front edge of the cassette, w = up. Coordinates
// are pixels of the guide illustration; the viewport (vx, vy, vw) cuts out the part shown.
import QtQuick 2.15

Sketch {
    id: scene
    aspect: 1.6
    property bool pullOut: false
    // [ms, how far the cassette is pulled out (px)]; 260 = just clear of the slot
    property var keys: pullOut ? [[0, 0], [700, 0], [2700, 260]] : [[0, 260], [600, 260], [2600, 0]]
    readonly property real t: parent && parent.time !== undefined ? parent.time : 0

    // viewport in pixels of the illustration
    readonly property real vx: -330
    readonly property real vy: 110
    readonly property real vw: 1350

    // oblique axes and the front left bottom corner of the cassette, as drawn
    readonly property var u: [0.8211, -0.5708]
    readonly property var v: [0.9320, 0.3624]
    readonly property var o: [45, 603]
    readonly property real size: 1.3125     // scale of the cassette illustration (about o)
    readonly property real lateral: -112     // shift of the cassette along v
    readonly property real wall: 409      // wall face; the cassette (448 px * size = 19 cm) sticks out 13.2 cm
    readonly property real depth: 45     // thickness of wall and bezel (tunnel)
    // slot opening and bezel on the wall face: b (along v) and c (up)
    readonly property var slot: [-25, 430, -10, 130]
    readonly property var bezel: [-90, 495, -55, 180]

    function ease(x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2 }
    function at(ms) {
        if (ms <= keys[0][0]) return keys[0][1]
        for (var i = 1; i < keys.length; ++i)
            if (ms <= keys[i][0]) {
                var p = (ms - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0])
                return keys[i - 1][1] + (keys[i][1] - keys[i - 1][1]) * ease(p)
            }
        return keys[keys.length - 1][1]
    }
    readonly property real pulled: at(t)

    // point (a, b, c) in pixels of the illustration
    function pt(a, b, c) { return [o[0] + a * u[0] + b * v[0], o[1] + a * u[1] + b * v[1] - c] }

    component Painting: Canvas {
        property var draw
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onPaint: {
            var ctx = getContext("2d"), k = width / scene.vw
            ctx.reset()
            ctx.scale(k, k); ctx.translate(-scene.vx, -scene.vy)
            ctx.lineJoin = "round"; ctx.fillRule = Qt.OddEvenFill; ctx.lineWidth = Math.max(1.5, width * 0.0045) / k
            function quad(p) {  // closed path through points
                ctx.moveTo(p[0][0], p[0][1])
                for (var i = 1; i < p.length; ++i) ctx.lineTo(p[i][0], p[i][1])
                ctx.closePath()
            }
            function face(a, b0, b1, c0, c1) { return [scene.pt(a, b0, c0), scene.pt(a, b1, c0), scene.pt(a, b1, c1), scene.pt(a, b0, c1)] }
            draw(ctx, quad, face)
        }
    }

    // ---- inside of the slot (behind the cassette) ----------------------------------------
    Painting {
        draw: function (ctx, quad, face) {
            var s = scene.slot, a0 = scene.wall, a1 = a0 + scene.depth
            ctx.beginPath(); quad(face(a0, s[0], s[1], s[2], s[3])); ctx.fillStyle = "#4a4b4e"; ctx.fill()
            // floor and left wall of the tunnel
            ctx.beginPath(); quad([scene.pt(a0, s[0], s[2]), scene.pt(a0, s[1], s[2]), scene.pt(a1, s[1], s[2]), scene.pt(a1, s[0], s[2])])
            ctx.fillStyle = "#b9babd"; ctx.fill()
            ctx.beginPath(); quad([scene.pt(a0, s[0], s[2]), scene.pt(a1, s[0], s[2]), scene.pt(a1, s[0], s[3]), scene.pt(a0, s[0], s[3])])
            ctx.fillStyle = "#d4d5d7"; ctx.fill()
            ctx.strokeStyle = sketchStyle.line; ctx.stroke()
        }
    }

    // ---- the cassette, seen through the slot ---------------------------------------------
    Image {  // the cassette (seen through the slot)
        readonly property real k: parent.width / scene.vw
        x: (scene.o[0] * (1 - scene.size) - scene.pulled * scene.u[0] + scene.lateral * scene.v[0] - scene.vx) * k
        y: (scene.o[1] * (1 - scene.size) - scene.pulled * scene.u[1] + scene.lateral * scene.v[1] - scene.vy) * k
        width: 1101 * scene.size * k; height: 784 * scene.size * k
        source: guideAssets + "/paper_insert/tray.png"
        smooth: true
    }

    // ---- wall with bezel and base board ----------------------------------------------------
    Painting {
        draw: function (ctx, quad, face) {
            var a0 = scene.wall, s = scene.slot, z = scene.bezel
            ctx.strokeStyle = sketchStyle.line
            // base board, sticking out a little under the wall
            ctx.beginPath(); quad([scene.pt(a0 - 25, -1400, -75), scene.pt(a0 - 25, 1100, -75), scene.pt(a0, 1100, -75), scene.pt(a0, -1400, -75)])
            ctx.fillStyle = "#f4f3ef"; ctx.fill(); ctx.stroke()
            ctx.beginPath(); quad(face(a0 - 25, -1400, 1100, -100, -75)); ctx.fillStyle = "#e2e1dc"; ctx.fill(); ctx.stroke()
            // wall with the bezel opening
            ctx.beginPath(); quad(face(a0, -1400, 1100, -75, 900)); quad(face(a0, z[0], z[1], z[2], z[3]))
            ctx.fillStyle = "#e7e6e1"; ctx.fill(); ctx.stroke()
            // bezel: white frame around the slot
            ctx.beginPath(); quad(face(a0, z[0], z[1], z[2], z[3])); quad(face(a0, s[0], s[1], s[2], s[3]))
            ctx.fillStyle = "#ffffff"; ctx.fill(); ctx.stroke()
        }
    }

    // ---- the part of the cassette in front of the wall -------------------------------------
    // clipped to the half-plane in front of the bottom edge of the slot (along v); the edge is
    // raised a little so the cassette covers the outline of the slot where it passes through
    Item {
        id: front
        readonly property real k: parent.width / scene.vw
        readonly property var q: scene.pt(scene.wall, -3000, scene.slot[2] + 4)
        readonly property real angle: Math.atan2(scene.v[1], scene.v[0]) * 180 / Math.PI
        x: (q[0] - scene.vx) * k; y: (q[1] - scene.vy) * k
        width: parent.width * 10; height: parent.width * 10
        transformOrigin: Item.TopLeft
        rotation: angle
        clip: true
        Item {
            width: front.parent.width; height: front.parent.height
            transform: [
                Translate { x: -front.x; y: -front.y },
                Rotation { angle: -front.angle }
            ]
            Image {  // the cassette (in front of the wall)
                readonly property real k: parent.width / scene.vw
                x: (scene.o[0] * (1 - scene.size) - scene.pulled * scene.u[0] + scene.lateral * scene.v[0] - scene.vx) * k
                y: (scene.o[1] * (1 - scene.size) - scene.pulled * scene.u[1] + scene.lateral * scene.v[1] - scene.vy) * k
                width: 1101 * scene.size * k; height: 784 * scene.size * k
                source: guideAssets + "/paper_insert/tray.png"
                smooth: true
            }
        }
    }

    BlockArrow {
        readonly property var p0: scene.pt(160, 210, 230)
        readonly property var p1: scene.pt(390, 210, 230)
        readonly property var start: scene.pullOut ? p1 : p0
        readonly property var end: scene.pullOut ? p0 : p1
        fromX: (start[0] - scene.vx) / scene.vw; fromY: (start[1] - scene.vy) / scene.vw * scene.aspect
        toX: (end[0] - scene.vx) / scene.vw; toY: (end[1] - scene.vy) / scene.vw * scene.aspect
        from: scene.pullOut ? 600 : 300; to: scene.pullOut ? 3300 : 3000
    }

    SketchStyle { id: sketchStyle }
}
