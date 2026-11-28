// A layer moving along a straight axis, e.g. a cassette pushed into its slot.
// `keys`: [[ms, offset], …] with the offset along `axis` in drawing widths (0 = as drawn,
// positive = against the direction of insertion); eased between the keys.
import QtQuick 2.15

Image {
    id: slide
    property string image
    property var axis: [-0.93, -0.368]  // direction of movement (unit vector, drawing coords)
    property var keys: [[0, 0]]
    property real fadeIn: 400  // ms at the start of the step; 0 = visible at once
    property real to: 1e9  // faded out over `fade` ms before this time
    property real fade: 500

    readonly property real t: parent.time
    readonly property real offset: at(t)

    function ease(x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2 }
    function at(ms) {
        if (ms <= keys[0][0]) return keys[0][1]
        for (var i = 1; i < keys.length; ++i) {
            if (ms <= keys[i][0]) {
                var p = (ms - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0])
                return keys[i - 1][1] + (keys[i][1] - keys[i - 1][1]) * ease(p)
            }
        }
        return keys[keys.length - 1][1]
    }

    anchors.fill: parent
    source: parent.name ? guideAssets + "/" + parent.name + "/" + image + ".png" : ""
    smooth: true
    mipmap: true
    opacity: Math.max(0, Math.min(1, fadeIn > 0 ? t / fadeIn : 1, (to - t) / fade))
    transform: Translate {
        x: -slide.axis[0] * slide.offset * slide.width
        y: -slide.axis[1] * slide.offset * slide.width
    }
}
