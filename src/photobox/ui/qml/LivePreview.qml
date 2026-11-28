// Live preview from the camera, mirrored like a mirror.
import QtQuick 2.15

Image {
    source: bridge.previewUrl
    cache: false
    asynchronous: false
    fillMode: Image.PreserveAspectFit
    mirror: true
}
