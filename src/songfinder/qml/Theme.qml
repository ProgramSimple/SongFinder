pragma Singleton
import QtQuick
import SongFinder.Backend

QtObject {
    readonly property bool dark: Backend.theme === "dark"
                                 || (Backend.theme === "system" && Qt.styleHints.colorScheme === Qt.Dark)

    readonly property color bg: dark ? "#0f1115" : "#f5f6fa"
    readonly property color surface: dark ? "#181b22" : "#ffffff"
    readonly property color surfaceAlt: dark ? "#22262f" : "#eef0f6"
    readonly property color hover: dark ? "#272c37" : "#e7eaf3"
    readonly property color border: dark ? "#2a2f3a" : "#e2e5ee"
    readonly property color text: dark ? "#eef1f7" : "#151821"
    readonly property color textMuted: dark ? "#9aa3b5" : "#5f687c"
    readonly property color accent: dark ? "#6b80ff" : "#4a5ff0"
    readonly property color accentSoft: dark ? "#252d5c" : "#e3e7ff"
    readonly property color textOnAccent: "#ffffff"
    readonly property color danger: dark ? "#ff7a7a" : "#cf3f3f"

    readonly property int radius: 16
    readonly property int radiusSmall: 10
    readonly property int spacing: 12
    readonly property int pagePadding: 20

    readonly property int fontSmall: 12
    readonly property int fontBody: 14
    readonly property int fontLarge: 17
    readonly property int fontTitle: 22
}
