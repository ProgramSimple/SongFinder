import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."

Rectangle {
    id: section

    property string title
    property string description
    default property alias content: body.data

    implicitHeight: column.implicitHeight + 2 * 16
    radius: Theme.radius
    color: Theme.surface
    border.color: Theme.border

    ColumnLayout {
        id: column

        anchors.fill: parent
        anchors.margins: 16
        spacing: 8

        Label {
            text: section.title
            color: Theme.text
            font.pixelSize: Theme.fontLarge - 1
            font.weight: Font.DemiBold
        }

        Label {
            visible: section.description !== ""
            text: section.description
            textFormat: Text.StyledText
            color: Theme.textMuted
            linkColor: Theme.accent
            wrapMode: Text.Wrap
            Layout.fillWidth: true
            onLinkActivated: link => Qt.openUrlExternally(link)

            HoverHandler {
                cursorShape: parent.hoveredLink !== "" ? Qt.PointingHandCursor : Qt.ArrowCursor
            }
        }

        ColumnLayout {
            id: body

            spacing: 8
            Layout.fillWidth: true
            Layout.topMargin: 4
        }
    }
}
