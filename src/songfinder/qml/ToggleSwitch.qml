import QtQuick
import QtQuick.Controls.Basic
import "."

Switch {
    id: toggle

    font.pixelSize: Theme.fontBody
    hoverEnabled: true

    indicator: Rectangle {
        implicitWidth: 44
        implicitHeight: 24
        x: toggle.leftPadding
        y: (toggle.height - height) / 2
        radius: height / 2
        color: toggle.checked ? Theme.accent : Theme.border
        border.width: toggle.visualFocus ? 2 : 0
        border.color: Theme.text

        Rectangle {
            x: toggle.checked ? parent.width - width - 3 : 3
            y: 3
            width: 18
            height: 18
            radius: 9
            color: "#ffffff"

            Behavior on x {
                NumberAnimation { duration: 120; easing.type: Easing.OutCubic }
            }
        }
    }

    contentItem: Label {
        leftPadding: toggle.indicator.width + toggle.spacing
        text: toggle.text
        font: toggle.font
        color: Theme.text
        verticalAlignment: Text.AlignVCenter
    }
}
