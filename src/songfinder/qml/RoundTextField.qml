import QtQuick
import QtQuick.Controls.Basic
import "."

TextField {
    id: field

    implicitHeight: 40
    leftPadding: 14
    rightPadding: 14
    color: Theme.text
    placeholderTextColor: Theme.textMuted
    selectionColor: Theme.accent
    selectedTextColor: Theme.textOnAccent

    background: Rectangle {
        radius: height / 2
        color: Theme.surfaceAlt
        border.width: field.activeFocus ? 2 : 0
        border.color: Theme.accent
    }
}
