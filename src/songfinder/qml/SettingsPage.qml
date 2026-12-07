import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import SongFinder.Backend
import "."

Page {
    id: page

    title: qsTr("Settings")
    background: null

    ScrollView {
        id: scroll

        anchors.fill: parent
        contentWidth: scroll.availableWidth
        clip: true

        ColumnLayout {
            width: scroll.availableWidth - 2 * Theme.pagePadding
            x: Theme.pagePadding
            spacing: 14

            SettingsSection {
                title: qsTr("Audio source")
                description: qsTr("“Desktop audio” listens to whatever your computer is playing, like the Desktop Audio source in OBS Studio. Pick a microphone to identify music playing around you.")
                Layout.fillWidth: true

                RowLayout {
                    spacing: 8
                    Layout.fillWidth: true

                    SourcePicker {
                        Layout.fillWidth: true
                    }

                    IconButton {
                        iconSource: "icons/refresh.svg"
                        toolTip: qsTr("Refresh the list of audio sources")
                        onClicked: Backend.refreshSources()
                    }
                }
            }

            SettingsSection {
                title: qsTr("Appearance")
                Layout.fillWidth: true

                Row {
                    spacing: 8

                    Repeater {
                        model: [
                            { value: "system", label: qsTr("System") },
                            { value: "light", label: qsTr("Light") },
                            { value: "dark", label: qsTr("Dark") }
                        ]

                        PillButton {
                            required property var modelData

                            text: modelData.label
                            primary: Backend.theme === modelData.value
                            onClicked: Backend.theme = modelData.value
                        }
                    }
                }
            }

            SettingsSection {
                title: qsTr("Auto mode")
                description: qsTr("Keeps listening in the background and saves every new song to your history, about every 20 seconds.")
                Layout.fillWidth: true

                ToggleSwitch {
                    text: qsTr("Keep listening")
                    checked: Backend.autoMode
                    onToggled: Backend.autoMode = checked
                }
            }

            SettingsSection {
                title: qsTr("Backup recognition (AudD)")
                description: qsTr("Shazam is always tried first. Add an API token from <a href=\"https://audd.io\">audd.io</a> to also try AudD when Shazam finds nothing.")
                Layout.fillWidth: true

                RoundTextField {
                    text: Backend.auddToken
                    placeholderText: qsTr("AudD API token (optional)")
                    echoMode: TextInput.PasswordEchoOnEdit
                    selectByMouse: true
                    Layout.fillWidth: true
                    onEditingFinished: Backend.auddToken = text
                }
            }

            SettingsSection {
                title: qsTr("About")
                description: qsTr("Song Finder %1. Songs are recognized with Shazam (unofficial access) and, if you add a token, AudD. Similar songs come from Deezer.").arg(Qt.application.version)
                Layout.fillWidth: true
            }

            Item {
                Layout.preferredHeight: Theme.pagePadding
            }
        }
    }
}
