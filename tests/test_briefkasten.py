#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Test für briefkasten.py und client/piperpost.py – läuft am PC ohne Piper:
# ein Ersatz-pico2wave schreibt eine Datei mit dem Text.
#   python3 tests/test_briefkasten.py
# Teil von piper-ansage, © 2026 PinkChickPower, GPL-3.0-or-later.
import json
import os
import signal
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "client"))
import piperpost  # noqa: E402

FAKE = r'''#!/bin/sh
# Ersatz für pico2wave: -w datei -l sprache -- text
out=""; lang=""
while [ $# -gt 0 ]; do
  case "$1" in -w) out=$2; shift 2;; -l) lang=$2; shift 2;; --) shift; break;; *) break;; esac
done
case "$*" in *FEHLER*) exit 3;; esac
{ echo "RIFF $lang ${PIPER_STIMME:-standard} $*"; head -c 200 /dev/zero; } > "$out"
'''

ok = 0


def pruefe(bed, was):
    global ok
    if not bed:
        print("FEHLER:", was)
        sys.exit(1)
    ok += 1


with tempfile.TemporaryDirectory() as home:
    fake = os.path.join(home, "pico2wave")
    with open(fake, "w") as f:
        f.write(FAKE)
    os.chmod(fake, 0o755)
    app = os.path.join(home, ".local", "share", "org.test", "harbour-test")
    os.makedirs(app)
    env = dict(os.environ, HOME=home, PIPER_PICO2WAVE=fake, PIPER_BRIEFKASTEN_RESCAN="0.5")
    dienst = subprocess.Popen([sys.executable, os.path.join(ROOT, "briefkasten.py")], env=env,
                              stderr=subprocess.PIPE)
    try:
        # Vor dem Ordner: nicht bereit, Ordner wird angelegt, dann findet der Dienst ihn
        pruefe(not os.path.isdir(piperpost.ordner(app)), "Ordner fehlt am Anfang")
        t = time.time()
        pruefe(piperpost.bereit(app, warten=True), "Dienst meldet sich")
        print("Dienst gefunden nach %.1f s" % (time.time() - t))
        pruefe(piperpost.info(app)["version"].startswith("1."), "Version in dienst.json")

        wav = piperpost.sprich(app, "Jetzt links abbiegen.", "de-DE", "kerstin", ident="ansage-1")
        inhalt = open(wav, "rb").read()
        pruefe(b"de-DE kerstin Jetzt links abbiegen." in inhalt, "Text, Sprache, Stimme kommen an")

        # Text, der mit - beginnt, und Sonderzeichen: keine Option, keine Shell
        wav = piperpost.sprich(app, "-w /tmp/x; $(rm -rf ~) „Straße“", "de-DE", ident="ansage-2")
        pruefe("„Straße“".encode() in open(wav, "rb").read(), "Sonderzeichen unverändert")
        pruefe(os.path.isdir(app), "nichts gelöscht")

        # ungültige Stimme wird ignoriert
        wav = piperpost.sprich(app, "Hallo", "en-GB", "../böse", ident="ansage-3")
        pruefe(b"en-GB standard Hallo" in open(wav, "rb").read(), "ungültige Stimme ignoriert")

        # Fehler kommt als PiperFehler an
        try:
            piperpost.sprich(app, "FEHLER bitte", ident="ansage-4")
            pruefe(False, "Fehler erwartet")
        except piperpost.PiperFehler as e:
            pruefe("pico2wave" in str(e), "Fehlermeldung")

        # Leerer Text
        try:
            piperpost.sprich(app, "", ident="leer")
            pruefe(False, "Fehler bei leerem Text erwartet")
        except piperpost.PiperFehler as e:
            pruefe("kein Text" in str(e), "leerer Text")

        # Anfrage mit ungültigem Namen wird nur gelöscht
        boese = os.path.join(piperpost.ordner(app), "a.b.anfrage")
        with open(boese, "w") as f:
            json.dump({"text": "x"}, f)
        time.sleep(0.5)
        pruefe(not os.path.exists(boese), "ungültiger Name gelöscht")

        # zweiter Briefkasten (App ohne Organisation)
        app2 = os.path.join(home, ".local", "share", "harbour-zwei")
        os.makedirs(app2)
        pruefe(piperpost.bereit(app2, warten=True), "zweiter Briefkasten")
        pruefe(piperpost.sprich(app2, "Zwei", "en-GB").endswith("ansage.wav"), "zweiter spricht")

        # Ende: dienst.json verschwindet, App merkt es sofort
        dienst.send_signal(signal.SIGTERM)
        dienst.wait(5)
        pruefe(piperpost.info(app) is None, "Abmeldung beim Beenden")
        pruefe(not piperpost.bereit(app), "nicht mehr bereit")
    finally:
        if dienst.poll() is None:
            dienst.kill()
        log = dienst.stderr.read().decode()
print(log.strip())
print("ok: %d Prüfungen" % ok)
