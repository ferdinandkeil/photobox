// A cover flap turning about its hinge, from angle `from` to `to` (0 = closed, 90 = open
// as drawn), starting at `start` ms and taking `travel` ms. The hinge comes from the scene
// geometry (hingeA, hingeB, outer corner, depth). The inside or the outside of the flap is
// shown depending on which side faces the viewer.
import QtQuick 2.15

Item {
    id: flap
    property string inside: "flap_inside"
    property string outside: "flap_outside"
    property real from: 0
    property real to: 90
    property real start: 700
    property real travel: 1900

    readonly property var meta: parent.meta
    readonly property real progress: Math.max(0, Math.min(1, (parent.time - start) / travel))
    readonly property real angle: from + (to - from) * ease(progress)
    // affine map of the drawn (open) flap onto its position at `angle`
    readonly property var m: geometry(angle, width, height)

    function ease(x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2 }

    function geometry(deg, w, h) {
        if (!meta || w <= 0) return { a: 1, b: 0, c: 0, d: 1, e: 0, f: 0, insideVisible: true }
        var A = [meta.hingeA[0] * w, meta.hingeA[1] * h]
        var B = [meta.hingeB[0] * w, meta.hingeB[1] * h]
        var C = [meta.outer[0] * w, meta.outer[1] * h]
        var u = [B[0] - A[0], B[1] - A[1]]          // along the hinge
        var o = [C[0] - B[0], C[1] - B[1]]          // open: lying outwards
        var v = [0, -Math.sqrt(o[0] * o[0] + o[1] * o[1])]  // closed: upright
        var det0 = u[0] * o[1] - u[1] * o[0]
        var r = deg * Math.PI / 180
        var wv = [v[0] * Math.cos(r) + o[0] * Math.sin(r), v[1] * Math.cos(r) + o[1] * Math.sin(r)]
        var inv = [o[1] / det0, -o[0] / det0, -u[1] / det0, u[0] / det0]
        var a = u[0] * inv[0] + wv[0] * inv[2], c = u[0] * inv[1] + wv[0] * inv[3]
        var b = u[1] * inv[0] + wv[1] * inv[2], d = u[1] * inv[1] + wv[1] * inv[3]
        return { a: a, b: b, c: c, d: d,
                 e: A[0] - a * A[0] - c * A[1], f: A[1] - b * A[0] - d * A[1],
                 insideVisible: (u[0] * wv[1] - u[1] * wv[0]) * det0 > 0 }
    }

    anchors.fill: parent
    transform: Matrix4x4 {
        matrix: Qt.matrix4x4(flap.m.a, flap.m.c, 0, flap.m.e,
                             flap.m.b, flap.m.d, 0, flap.m.f,
                             0, 0, 1, 0,
                             0, 0, 0, 1)
    }

    Image {
        anchors.fill: parent
        visible: flap.m.insideVisible
        source: flap.parent.name ? guideAssets + "/" + flap.parent.name + "/" + flap.inside + ".png" : ""
        smooth: true; mipmap: true
    }
    Image {
        anchors.fill: parent
        visible: !flap.m.insideVisible
        source: flap.parent.name ? guideAssets + "/" + flap.parent.name + "/" + flap.outside + ".png" : ""
        smooth: true; mipmap: true
    }
}
