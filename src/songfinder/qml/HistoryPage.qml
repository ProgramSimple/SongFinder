import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import SongFinder.Backend
import "."

Page {
    id: page

    signal trackChosen()

    title: qsTr("History")
    background: null

    ListView {
        id: list

        anchors.fill: parent
        anchors.leftMargin: 12
        anchors.rightMargin: 12
        model: Backend.historyModel
        reuseItems: true
        spacing: 2
        clip: true
        ScrollBar.vertical: ScrollBar {}

        header: RowLayout {
            width: list.width
            visible: list.count > 0
            height: visible ? implicitHeight + 8 : 0

            Label {
                text: list.count === 1 ? qsTr("1 song found") : qsTr("%1 songs found").arg(list.count)
                color: Theme.textMuted
                Layout.fillWidth: true
                Layout.leftMargin: 8
            }

            PillButton {
                Layout.rightMargin: 8
                text: qsTr("Clear history")
                iconSource: "icons/trash.svg"
                onClicked: confirmLoader.active = true
            }
        }

        delegate: TrackRow {
            id: historyRow

            width: ListView.view.width
            removable: true
            onClicked: {
                Backend.showHistoryItem(historyRow.index)
                page.trackChosen()
            }
            onRemoveRequested: Backend.removeHistoryItem(historyRow.index)
        }
    }

    Label {
        anchors.centerIn: parent
        width: parent.width - 2 * Theme.pagePadding
        visible: list.count === 0
        text: qsTr("Songs you identify will show up here.")
        color: Theme.textMuted
        font.pixelSize: Theme.fontBody + 1
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.Wrap
    }

    Loader {
        id: confirmLoader

        active: false
        sourceComponent: Dialog {
            parent: Overlay.overlay
            anchors.centerIn: parent
            modal: true
            title: qsTr("Clear history?")
            standardButtons: Dialog.Yes | Dialog.No
            Component.onCompleted: open()
            onAccepted: Backend.clearHistory()
            onClosed: confirmLoader.active = false

            Label {
                text: qsTr("This removes every song from your history.")
                wrapMode: Text.Wrap
            }
        }
    }
}
