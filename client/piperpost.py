# -*- coding: utf-8 -*-
#
# piperpost – Ansagen über den piper-ansage-Briefkasten (für Apps in der Sandbox)
#
# Apps aus dem Jolla Store laufen in der Sailjail-Sandbox und können
# /usr/bin/pico2wave nicht aufrufen. Ist piper-ansage installiert, läuft
# außerhalb der Sandbox der Dienst „piper-briefkasten“. Er schaut in den
# Ordner piper-ansage/ im Datenordner der App und spricht dort abgelegte Texte.
#
# Benutzung (Datenordner = StandardPaths.data, z. B.
# ~/.local/share/org.example/harbour-beispiel):
#
#     import piperpost
#     if piperpost.bereit(datenordner):
#         wav = piperpost.sprich(datenordner, "Jetzt links abbiegen.", "de-DE", "kerstin")
#         # wav mit QtMultimedia abspielen
#
# Nur Standardbibliothek, läuft mit Python 3.4+. Diese Datei darf frei in
# eigene Apps kopiert werden.
#
# Teil von piper-ansage, © 2026 PinkChickPower, GPL-3.0-or-later.
# Abweichend davon darf diese eine Datei auch unter der MIT-Lizenz genutzt werden.

import json
import os
import time

ORDNER = "piper-ansage"
FRISCH = 180          # dienst.json älter als 3 min = Dienst läuft nicht
SUCHZEIT = 12         # so lange braucht der Dienst höchstens, einen neuen Ordner zu finden


class PiperFehler(Exception):
    pass


def ordner(datenordner):
    return os.path.join(datenordner, ORDNER)


def info(datenordner):
    """Inhalt von dienst.json (version, zeit, sprachen) oder None, wenn kein Dienst läuft."""
    p = os.path.join(ordner(datenordner), "dienst.json")
    try:
        if time.time() - os.path.getmtime(p) > FRISCH:
            return None
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def bereit(datenordner, warten=False):
    """True, wenn der Briefkasten-Dienst läuft. Legt den Ordner an, falls er fehlt.
    warten=True: war der Ordner neu, bis zu SUCHZEIT Sekunden auf den Dienst warten."""
    d = ordner(datenordner)
    neu = not os.path.isdir(d)
    if neu:
        try:
            os.makedirs(d)
        except OSError:
            return False
    if info(datenordner) is not None:
        return True
    if neu and warten:
        ende = time.time() + SUCHZEIT
        while time.time() < ende:
            time.sleep(0.25)
            if info(datenordner) is not None:
                return True
    return False


def _weg(pfad):
    try:
        os.remove(pfad)
    except OSError:
        pass


def sprich(datenordner, text, sprache="de-DE", stimme="", ident="ansage", warten=20.0):
    """Text sprechen lassen. Gibt den Pfad der fertigen WAV-Datei zurück
    oder wirft PiperFehler. ident: Name der Datei (Buchstaben, Ziffern, - und _);
    mit wechselnden Namen (ansage-0 … ansage-3) überschreibt keine Ansage die
    gerade laufende."""
    d = ordner(datenordner)
    wav = os.path.join(d, ident + ".wav")
    fehler = os.path.join(d, ident + ".fehler")
    anfrage = os.path.join(d, ident + ".anfrage")
    if not os.path.isdir(d):
        os.makedirs(d)
    _weg(wav)
    _weg(fehler)
    daten = {"text": text, "sprache": sprache}
    if stimme:
        daten["stimme"] = stimme
    tmp = os.path.join(d, ident + ".anfrage-tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False)
    os.replace(tmp, anfrage)        # erst jetzt sieht der Dienst die Anfrage

    ende = time.time() + warten
    while time.time() < ende:
        if os.path.exists(wav):
            return wav
        if os.path.exists(fehler):
            try:
                with open(fehler, encoding="utf-8") as f:
                    grund = f.read().strip()
            except OSError:
                grund = ""
            _weg(fehler)
            raise PiperFehler(grund or "Fehler")
        time.sleep(0.05)
    _weg(anfrage)
    raise PiperFehler("Zeitüberschreitung")
