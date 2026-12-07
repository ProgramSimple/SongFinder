import QtQuick
import QtQuick.Controls.Basic
import "."

Button {
    id: control

    property url iconSource
    property bool primary: false

    implicitHeight: 36
    leftPadding: 14
    rightPadding: 14
    hoverEnabled: true
    font.pixelSize: Theme.fontBody
    font.weight: Font.Medium
    icon.source: control.iconSource
    icon.width: 16
    icon.height: 16
    icon.color: control.primary ? Theme.textOnAccent : Theme.text
    palette.buttonText: control.primary ? Theme.textOnAccent : Theme.text

    background: Rectangle {
        radius: height / 2
        color: {
            if (control.primary)
                return control.down ? Qt.darker(Theme.accent, 1.15) : control.hovered ? Qt.lighter(Theme.accent, 1.08) : Theme.accent
            return control.down ? Theme.border : control.hovered || control.visualFocus ? Theme.hover : Theme.surfaceAlt
        }
    }
}
