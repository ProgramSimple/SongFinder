import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

Rectangle {
    id: header

    property string title
    property bool showBack: false

    signal backClicked()
    signal historyClicked()
    signal settingsClicked()

    implicitHeight: 60
    color: Theme.bg

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 12
        anchors.rightMargin: 12
        spacing: 4

        IconButton {
            visible: header.showBack
            iconSource: "icons/back.svg"
            toolTip: qsTr("Back")
            onClicked: header.backClicked()
        }

        Image {
            visible: !header.showBack
            source: "../assets/songfinder.svg"
            sourceSize: Qt.size(30, 30)
            Layout.leftMargin: 8
            Layout.rightMargin: 6
            Accessible.ignored: true
        }

        Label {
            text: header.title
            color: Theme.text
            font.pixelSize: Theme.fontLarge
            font.weight: Font.DemiBold
            elide: Text.ElideRight
            Layout.fillWidth: true
        }

        IconButton {
            visible: !header.showBack
            iconSource: "icons/history.svg"
            toolTip: qsTr("History")
            onClicked: header.historyClicked()
        }

        IconButton {
            visible: !header.showBack
            iconSource: "icons/settings.svg"
            toolTip: qsTr("Settings")
            onClicked: header.settingsClicked()
        }
    }
}
