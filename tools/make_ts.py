#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Piper-Stimmen (piper-ansage) – Übersetzungsdateien erzeugen
# Copyright (C) 2026 PinkChickPower, GPL-3.0-or-later
#
# Quelle der Übersetzungen: translations/src/<sprache>.txt (Paare "de: …" / "<sprache>: …").
# Daraus entstehen
#   translations/piper-ansage.ts / .qm        Englisch (Rückfall für alle anderen Sprachen)
#   translations/piper-ansage-de.ts / .qm     Deutsch (Quelltexte sind deutsch)
#   translations/piper-ansage-<xx>.ts / .qm   jede weitere Sprache
# Die .qm lädt sailfish-qml passend zur Telefonsprache. Der Python-Teil (qml/py/stimmen.py)
# hat keine eigenen Texte: er liefert Kennungen und Zahlen, QML übersetzt.
#
# Prüft: jeder qsTr-Text aus QML steht in en.txt, Platzhalter (%1, %2 …) bleiben erhalten.
# Fehlt ein Text in einer anderen Sprache, wird der englische eingesetzt (und gemeldet).
# Aufruf:  python3 tools/make_ts.py          (braucht lrelease: sudo apt install qttools5-dev-tools)
#          python3 tools/make_ts.py --list   alle Texte ausgeben, die übersetzt werden müssen
import glob
import os
import re
import subprocess
import sys
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QML = os.path.join(ROOT, "qml")
TS = os.path.join(ROOT, "translations")
SRC = os.path.join(TS, "src")
APP = "piper-ansage"

PH = re.compile(r"%(?:\d|%)")
# qsTr("…") auch über mehrere Zeilen mit + verkettet
PAT = re.compile(r'qsTr\(\s*((?:"(?:[^"\\]|\\.)*"\s*\+?\s*)+)\)')


def qml_unescape(s):
    return s.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")


def read_translations(code):
    """translations/src/<code>.txt -> {deutscher Text: Übersetzung}; \\n = Zeilenumbruch,
    Texte mit Leerzeichen am Rand stehen in "…"."""
    def clean(s):
        if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
            s = s[1:-1]
        return s.replace("\\n", "\n")
    table, de = {}, None
    try:
        with open(os.path.join(SRC, code + ".txt"), encoding="utf-8") as f:
            for raw in f:
                line = raw.rstrip("\r\n")
                if line.startswith("de: "):
                    de = clean(line[4:])
                elif de is not None and line.startswith(code + ": "):
                    text = clean(line[len(code) + 2:])
                    if text.strip():
                        table[de] = text
                    de = None
    except OSError:
        pass
    return table


def collect_qml():
    """{Kontext (Dateiname ohne .qml): [(Text, Datei, Zeile)]}"""
    ctx = {}
    for f in sorted(glob.glob(os.path.join(QML, "**", "*.qml"), recursive=True)):
        src = open(f, encoding="utf-8").read()
        name = os.path.splitext(os.path.basename(f))[0]
        for m in PAT.finditer(src):
            text = qml_unescape("".join(re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))))
            line = src.count("\n", 0, m.start()) + 1
            ctx.setdefault(name, []).append((text, os.path.relpath(f, TS), line))
    return ctx


def write_ts(code, translate):
    ctx = collect_qml()
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<!DOCTYPE TS>', '<TS version="2.1" language="%s">' % code]
    for name in sorted(ctx):
        out += ["<context>", "    <name>%s</name>" % name]
        done = set()
        for text, rel, line in ctx[name]:
            if text in done:
                continue
            done.add(text)
            tr = translate(text)
            out += ["    <message>", '        <location filename="%s" line="%d"/>' % (rel, line),
                    "        <source>%s</source>" % escape(text),
                    ('        <translation type="unfinished"></translation>' if tr is None
                     else "        <translation>%s</translation>" % escape(tr)),
                    "    </message>"]
        out.append("</context>")
    out.append("</TS>")
    path = os.path.join(TS, APP + (".ts" if code == "en" else "-%s.ts" % code))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    return path


def main():
    texts = []
    for items in collect_qml().values():
        for t, _r, _l in items:
            if t not in texts:
                texts.append(t)
    if "--list" in sys.argv:
        for t in texts:
            print(t.replace("\n", "\\n"))
        return
    en = read_translations("en")
    errors = []
    missing = [t for t in texts if t not in en]
    if missing:
        errors.append("Ohne englische Übersetzung (in translations/src/en.txt ergänzen):\n  "
                      + "\n  ".join(m.replace("\n", "\\n") for m in missing))
    tables = {"en": en}
    for path in sorted(glob.glob(os.path.join(SRC, "*.txt"))):
        code = os.path.splitext(os.path.basename(path))[0]
        if code not in ("en", "de"):
            tables[code] = read_translations(code)
    for code, tb in tables.items():
        for de, tr in tb.items():
            if sorted(PH.findall(de)) != sorted(PH.findall(tr)):
                errors.append("%s: Platzhalter passen nicht: %r -> %r" % (code, de, tr))
        if code != "en":
            gaps = [t for t in texts if t in en and t not in tb]
            if gaps:
                print("%s: %d Texte fehlen, dort gilt Englisch" % (code, len(gaps)))
    paths = [write_ts("en", en.get), write_ts("de", lambda s: s)]
    for code, tb in tables.items():
        if code != "en":
            paths.append(write_ts(code, lambda s, tb=tb: tb.get(s, en.get(s))))
    for p in paths:
        subprocess.run(["lrelease", "-silent", p, "-qm", p[:-3] + ".qm"], check=True)
    for e in errors:
        print(e)
    if errors:
        sys.exit(1)
    print("ok: %d Texte, Sprachen: %s" % (len(texts), ", ".join(["de"] + sorted(tables))))


if __name__ == "__main__":
    main()
