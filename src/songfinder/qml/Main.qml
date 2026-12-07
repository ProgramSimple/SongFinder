import QtQuick
import QtQuick.Controls
import SongFinder.Backend
import "."

ApplicationWindow {
    id: window

    width: 460
    height: 780
    minimumWidth: 380
    minimumHeight: 560
    visible: true
    title: qsTr("Song Finder")
    color: Theme.bg

    palette {
        window: Theme.bg
        windowText: Theme.text
        base: Theme.surface
        alternateBase: Theme.surfaceAlt
        text: Theme.text
        button: Theme.surfaceAlt
        buttonText: Theme.text
        brightText: Theme.text
        highlight: Theme.accent
        highlightedText: Theme.textOnAccent
        placeholderText: Theme.textMuted
        light: Theme.surface
        midlight: Theme.surfaceAlt
        mid: Theme.border
        dark: Theme.border
        shadow: "#000000"
        toolTipBase: Theme.surface
        toolTipText: Theme.text
        link: Theme.accent
    }

    header: AppHeader {
        title: stack.currentItem ? stack.currentItem.title : ""
        showBack: stack.depth > 1
        onBackClicked: stack.pop()
        onHistoryClicked: stack.push(historyPage)
        onSettingsClicked: stack.push(settingsPage)
    }

    StackView {
        id: stack
        anchors.fill: parent
        initialItem: ListenPage {}
    }

    Component {
        id: historyPage
        HistoryPage {
            onTrackChosen: stack.pop()
        }
    }

    Component {
        id: settingsPage
        SettingsPage {}
    }

    Shortcut {
        sequence: "Space"
        enabled: stack.depth === 1
        onActivated: Backend.toggleListen()
    }

    Shortcut {
        sequences: [StandardKey.Back, "Escape"]
        enabled: stack.depth > 1
        onActivated: stack.pop()
    }
}
