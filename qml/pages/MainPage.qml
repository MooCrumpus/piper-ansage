/*
 * Piper-Stimmen – Hauptseite: Briefkasten-Dienst und Stimmenliste
 * Tippen: nicht installiert = laden, installiert = Probe anhören.
 * Gedrückt halten: Menü (laden/abbrechen, Probe, als Standard, löschen).
 * Autor: PinkChickPower, Lizenz GPL-3.0-or-later
 */
import QtQuick 2.6
import Sailfish.Silica 1.0

Page {
    id: page
    allowedOrientations: Orientation.All

    // Texte für den Kopf – als Seiteneigenschaften, damit der Kopf (eigene
    // Component) nur bindet und Seitenfunktionen keine ids darin brauchen.
    readonly property var apps: app.dienst.apps || []
    readonly property bool dienstAktiv: app.dienst.aktiv === true
    readonly property string appsText: {
        if (apps.length === 0) return qsTr("Noch keine App angemeldet. Apps wie TransitHop und VoltHop melden sich beim ersten Start.")
        var namen = []
        for (var i = 0; i < apps.length; i++) {
            var n = apps[i].name.replace(/^harbour-/, "")
            namen.push(n.charAt(0).toUpperCase() + n.slice(1))
        }
        return qsTr("Angemeldete Apps: %1").arg(namen.join(", "))
    }

    SilicaListView {
        id: liste
        anchors.fill: parent
        model: app.stimmen

        PullDownMenu {
            MenuItem {
                text: qsTr("Über Piper-Stimmen")
                onClicked: pageStack.push(Qt.resolvedUrl("AboutPage.qml"))
            }
            MenuItem {
                text: page.dienstAktiv ? qsTr("Dienst neu starten") : qsTr("Dienst starten")
                onClicked: app.dienstStarten()
            }
            MenuItem {
                text: qsTr("Aktualisieren")
                onClicked: app.aktualisieren()
            }
        }

        header: Column {
            width: liste.width
            spacing: Theme.paddingMedium

            PageHeader { title: qsTr("Piper-Stimmen") }

            // ---- Briefkasten-Dienst
            Row {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                spacing: Theme.paddingMedium
                Rectangle {
                    width: Theme.paddingLarge; height: width; radius: width / 2
                    anchors.verticalCenter: parent.verticalCenter
                    color: page.dienstAktiv ? "#4caf50" : Theme.errorColor
                }
                Label {
                    width: parent.width - Theme.paddingLarge - parent.spacing
                    wrapMode: Text.Wrap
                    color: Theme.highlightColor
                    text: page.dienstAktiv ? qsTr("Ansagen-Dienst läuft")
                                           : qsTr("Ansagen-Dienst läuft nicht")
                }
            }
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryHighlightColor
                text: page.appsText
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: app.bereit && !page.dienstAktiv
                text: qsTr("Dienst starten")
                onClicked: app.dienstStarten()
            }

            // ---- Fehlermeldung (Download, Probe)
            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                visible: app.meldung !== ""
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeSmall
                color: Theme.errorColor
                text: app.meldung
                MouseArea { anchors.fill: parent; onClicked: app.meldung = "" }
            }

            Label {
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x
                wrapMode: Text.Wrap
                font.pixelSize: Theme.fontSizeExtraSmall
                color: Theme.secondaryColor
                text: qsTr("Tippen lädt eine Stimme oder spielt eine Probe. Gedrückt halten für mehr. Die Standardstimme einer Sprache nutzen Pure Maps und alle Apps, die keine eigene Stimme wählen.")
                      + (app.freiMb >= 0 ? " " + qsTr("Frei: %1 MB.").arg(app.freiMb) : "")
            }
            Item { width: 1; height: Theme.paddingSmall }
        }

        section.property: "sprache"
        section.delegate: SectionHeader { text: app.spracheName(section) }

        delegate: ListItem {
            id: zeile
            contentHeight: Math.max(Theme.itemSizeMedium, spalte.height + 2 * Theme.paddingMedium)
            readonly property bool probeHier: app.probeName === model.name && app.probeZustand !== ""

            onClicked: {
                if (model.laedt) return
                if (model.installiert) app.probe(model.name)
                else app.laden(model.name)
            }

            Column {
                id: spalte
                x: Theme.horizontalPageMargin
                width: parent.width - 2 * x - status.width - Theme.paddingMedium
                anchors.verticalCenter: parent.verticalCenter
                Label {
                    width: parent.width
                    truncationMode: TruncationMode.Fade
                    text: app.titel(model.name)
                    color: model.standard ? Theme.highlightColor
                         : (zeile.highlighted ? Theme.highlightColor : Theme.primaryColor)
                    font.bold: model.standard
                }
                Label {
                    width: parent.width
                    wrapMode: Text.Wrap
                    font.pixelSize: Theme.fontSizeExtraSmall
                    color: zeile.highlighted ? Theme.secondaryHighlightColor : Theme.secondaryColor
                    text: app.details(model)
                }
                // Fortschrittsbalken beim Laden
                Item {
                    visible: model.laedt
                    width: parent.width
                    height: Theme.paddingMedium * 2
                    Rectangle {
                        anchors.verticalCenter: parent.verticalCenter
                        width: parent.width; height: Theme.paddingSmall; radius: height / 2
                        color: Theme.rgba(Theme.highlightBackgroundColor, 0.3)
                        Rectangle {
                            width: parent.width * Math.max(0.02, model.anteil)
                            height: parent.height; radius: parent.radius
                            color: Theme.highlightColor
                        }
                    }
                }
            }

            Label {
                id: status
                anchors.right: parent.right
                anchors.rightMargin: Theme.horizontalPageMargin
                anchors.verticalCenter: parent.verticalCenter
                font.pixelSize: Theme.fontSizeExtraSmall
                color: model.standard ? Theme.highlightColor : Theme.secondaryColor
                text: model.laedt ? Math.round(model.anteil * 100) + " %"
                    : zeile.probeHier ? (app.probeZustand === "rechnet" ? qsTr("…") : "♪")
                    : model.standard ? qsTr("Standard")
                    : model.installiert ? qsTr("geladen")
                    : qsTr("laden")
            }

            menu: ContextMenu {
                MenuItem {
                    visible: !model.installiert && !model.laedt
                    text: qsTr("Herunterladen (%1 MB)").arg(model.mb)
                    onClicked: app.laden(model.name)
                }
                MenuItem {
                    visible: model.laedt
                    text: qsTr("Herunterladen abbrechen")
                    onClicked: app.abbrechen(model.name)
                }
                MenuItem {
                    visible: model.installiert
                    text: zeile.probeHier ? qsTr("Probe anhalten") : qsTr("Probe anhören")
                    onClicked: app.probe(model.name)
                }
                MenuItem {
                    visible: model.installiert && !model.standard
                    text: qsTr("Als Standard für %1").arg(app.spracheName(model.sprache))
                    onClicked: app.alsStandard(model.name)
                }
                MenuItem {
                    visible: model.installiert && model.ort === "eigen"
                    text: qsTr("Löschen")
                    onClicked: {
                        var name = model.name
                        zeile.remorseAction(qsTr("Lösche %1").arg(app.titel(name)),
                                            function() { app.loeschen(name) })
                    }
                }
            }
        }

        ViewPlaceholder {
            enabled: app.bereit && liste.count === 0
            text: qsTr("Kein Stimmenkatalog gefunden")
            hintText: "/usr/share/piper-ansage/katalog.txt"
        }
        BusyIndicator {
            anchors.centerIn: parent
            size: BusyIndicatorSize.Large
            running: !app.bereit
        }
        VerticalScrollDecorator {}
    }
}
