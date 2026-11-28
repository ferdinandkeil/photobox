// One layer of a Scene, optionally shown only from `from` to `to` (ms within the step),
// faded in and out over `fade` ms.
import QtQuick 2.15

Image {
    property string image
    property real from: -1e9
    property real to: 1e9
    property real fade: 500

    readonly property real t: parent.time
    anchors.fill: parent
    source: parent.name ? guideAssets + "/" + parent.name + "/" + image + ".png" : ""
    smooth: true
    mipmap: true
    opacity: Math.max(0, Math.min(1, (t - from) / fade, (to - t) / fade))
}
