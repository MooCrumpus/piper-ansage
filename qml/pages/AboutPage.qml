/*
 * Piper-Stimmen – Über die App, Lizenzen
 * Autor: PinkChickPower, Lizenz GPL-3.0-or-later
 */
import QtQuick 2.6
import Sailfish.Silica 1.0

Page {
    allowedOrientations: Orientation.All

    SilicaFlickable {
        anchors.fill: parent
        contentHeight: spalte.height + Theme.paddingLarge

        Column {
            id: spalte
            width: parent.width
            spacing: Theme.paddingMedium

            PageHeader { title: qsTr("Über Piper-Stimmen") }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                color: Theme.highlightColor
                text: "piper-ansage " + app.version
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                text: qsTr("Natürlich klingende Ansagen mit Piper, ganz ohne Internet. piper-ansage ersetzt pico2wave, so spricht Pure Maps mit Piper-Stimmen. Apps in der Sandbox (z. B. TransitHop und VoltHop) erreichen Piper über den Ansagen-Dienst: Sie legen ihre Texte in ihrem eigenen Datenordner ab, der Dienst spricht sie.")
            }

            SectionHeader { text: qsTr("Stimmen") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                text: qsTr("Die Stimmen kommen von huggingface.co/rhasspy/piper-voices und liegen in ~/.local/share/piper-ansage/stimmen. Jede Stimme hat ihre eigene Lizenz (steht in der .onnx.json-Datei und in der Modellbeschreibung).")
            }

            SectionHeader { text: qsTr("Lizenzen") }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
                text: "piper-ansage © 2026 PinkChickPower – GPL-3.0-or-later\n"
                      + "Piper 2023.11.14-2 – MIT\n"
                      + "piper-phonemize – MIT\n"
                      + "espeak-ng – GPL-3.0-or-later\n"
                      + "ONNX Runtime 1.14.1 – MIT"
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
                text: qsTr("Entwickelt mit Hilfe von KI-Werkzeugen.")
            }
        }
        VerticalScrollDecorator {}
    }
}
