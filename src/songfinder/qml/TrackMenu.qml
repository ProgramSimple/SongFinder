import QtQuick
import QtQuick.Controls
import SongFinder.Backend

Menu {
    id: menu

    property string songTitle
    property string songArtist
    property var songLinks: ({})

    function openFor(title, artist, links) {
        menu.songTitle = title
        menu.songArtist = artist
        menu.songLinks = links
        menu.popup()
    }

    MenuItem {
        text: qsTr("Open on YouTube")
        onTriggered: Qt.openUrlExternally(menu.songLinks.youtube)
    }

    MenuItem {
        text: qsTr("Open on Spotify")
        onTriggered: Qt.openUrlExternally(menu.songLinks.spotify)
    }

    MenuItem {
        visible: !!menu.songLinks.deezer
        height: visible ? implicitHeight : 0
        text: qsTr("Open on Deezer")
        onTriggered: Qt.openUrlExternally(menu.songLinks.deezer)
    }

    MenuItem {
        text: qsTr("Copy song name")
        onTriggered: Backend.copyToClipboard(qsTr("%1 — %2").arg(menu.songTitle).arg(menu.songArtist))
    }
}
