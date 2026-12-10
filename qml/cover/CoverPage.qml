/*
 * Piper-Stimmen – Cover: Standardstimme je Sprache
 * Autor: PinkChickPower, Lizenz GPL-3.0-or-later
 */
import QtQuick 2.6
import Sailfish.Silica 1.0

CoverBackground {
    Column {
        anchors.centerIn: parent
        width: parent.width - 2 * Theme.paddingLarge
        spacing: Theme.paddingSmall

        Label {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            color: Theme.highlightColor
            text: "Piper"
        }
        Repeater {
            model: ["de", "en", "fr", "es"]
            Label {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                font.pixelSize: Theme.fontSizeExtraSmall
                truncationMode: TruncationMode.Fade
                // app.stand ändert sich bei jedem Aktualisieren -> Bindung neu auswerten
                readonly property string stimme: app.stand >= 0 ? app.standardVon(modelData) : ""
                visible: stimme !== ""
                text: modelData.toUpperCase() + ": " + stimme
            }
        }
        Label {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            font.pixelSize: Theme.fontSizeExtraSmall
            color: app.dienst.aktiv === true ? Theme.secondaryColor : Theme.errorColor
            wrapMode: Text.Wrap
            text: app.dienst.aktiv === true ? qsTr("Dienst läuft") : qsTr("Dienst aus")
        }
    }
}
