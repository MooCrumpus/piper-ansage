#!/usr/bin/python3
# -*- coding: utf-8 -*-
#
# piper-briefkasten – Sprachausgabe für Apps in der Sailjail-Sandbox
#
# Apps aus dem Jolla Store laufen in einer Sandbox und können /usr/bin/pico2wave
# nicht aufrufen. Sie dürfen aber in ihren eigenen Datenordner schreiben. Dieser
# Dienst läuft ohne Sandbox als systemd-Benutzerdienst und schaut dort nach:
#
#   ~/.local/share/<Organisation>/<App>/piper-ansage/      („Briefkasten“)
#
# Ablauf (ausführlich in README.md, Abschnitt „Für App-Entwickler“):
#   1. Die App legt den Ordner piper-ansage/ an.
#   2. Der Dienst findet ihn (spätestens nach RESCAN Sekunden) und schreibt
#      dienst.json hinein, erneuert jede Minute = „ich bin da“.
#   3. Die App schreibt <id>.anfrage (JSON: text, sprache, stimme) –
#      erst als Hilfsdatei, dann umbenennen, damit nichts halb gelesen wird.
#   4. Der Dienst spricht den Text mit pico2wave (Piper) und legt <id>.wav ab,
#      bei Fehlern <id>.fehler. Die Anfrage löscht er.
#
# Teil von piper-ansage, © 2026 PinkChickPower, GPL-3.0-or-later.

import ctypes
import ctypes.util
import glob
import json
import os
import re
import select
import signal
import struct
import subprocess
import sys
import time

VERSION = "1.2.1"
HOME = os.path.expanduser("~")
SHARE = os.path.join(HOME, ".local", "share")
# Briefkästen: Datenordner von Sailjail-Apps (Organisation/App) und einfache App-Ordner
MUSTER = [os.path.join(SHARE, "*", "*", "piper-ansage"),
          os.path.join(SHARE, "*", "piper-ansage")]
PICO = os.environ.get("PIPER_PICO2WAVE", "/usr/bin/pico2wave")
RESCAN = float(os.environ.get("PIPER_BRIEFKASTEN_RESCAN", "10"))   # neue Briefkästen suchen
HERZSCHLAG = 60                                                       # dienst.json erneuern
AUFRAEUMEN = 24 * 3600                                                # alte Ergebnisse löschen

ID_OK = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SPRACHE_OK = re.compile(r"^[a-z]{2}([-_][A-Za-z]{2})?$")
STIMME_OK = re.compile(r"^[a-z0-9-]{1,32}$")
MAX_TEXT = 2000

# inotify-Konstanten (linux/inotify.h)
IN_CLOSE_WRITE = 0x00000008
IN_MOVED_TO = 0x00000080
IN_DELETE_SELF = 0x00000400
IN_MOVE_SELF = 0x00000800
IN_IGNORED = 0x00008000
IN_NONBLOCK = 0o4000
IN_CLOEXEC = 0o2000000


def log(*teile):
    print("piper-briefkasten:", *teile, file=sys.stderr, flush=True)


def schreibe_atomar(pfad, inhalt):
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(inhalt)
    os.replace(tmp, pfad)


def sprachen_installiert():
    """Sprachen, für die eine Piper-Stimme da ist (sonst spricht eSpeak)."""
    gefunden = set()
    for d in (os.path.join(SHARE, "piper-ansage", "stimmen"), "/usr/share/piper-ansage/stimmen"):
        for p in glob.glob(os.path.join(d, "*.onnx")):
            name = os.path.basename(p)
            if len(name) >= 7 and name[2] == "_":        # de_DE-thorsten-medium.onnx
                gefunden.add(name[:2])
            elif len(name) == 7:                         # de.onnx (Standard-Link)
                gefunden.add(name[:2])
    return sorted(gefunden)


class Inotify:
    """Kleine Hülle um inotify über ctypes (keine fremden Module nötig)."""

    def __init__(self):
        libc = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6", use_errno=True)
        self._add = libc.inotify_add_watch
        self._add.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_uint32]
        self._rm = libc.inotify_rm_watch
        self._rm.argtypes = [ctypes.c_int, ctypes.c_int]
        self.fd = libc.inotify_init1(IN_NONBLOCK | IN_CLOEXEC)
        if self.fd < 0:
            raise OSError(ctypes.get_errno(), "inotify_init1")
        self.wd = {}            # Watch-Nummer -> Ordner

    def beobachte(self, ordner):
        mask = IN_CLOSE_WRITE | IN_MOVED_TO | IN_DELETE_SELF | IN_MOVE_SELF
        wd = self._add(self.fd, os.fsencode(ordner), mask)
        if wd < 0:
            raise OSError(ctypes.get_errno(), "inotify_add_watch " + ordner)
        self.wd[wd] = ordner

    def ereignisse(self):
        """[(Ordner, Dateiname, Maske)] aller anstehenden Ereignisse."""
        try:
            daten = os.read(self.fd, 65536)
        except BlockingIOError:
            return []
        aus, pos = [], 0
        while pos + 16 <= len(daten):
            wd, mask, _cookie, laenge = struct.unpack_from("iIII", daten, pos)
            name = daten[pos + 16:pos + 16 + laenge].split(b"\0", 1)[0].decode("utf-8", "replace")
            pos += 16 + laenge
            ordner = self.wd.get(wd)
            if mask & IN_IGNORED:
                self.wd.pop(wd, None)
            if ordner:
                aus.append((ordner, name, mask))
        return aus


