import QtQuick
import QtQuick.Controls.Basic
import SongFinder.Backend
import "."

ComboBox {
    id: picker

    model: Backend.sources
    textRole: "name"
    valueRole: "id"
    currentIndex: Math.max(0, picker.indexOfValue(Backend.sourceId))
    implicitHeight: 40
    font.pixelSize: Theme.fontBody
    Accessible.name: qsTr("Audio source")

    onActivated: Backend.sourceId = picker.currentValue

    Connections {
        target: Backend
        function onSourcesChanged() { picker.currentIndex = Math.max(0, picker.indexOfValue(Backend.sourceId)) }
        function onSettingsChanged() { picker.currentIndex = Math.max(0, picker.indexOfValue(Backend.sourceId)) }
    }

    contentItem: Label {
        leftPadding: 14
        rightPadding: picker.indicator.width + 6
        text: picker.displayText
        color: Theme.text
        font: picker.font
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }

    background: Rectangle {
        radius: height / 2
        color: picker.down ? Theme.border : picker.hovered || picker.visualFocus ? Theme.hover : Theme.surfaceAlt
    }

    delegate: ItemDelegate {
        id: option

        required property var modelData
        required property int index

        width: ListView.view ? ListView.view.width : implicitWidth
        text: option.modelData.name
        icon.source: option.modelData.kind === "mic" ? "icons/mic.svg" : "icons/speaker.svg"
        icon.color: Theme.text
        icon.width: 18
        icon.height: 18
        highlighted: picker.highlightedIndex === option.index
        font.weight: picker.currentIndex === option.index ? Font.DemiBold : Font.Normal
    }
}
