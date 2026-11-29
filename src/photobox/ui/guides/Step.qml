// One step of a guide: caption texts plus the picture content (Picture or Scene).
// Steps cross-fade. `time` runs from 0 to duration (ms) while the step is shown; animations
// inside are functions of it, so every step starts from the beginning when it comes back.
import QtQuick 2.15

Item {
    id: step
    readonly property bool isGuideStep: true
    property string title
    property string text
    property real duration: 5  // seconds
    property int number: 0  // set by the Guide
    property bool active: false  // set by the Guide
    property real time: 0  // ms since the step became active

    anchors.fill: parent
    // start from the beginning at once: otherwise the step shows its final state of the last
    // run for a moment when it comes back
    onActiveChanged: if (active) time = 0

    opacity: active ? 1 : 0
    // Steps stay "visible" at opacity 0, so that their drawings (Canvas) are painted before
    // the step fades in; otherwise layers appeared one after the other for a moment.
    // Opacity applies to every layer on its own: while cross-fading, a front layer (the back
    // panel, a printer's front) would turn translucent and show what lies behind it. During
    // the fade the step is therefore rendered as one picture first.
    layer.enabled: opacity > 0 && opacity < 1

    // The new step fades in on top of the old one, which disappears only afterwards: two half
    // transparent pictures on top of each other would look pale in the middle of the fade.
    z: active ? 1 : 0
    Behavior on opacity {
        SequentialAnimation {
            PauseAnimation { duration: step.active ? 0 : 900 }
            NumberAnimation { duration: step.active ? 900 : 0; easing.type: Easing.InOutQuad }
        }
    }

    NumberAnimation on time {
        running: step.active
        from: 0; to: step.duration * 1000
        duration: step.duration * 1000
    }
}
