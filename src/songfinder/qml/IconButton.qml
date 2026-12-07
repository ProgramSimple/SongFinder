import QtQuick
import QtQuick.Controls.Basic
import "."

Button {
    id: control

    property url iconSource
    property string toolTip
    property color iconColor: Theme.text

    implicitWidth: 40
    implicitHeight: 40
    padding: 8
    display: AbstractButton.IconOnly
    icon.source: control.iconSource
    icon.width: 22
    icon.height: 22
    icon.color: control.iconColor
    Accessible.name: control.toolTip
    hoverEnabled: true

    ToolTip.visible: control.hovered && control.toolTip !== ""
    ToolTip.delay: 600
    ToolTip.text: control.toolTip

    background: Rectangle {
        radius: Theme.radiusSmall
        color: control.down ? Theme.border : control.hovered || control.visualFocus ? Theme.hover : "transparent"
    }
}
