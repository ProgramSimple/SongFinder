import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import SongFinder.Backend
import "."

Rectangle {
    id: card

    readonly property var track: Backend.track
    readonly property var links: card.track.links || ({})

    implicitHeight: content.implicitHeight + 2 * Theme.pagePadding
    radius: Theme.radius
    color: Theme.surface
    border.color: Theme.border

    ColumnLayout {
        id: content

        anchors.fill: parent
        anchors.margins: Theme.pagePadding
        spacing: 16

        RowLayout {
            spacing: 16
            Layout.fillWidth: true

            CoverImage {
                source: card.track.coverUrl || ""
                radius: Theme.radius - 4
                Layout.preferredWidth: 112
                Layout.preferredHeight: 112
            }

            ColumnLayout {
                spacing: 4
                Layout.fillWidth: true

                Label {
                    text: card.track.title || ""
                    color: Theme.text
                    font.pixelSize: Theme.fontTitle
                    font.weight: Font.Bold
                    wrapMode: Text.Wrap
                    maximumLineCount: 3
                    elide: Text.ElideRight
                    Layout.fillWidth: true
                }

                Label {
                    text: card.track.artist || ""
                    color: Theme.text
                    font.pixelSize: Theme.fontLarge
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                }

                Label {
                    visible: text !== ""
                    text: card.track.details || ""
                    color: Theme.textMuted
                    font.pixelSize: Theme.fontSmall + 1
                    wrapMode: Text.Wrap
                    Layout.fillWidth: true
                }
            }
        }

        Flow {
            spacing: 8
            Layout.fillWidth: true

            PillButton {
                text: qsTr("Spotify")
                primary: true
                iconSource: "icons/external.svg"
                onClicked: Qt.openUrlExternally(card.links.spotify)
            }

            PillButton {
                text: qsTr("YouTube")
                iconSource: "icons/external.svg"
                onClicked: Qt.openUrlExternally(card.links.youtube)
            }

            PillButton {
                visible: !!card.links.apple_music
                text: qsTr("Apple Music")
                iconSource: "icons/external.svg"
                onClicked: Qt.openUrlExternally(card.links.apple_music)
            }

            PillButton {
                visible: !!card.links.shazam
                text: qsTr("Shazam")
                iconSource: "icons/external.svg"
                onClicked: Qt.openUrlExternally(card.links.shazam)
            }

            PillButton {
                id: copyButton

                property bool copied: false

                text: copyButton.copied ? qsTr("Copied") : qsTr("Copy")
                iconSource: copyButton.copied ? "icons/check.svg" : "icons/copy.svg"
                onClicked: {
                    Backend.copyToClipboard(qsTr("%1 — %2").arg(card.track.title).arg(card.track.artist))
                    copyButton.copied = true
                    copiedTimer.restart()
                }

                Timer {
                    id: copiedTimer
                    interval: 1500
                    onTriggered: copyButton.copied = false
                }
            }
        }
    }
}
