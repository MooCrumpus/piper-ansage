# Übersetzungen von Piper-Stimmen

Je Sprache eine Textdatei `<code>.txt` mit Paaren:

    de: Deutscher Originaltext (aus qsTr("…") in qml/, nicht ändern)
    en: Übersetzung

- Platzhalter `%1`, `%2` … unverändert übernehmen.
- `\n` steht für einen Zeilenumbruch; Texte mit Leerzeichen am Rand in "…".
- Fehlt eine Zeile, zeigt die App den englischen Text.

Danach `python3 tools/make_ts.py` – prüft alles und schreibt `translations/*.ts` und `*.qm`
(braucht `lrelease`, Ubuntu: `sudo apt install qttools5-dev-tools`).
Neue Sprache: einfach `xx.txt` anlegen.
