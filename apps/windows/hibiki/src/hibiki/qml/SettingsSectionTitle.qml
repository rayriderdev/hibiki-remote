import QtQuick
import QtQuick.Layouts

UiLabel {
    id: root

    kind: sectionTitleKind
    font.weight: Font.Normal
    Layout.fillWidth: true
    Layout.leftMargin: tokens.spacingLarge
    Layout.topMargin: tokens.spacingSmall
    Layout.bottomMargin: tokens.spacingSmall
}