class Briefkasten:
    def __init__(self):
        self.kaesten = set()
        self.letzter_herzschlag = 0.0
        self.letztes_aufraeumen = 0.0
        try:
            self.ino = Inotify()
        except (OSError, AttributeError) as e:
            log("inotify nicht verfügbar, schaue alle 0,5 s nach:", e)
            self.ino = None

    # ---- Briefkästen finden und melden -------------------------------
    def suche(self):
        gefunden = set()
        for m in MUSTER:
            for d in glob.glob(m):
                if os.path.isdir(d) and not os.path.islink(d):
                    gefunden.add(d)
        neu = gefunden - self.kaesten
        for d in sorted(neu):
            log("Briefkasten:", d)
            if self.ino:
                try:
                    self.ino.beobachte(d)
                except OSError as e:
                    log(e)
                    continue
            self.kaesten.add(d)
            self.melde(d)
            self.leere(d)          # liegengebliebene Anfragen
        self.kaesten &= gefunden | neu

    def melde(self, d):
        info = {"version": VERSION, "zeit": int(time.time()), "sprachen": sprachen_installiert()}
        try:
            schreibe_atomar(os.path.join(d, "dienst.json"), json.dumps(info))
        except OSError as e:
            log("dienst.json:", d, e)

    def herzschlag(self):
        jetzt = time.time()
        if jetzt - self.letzter_herzschlag >= HERZSCHLAG:
            self.letzter_herzschlag = jetzt
            for d in list(self.kaesten):
                self.melde(d)
        if jetzt - self.letztes_aufraeumen >= 3600:
            self.letztes_aufraeumen = jetzt
            self.raeume_auf()

    def raeume_auf(self):
        grenze = time.time() - AUFRAEUMEN
        for d in list(self.kaesten):
            for p in glob.glob(os.path.join(d, "*.wav")) + glob.glob(os.path.join(d, "*.fehler")):
                try:
                    if os.path.getmtime(p) < grenze:
                        os.remove(p)
                except OSError:
                    pass

    def abmelden(self):
        for d in self.kaesten:
            try:
                os.remove(os.path.join(d, "dienst.json"))
            except OSError:
                pass

    # ---- Anfragen bearbeiten -----------------------------------------
    def leere(self, d):
        for p in sorted(glob.glob(os.path.join(d, "*.anfrage")), key=os.path.getmtime):
            self.bearbeite(d, os.path.basename(p))

    def bearbeite(self, d, name):
        if not name.endswith(".anfrage"):
            return
        ident = name[:-len(".anfrage")]
        pfad = os.path.join(d, name)
        if not ID_OK.match(ident):
            log("ungültiger Name:", pfad)
            self._weg(pfad)
            return
        try:
            with open(pfad, encoding="utf-8") as f:
                anfrage = json.load(f)
        except FileNotFoundError:
            return
        except (OSError, ValueError) as e:
            self._fehler(d, ident, "unlesbare Anfrage: %s" % e)
            self._weg(pfad)
            return
        self._weg(pfad)
        wav = os.path.join(d, ident + ".wav")
        self._weg(wav)
        self._weg(os.path.join(d, ident + ".fehler"))

        text = str(anfrage.get("text") or "").replace("\n", " ").strip()[:MAX_TEXT]
        sprache = str(anfrage.get("sprache") or "en-GB")
        stimme = str(anfrage.get("stimme") or "")
        if not text:
            self._fehler(d, ident, "kein Text")
            return
        if not SPRACHE_OK.match(sprache):
            sprache = "en-GB"
        env = dict(os.environ)
        env.pop("PIPER_STIMME", None)
        if STIMME_OK.match(stimme):
            env["PIPER_STIMME"] = stimme
        tmp = os.path.join(d, ident + ".tmp.wav")
        try:
            # Text als eigenes Argument, keine Shell – Inhalt der Anfrage wird nie ausgeführt
            subprocess.run([PICO, "-w", tmp, "-l", sprache, "--", text], env=env, timeout=60,
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.path.getsize(tmp) < 100:
                raise OSError("leere WAV-Datei")
            os.chmod(tmp, 0o644)
            os.replace(tmp, wav)
        except (OSError, subprocess.SubprocessError) as e:
            self._weg(tmp)
            self._fehler(d, ident, "pico2wave: %s" % e)

    def _fehler(self, d, ident, text):
        log(d, ident, text)
        try:
            schreibe_atomar(os.path.join(d, ident + ".fehler"), text + "\n")
        except OSError:
            pass

    @staticmethod
    def _weg(pfad):
        try:
            os.remove(pfad)
        except OSError:
            pass

    # ---- Hauptschleife -----------------------------------------------
    def laufe(self):
        letzte_suche = 0.0
        while True:
            jetzt = time.time()
            if jetzt - letzte_suche >= RESCAN:
                letzte_suche = jetzt
                self.suche()
            self.herzschlag()
            if self.ino:
                bereit, _, _ = select.select([self.ino.fd], [], [], RESCAN)
                if bereit:
                    for d, name, mask in self.ino.ereignisse():
                        if mask & (IN_DELETE_SELF | IN_MOVE_SELF):
                            self.kaesten.discard(d)
                        elif name.endswith(".anfrage"):
                            self.bearbeite(d, name)
            else:
                time.sleep(0.5)
                for d in list(self.kaesten):
                    self.leere(d)


def main():
    if "--version" in sys.argv:
        print(VERSION)
        return
    b = Briefkasten()

    def ende(_sig, _frame):
        b.abmelden()
        sys.exit(0)
    signal.signal(signal.SIGTERM, ende)
    signal.signal(signal.SIGINT, ende)
    log("Version", VERSION, "läuft, pico2wave:", PICO)
    b.laufe()


if __name__ == "__main__":
    main()
