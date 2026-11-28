// One step of a guide: caption texts plus the picture content (Picture, Arrow, …).
// Steps cross-fade; animations inside run only while the step is active.
import QtQuick 2.15

Item {
    readonly property bool isGuideStep: true
    property string title
    property string text
    property real duration: 5  // seconds
    property int number: 0  // set by the Guide
    property bool active: false  // set by the Guide

    anchors.fill: parent
    opacity: active ? 1 : 0
    visible: opacity > 0
    Behavior on opacity { NumberAnimation { duration: 500; easing.type: Easing.InOutQuad } }
}
