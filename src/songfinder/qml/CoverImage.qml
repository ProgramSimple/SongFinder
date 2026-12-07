import QtQuick
import QtQuick.Effects
import "."

Item {
    id: cover

    property url source
    property int radius: Theme.radiusSmall

    // Rounded corners need a GPU shader; the software renderer (VMs, remote desktops) shows square covers.
    readonly property bool roundedCorners: GraphicsInfo.api !== GraphicsInfo.Software

    implicitWidth: 56
    implicitHeight: 56
    Accessible.ignored: true

    Rectangle {
        anchors.fill: parent
        radius: cover.radius
        color: Theme.accentSoft
        visible: image.status !== Image.Ready

        Image {
            anchors.centerIn: parent
            source: "icons/cover-placeholder.svg"
            sourceSize: Qt.size(Math.round(cover.width * 0.42), Math.round(cover.height * 0.42))
        }
    }

    Image {
        id: image
        anchors.fill: parent
        source: cover.source
        sourceSize: Qt.size(cover.width * 2, cover.height * 2)
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        cache: true
        visible: !cover.roundedCorners && image.status === Image.Ready
    }

    MultiEffect {
        anchors.fill: parent
        source: image
        visible: cover.roundedCorners && image.status === Image.Ready
        maskEnabled: true
        maskSource: mask
        maskThresholdMin: 0.5
        maskSpreadAtMin: 1.0
    }

    Rectangle {
        id: mask
        anchors.fill: parent
        radius: cover.radius
        visible: false
        layer.enabled: cover.roundedCorners
    }
}
