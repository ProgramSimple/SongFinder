import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import "."

ItemDelegate {
    id: row

    required property int index
    required property string title
    required property string artist
    required property string coverUrl
    required property string foundAt
    required property var links

    property bool removable: false

    signal removeRequested()

    implicitHeight: 64
    leftPadding: 8
    rightPadding: 8
    hoverEnabled: true
    Accessible.name: qsTr("%1 by %2").arg(row.title).arg(row.artist)

    background: Rectangle {
        radius: Theme.radiusSmall
        color: row.down ? Theme.border : row.hovered || row.visualFocus ? Theme.hover : "transparent"
    }

    contentItem: RowLayout {
        spacing: 12

        CoverImage {
            source: row.coverUrl
            Layout.preferredWidth: 48
            Layout.preferredHeight: 48
        }

        ColumnLayout {
            spacing: 2
            Layout.fillWidth: true

            Label {
                text: row.title
                color: Theme.text
                font.pixelSize: Theme.fontBody + 1
                font.weight: Font.Medium
                elide: Text.ElideRight
                Layout.fillWidth: true
            }

            Label {
                text: row.foundAt !== "" ? qsTr("%1 · %2").arg(row.artist).arg(row.foundAt) : row.artist
                color: Theme.textMuted
                font.pixelSize: Theme.fontSmall + 1
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
        }

        IconButton {
            visible: row.removable
            iconSource: "icons/trash.svg"
            iconColor: Theme.textMuted
            toolTip: qsTr("Remove from history")
            onClicked: row.removeRequested()
        }
    }
}
