import QtQuick
import QtQuick.Controls.Basic
import "."

Button {
    id: control

    property bool active: false
    property real level: 0

    implicitWidth: 168
    implicitHeight: 168
    display: AbstractButton.IconOnly
    icon.source: control.active ? "icons/stop.svg" : "icons/music.svg"
    icon.width: 60
    icon.height: 60
    icon.color: Theme.textOnAccent
    hoverEnabled: true
    Accessible.name: control.active ? qsTr("Stop listening") : qsTr("Listen")

    background: Item {
        Repeater {
            model: 2

            Rectangle {
                id: ring

                required property int index

                anchors.centerIn: parent
                width: control.width
                height: control.height
                radius: width / 2
                color: Theme.accent
                opacity: 0

                SequentialAnimation {
                    running: control.active && control.visible
                    loops: Animation.Infinite
                    onStopped: ring.opacity = 0

                    PauseAnimation { duration: ring.index * 900 }
                    ParallelAnimation {
                        ScaleAnimator {
                            target: ring
                            from: 1
                            to: 1.7
                            duration: 1800
                            easing.type: Easing.OutCubic
                        }
                        OpacityAnimator {
                            target: ring
                            from: 0.3
                            to: 0
                            duration: 1800
                            easing.type: Easing.OutCubic
                        }
                    }
                }
            }
        }

        Rectangle {
            anchors.centerIn: parent
            width: control.width
            height: control.height
            radius: width / 2
            color: Theme.accentSoft
            scale: 1 + 0.28 * control.level

            Behavior on scale {
                SmoothedAnimation { velocity: 1.5 }
            }
        }

        Rectangle {
            anchors.fill: parent
            radius: width / 2
            color: control.down ? Qt.darker(Theme.accent, 1.15)
                                : control.hovered || control.visualFocus ? Qt.lighter(Theme.accent, 1.08) : Theme.accent
        }
    }
}
