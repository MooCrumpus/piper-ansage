/*
 * Piper-Stimmen – Oberfläche von piper-ansage für Sailfish OS
 * Stimmen laden, Standardstimme je Sprache wählen, Probe anhören,
 * Briefkasten-Dienst für Sandbox-Apps (TransitHop, VoltHop …) prüfen.
 * Texte in qsTr (Deutsch = Quelltext), Übersetzungen in translations/.
 * Autor: PinkChickPower, Lizenz GPL-3.0-or-later
 */
import QtQuick 2.6
import Sailfish.Silica 1.0
import io.thp.pyotherside 1.5

ApplicationWindow {
    id: app
    initialPage: Qt.resolvedUrl("pages/MainPage.qml")
    cover: Qt.resolvedUrl("cover/CoverPage.qml")
    allowedOrientations: defaultAllowedOrientations

    readonly property string version: "1.2.1"

    property bool bereit: false         // Python geladen, Liste gelesen
    property var dienst: ({})           // {aktiv, apps: [{name, bereit}]}
    property int freiMb: -1             // freier Platz im Stimmenordner
    property string meldung: ""         // letzte Fehlermeldung (oben auf der Hauptseite)
    property string probeName: ""       // Stimme, deren Probe gerade läuft
    property string probeZustand: ""    // "rechnet", "spielt" oder ""
    property int stand: 0               // zählt jedes Aktualisieren (für Bindungen ans Modell)

    // Eine Zeile je Stimme. Wird an Ort und Stelle aktualisiert, damit die
    // Liste beim Laden nicht nach oben springt.
    ListModel { id: stimmenModel }
    property alias stimmen: stimmenModel

    // ------------------------------------------------------------ Anzeige-Hilfen
    function spracheName(code) {
        if (code === "de") return qsTr("Deutsch")
        if (code === "en") return qsTr("Englisch")
        if (code === "fr") return qsTr("Französisch")
        if (code === "es") return qsTr("Spanisch")
        return code
    }
    function titel(name) {      // thorsten-high -> Thorsten (high)
        var t = name.split("-")
        var s = t[0].charAt(0).toUpperCase() + t[0].slice(1)
        return t.length > 1 ? s + " (" + t.slice(1).join(" ") + ")" : s
    }
    function details(s) {
        var teile = []
        if (s.geschlecht === "f") teile.push(qsTr("Frau"))
        else if (s.geschlecht === "m") teile.push(qsTr("Mann"))
        if (s.region === "en_GB") teile.push(qsTr("britisch"))
        if (s.qualitaet === "x_low") teile.push(qsTr("sehr schnell, einfacher Klang"))
        else if (s.qualitaet === "low") teile.push(qsTr("einfache Qualität"))
        else if (s.qualitaet === "medium") teile.push(qsTr("gute Qualität"))
        else if (s.qualitaet === "high") teile.push(qsTr("beste Qualität, langsamer"))
        if (s.mb > 0) teile.push(qsTr("%1 MB").arg(s.mb))
        return teile.join(" · ")
    }
    function standardVon(sprache) {
        for (var i = 0; i < stimmenModel.count; i++) {
            var s = stimmenModel.get(i)
            if (s.sprache === sprache && s.standard) return titel(s.name)
        }
        return ""
    }
    function index(name) {
        for (var i = 0; i < stimmenModel.count; i++)
            if (stimmenModel.get(i).name === name) return i
        return -1
    }

    // ------------------------------------------------------------ Aufrufe an Python
    function aktualisieren() {
        py.call("stimmen.liste", [], function(r) {
            var neu = r.stimmen
            var gleich = neu.length === stimmenModel.count
            for (var i = 0; gleich && i < neu.length; i++)
                gleich = stimmenModel.get(i).name === neu[i].name
            for (i = 0; i < neu.length; i++) {
                var alt = gleich ? stimmenModel.get(i).anteil : 0
                neu[i].anteil = neu[i].laedt ? alt : 0
                if (gleich) stimmenModel.set(i, neu[i])
            }
            if (!gleich) {
                stimmenModel.clear()
                for (i = 0; i < neu.length; i++) stimmenModel.append(neu[i])
            }
            dienst = r.dienst
            freiMb = r.frei
            bereit = true
            stand++
        })
    }
    function laden(name) {
        var i = index(name)
        if (i >= 0 && freiMb >= 0 && stimmenModel.get(i).mb + 50 > freiMb) {
            meldung = qsTr("Zu wenig freier Speicher (%1 MB frei).").arg(freiMb)
            return
        }
        meldung = ""
        py.call("stimmen.laden", [name], function() {
            if (i >= 0) { stimmenModel.setProperty(i, "laedt", true); stimmenModel.setProperty(i, "anteil", 0) }
        })
    }
    function abbrechen(name) { py.call("stimmen.abbrechen", [name]) }
    function alsStandard(name) { py.call("stimmen.standard", [name], function() { aktualisieren() }) }
    function loeschen(name) { py.call("stimmen.loeschen", [name], function() { aktualisieren() }) }
    function probe(name) {
        if (probeName === name && probeZustand !== "") {
            py.call("stimmen.probe_stopp", [])
            return
        }
        py.call("stimmen.probe", [name])
    }
    function dienstStarten() {
        py.call("stimmen.dienst_starten", [], function(d) { dienst = d })
    }

    Python {
        id: py
        Component.onCompleted: {
            addImportPath(Qt.resolvedUrl("py"))
            setHandler("fortschritt", function(name, anteil) {
                var i = app.index(name)
                if (i >= 0) app.stimmen.setProperty(i, "anteil", anteil)
            })
            setHandler("fertig", function(name, ok, fehler) {
                if (!ok && fehler !== "abgebrochen")
                    app.meldung = qsTr("%1 konnte nicht geladen werden: %2").arg(app.titel(name)).arg(fehler)
                app.aktualisieren()
            })
            setHandler("probe", function(name, zustand, fehler) {
                app.probeName = name
                app.probeZustand = zustand
                if (fehler) app.meldung = qsTr("Probe fehlgeschlagen: %1").arg(fehler)
            })
            importModule("stimmen", function() {
                py.call("stimmen.init", [Qt.locale().name], function() { app.aktualisieren() })
            })
        }
        onError: {
            console.log("Python: " + traceback)
            app.meldung = qsTr("Interner Fehler – Einzelheiten im Protokoll.")
        }
    }

    // Dienststatus und neue Briefkästen gelegentlich nachsehen, solange die App offen ist
    Timer {
        interval: 15000
        repeat: true
        running: Qt.application.state === Qt.ApplicationActive && app.bereit
        onTriggered: py.call("stimmen.dienst", [], function(d) { app.dienst = d })
    }
}
