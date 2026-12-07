import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import SongFinder.Backend
import "."

Page {
    id: page

    readonly property bool busy: Backend.phase !== "idle"
    readonly property string statusLine: {
        if (Backend.phase === "listening")
            return qsTr("Listening… %1 s").arg(Math.floor(Backend.seconds))
        if (Backend.phase === "searching")
            return qsTr("Searching…")
        if (Backend.statusText !== "")
            return Backend.statusText
        return Backend.hasTrack ? qsTr("Tap to identify another song") : qsTr("Tap to identify the song that's playing")
    }

    title: qsTr("Song Finder")
    background: null

    ScrollView {
        id: scroll

        anchors.fill: parent
        contentWidth: scroll.availableWidth
        clip: true

        ColumnLayout {
            width: scroll.availableWidth
            spacing: 18

            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: 280

                ListenButton {
                    anchors.centerIn: parent
                    active: page.busy
                    level: Backend.level
                    onClicked: Backend.toggleListen()
                }
            }

            Label {
                text: page.statusLine
                color: Backend.statusIsError ? Theme.danger : Theme.textMuted
                font.pixelSize: Theme.fontBody + 1
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                Layout.fillWidth: true
                Layout.leftMargin: Theme.pagePadding
                Layout.rightMargin: Theme.pagePadding
            }

            RowLayout {
                spacing: Theme.spacing
                Layout.fillWidth: true
                Layout.leftMargin: Theme.pagePadding
                Layout.rightMargin: Theme.pagePadding

                SourcePicker {
                    enabled: !page.busy
                    Layout.fillWidth: true
                }

                ToggleSwitch {
                    text: qsTr("Auto")
                    checked: Backend.autoMode
                    onToggled: Backend.autoMode = checked
                    ToolTip.visible: hovered
                    ToolTip.delay: 600
                    ToolTip.text: qsTr("Keep listening and save every new song to your history")
                }
            }

            ResultCard {
                visible: Backend.hasTrack
                Layout.fillWidth: true
                Layout.topMargin: 6
                Layout.leftMargin: Theme.pagePadding
                Layout.rightMargin: Theme.pagePadding
            }

            ColumnLayout {
                visible: Backend.hasTrack
                spacing: 4
                Layout.fillWidth: true
                Layout.leftMargin: Theme.pagePadding - 8
                Layout.rightMargin: Theme.pagePadding - 8

                Label {
                    text: qsTr("Similar songs")
                    color: Theme.text
                    font.pixelSize: Theme.fontLarge
                    font.weight: Font.DemiBold
                    Layout.leftMargin: 8
                    Layout.bottomMargin: 4
                }

                BusyIndicator {
                    visible: Backend.similarLoading
                    running: visible
                    Layout.alignment: Qt.AlignHCenter
                }

                Label {
                    visible: !Backend.similarLoading && Backend.similarModel.count === 0
                    text: qsTr("No suggestions found for this song.")
                    color: Theme.textMuted
                    Layout.leftMargin: 8
                }

                Repeater {
                    model: Backend.similarModel

                    TrackRow {
                        id: similarRow
                        Layout.fillWidth: true
                        onClicked: trackMenu.openFor(similarRow.title, similarRow.artist, similarRow.links)
                    }
                }
            }

            Item {
                Layout.preferredHeight: Theme.pagePadding
            }
        }
    }

    TrackMenu {
        id: trackMenu
    }
}
