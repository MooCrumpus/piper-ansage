# -*- coding: utf-8 -*-
#
# Piper-Stimmen – Python-Teil der Oberfläche (über PyOtherSide)
#
# Liest katalog.txt, schaut nach, welche Stimmen da sind, lädt Stimmen von
# huggingface.co/rhasspy/piper-voices in ~/.local/share/piper-ansage/stimmen/,
# setzt die Standardstimme je Sprache (Link <sprache>.onnx), spielt Proben ab
# und zeigt den Zustand des Briefkasten-Dienstes.
# Gleiche Ordner und Regeln wie bin/piper-stimme und bin/pico2wave.
#
# Sichtbare Texte macht QML (qsTr); von hier kommen nur Kennungen und Zahlen,
# Fehlermeldungen technischer Art gehen unverändert durch.
#
# Teil von piper-ansage, © 2026 PinkChickPower, GPL-3.0-or-later.

import glob
import json
import os
import subprocess
import threading
import time
import urllib.request

try:
    import pyotherside
except ImportError:                     # Test am PC ohne PyOtherSide
    class pyotherside:                  # noqa: N801
        @staticmethod
        def send(*args):
            print("send", args)

VERSION = "1.2.1"
DIR = "/usr/share/piper-ansage"
HIER = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
STIMMEN = os.environ.get("PIPER_STIMMEN_DIR",
                         os.path.join(HOME, ".local", "share", "piper-ansage", "stimmen"))
ALT = os.path.join(DIR, "stimmen")
BASIS = "https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0"
PICO = os.environ.get("PIPER_PICO2WAVE", "/usr/bin/pico2wave")
DIENST = "piper-briefkasten.service"

# Probetexte in der Sprache der Stimme (nicht der Oberfläche); %s = Name der Stimme
PROBE = {
    "de": ("de-DE", "Hallo, ich bin %s. In 300 Metern rechts abbiegen auf die Wilhelmstraße."),
    "en": ("en-GB", "Hello, I am %s. In 300 metres, turn right onto Wilhelm Street."),
    "fr": ("fr-FR", "Bonjour, je suis %s. Dans 300 mètres, tournez à droite rue Wilhelm."),
    "es": ("es-ES", "Hola, soy %s. En 300 metros, gire a la derecha por la calle Wilhelm."),
}

# sailfish-qml startet Apps ohne Sandbox mit umask 000 – dann wären Stimmen und
# Ordner für alle beschreibbar (am Gerät gesehen bei 1.2.0). Daher fest 022.
os.umask(0o022)

_laeufe = {}            # Name -> threading.Event (gesetzt = abbrechen)
_probe = [None]         # laufender paplay-Prozess


def _katalog_datei():
    for p in (os.environ.get("PIPER_KATALOG", ""), os.path.join(DIR, "katalog.txt"),
              os.path.join(HIER, "..", "..", "katalog.txt")):
        if p and os.path.isfile(p):
            return p
    return ""


def katalog():
    """[{name, sprache, pfad, datei, geschlecht, mb, qualitaet, region}] aus katalog.txt"""
    aus = []
    p = _katalog_datei()
    if not p:
        return aus
    with open(p, encoding="utf-8") as f:
        for zeile in f:
            if zeile.startswith("#") or not zeile.strip():
                continue
            teile = zeile.split()
            if len(teile) < 3:
                continue
            pfad = teile[2]
            stuecke = pfad.split("/")          # de/de_DE/thorsten/medium
            if len(stuecke) != 4:
                continue
            aus.append({
                "name": teile[0],
                "sprache": teile[1],
                "pfad": pfad,
                "datei": "%s-%s-%s" % (stuecke[1], stuecke[2], stuecke[3]),
                "geschlecht": teile[3] if len(teile) > 3 else "",
                "mb": int(teile[4]) if len(teile) > 4 and teile[4].isdigit() else 0,
                "qualitaet": stuecke[3],       # x_low, low, medium, high
                "region": stuecke[1],          # de_DE, en_GB …
            })
    return aus


def _wo(datei):
    """'eigen' (Home), 'system' (alter Ort /usr/share) oder '' (nicht installiert)"""
    for ort, d in (("eigen", STIMMEN), ("system", ALT)):
        if os.path.isfile(os.path.join(d, datei + ".onnx")) and \
           os.path.isfile(os.path.join(d, datei + ".onnx.json")):
            return ort
    return ""


def _standard(sprache):
    """Dateiname (ohne .onnx) der Standardstimme einer Sprache oder ''"""
    for d in (STIMMEN, ALT):
        link = os.path.join(d, sprache + ".onnx")
        if os.path.lexists(link):
            ziel = os.path.realpath(link)
            if os.path.isfile(ziel):
                return os.path.basename(ziel)[:-len(".onnx")]
    return ""


def _rechte_reparieren():
    """Von 1.2.0 mit umask 000 angelegte Ordner/Dateien auf 755/644 setzen."""
    basis = os.path.dirname(STIMMEN)
    for d in (basis, STIMMEN):
        if os.path.isdir(d) and not os.path.islink(d):
            os.chmod(d, 0o755)
    for p in glob.glob(os.path.join(STIMMEN, "*")):
        if os.path.isfile(p) and not os.path.islink(p):
            os.chmod(p, 0o644)


def init(locale=""):
    try:
        _rechte_reparieren()
    except OSError:
        pass
    return {"version": VERSION}


def liste():
    stimmen = []
    standard = {}
    for s in katalog():
        if s["sprache"] not in standard:
            standard[s["sprache"]] = _standard(s["sprache"])
        ort = _wo(s["datei"])
        stimmen.append(dict(s, installiert=bool(ort), ort=ort,
                            standard=bool(ort) and standard[s["sprache"]] == s["datei"],
                            laedt=s["name"] in _laeufe))
    return {"stimmen": stimmen, "dienst": dienst(), "frei": freier_platz_mb()}


def _eintrag(name):
    for s in katalog():
        if s["name"] == name:
            return s
    return None


# ---------------------------------------------------------------- Laden
def laden(name):
    s = _eintrag(name)
    if not s or name in _laeufe:
        return False
    stop = threading.Event()
    _laeufe[name] = stop
    threading.Thread(target=_lade, args=(s, stop), daemon=True).start()
    return True


def abbrechen(name):
    if name in _laeufe:
        _laeufe[name].set()


def _hole(url, ziel, stop, fortschritt):
    req = urllib.request.Request(url, headers={"User-Agent": "piper-ansage/" + VERSION})
    with urllib.request.urlopen(req, timeout=30) as antwort, open(ziel, "wb") as f:
        gesamt = int(antwort.headers.get("Content-Length") or 0)
        geholt, zuletzt = 0, 0.0
        while True:
            if stop.is_set():
                raise InterruptedError()
            block = antwort.read(256 * 1024)
            if not block:
                break
            f.write(block)
            geholt += len(block)
            if fortschritt and gesamt and time.time() - zuletzt > 0.3:
                zuletzt = time.time()
                fortschritt(geholt / gesamt)
    if gesamt and geholt != gesamt:
        raise OSError("unvollständig (%d von %d Bytes)" % (geholt, gesamt))


def _lade(s, stop):
    name, datei = s["name"], s["datei"]
    basis = "%s/%s/%s" % (BASIS, s["pfad"], datei)
    ziel = os.path.join(STIMMEN, datei)
    fehler = ""
    try:
        os.makedirs(STIMMEN, exist_ok=True)
        _hole(basis + ".onnx.json", ziel + ".onnx.json.tmp", stop, None)
        _hole(basis + ".onnx", ziel + ".onnx.tmp", stop,
              lambda a: pyotherside.send("fortschritt", name, a))
        os.replace(ziel + ".onnx.tmp", ziel + ".onnx")
        os.replace(ziel + ".onnx.json.tmp", ziel + ".onnx.json")
        # erste Stimme ihrer Sprache wird Standard (wie piper-stimme laden)
        if not _standard(s["sprache"]):
            _setze_standard(os.path.join(STIMMEN, datei + ".onnx"), s["sprache"])
    except InterruptedError:
        fehler = "abgebrochen"
    except Exception as e:              # Netz, Platte voll …: Meldung an die Oberfläche
        fehler = str(e) or e.__class__.__name__
    finally:
        if fehler:
            for endung in (".onnx.tmp", ".onnx.json.tmp"):
                try:
                    os.remove(ziel + endung)
                except OSError:
                    pass
        _laeufe.pop(name, None)
    pyotherside.send("fertig", name, not fehler, fehler)


# ---------------------------------------------------------------- Standard, löschen
def _setze_standard(onnx, sprache):
    os.makedirs(STIMMEN, exist_ok=True)
    link = os.path.join(STIMMEN, sprache + ".onnx")
    tmp = link + ".neu"
    try:
        os.remove(tmp)
    except OSError:
        pass
    os.symlink(onnx, tmp)
    os.replace(tmp, link)


def standard(name):
    s = _eintrag(name)
    if not s:
        return False
    for d in (STIMMEN, ALT):
        onnx = os.path.join(d, s["datei"] + ".onnx")
        if os.path.isfile(onnx):
            _setze_standard(onnx, s["sprache"])
            return True
    return False


def loeschen(name):
    """Nur Stimmen im eigenen Ordner. War sie Standard, wird eine andere
    installierte Stimme derselben Sprache Standard (sonst keine)."""
    s = _eintrag(name)
    if not s or _wo(s["datei"]) != "eigen":
        return False
    war_standard = _standard(s["sprache"]) == s["datei"]
    for endung in (".onnx", ".onnx.json"):
        try:
            os.remove(os.path.join(STIMMEN, s["datei"] + endung))
        except OSError:
            pass
    link = os.path.join(STIMMEN, s["sprache"] + ".onnx")
    if os.path.islink(link) and not os.path.exists(link):
        os.remove(link)                 # zeigte auf die gelöschte Datei
    if war_standard and not _standard(s["sprache"]):
        for andere in katalog():
            if andere["sprache"] == s["sprache"] and _wo(andere["datei"]):
                standard(andere["name"])
                break
    return True


# ---------------------------------------------------------------- Probe
def probe(name):
    s = _eintrag(name)
    if not s:
        return False
    threading.Thread(target=_probe_lauf, args=(s,), daemon=True).start()
    return True


def probe_stopp():
    p = _probe[0]
    if p and p.poll() is None:
        p.terminate()


def _probe_lauf(s):
    probe_stopp()
    tag, text = PROBE.get(s["sprache"], PROBE["en"])
    titel = s["name"].split("-")[0].capitalize()
    wav = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "piper-stimmen-probe.wav")
    env = dict(os.environ, PIPER_STIMME=s["name"])
    pyotherside.send("probe", s["name"], "rechnet", "")
    try:
        subprocess.run([PICO, "-w", wav, "-l", tag, "--", text % titel], env=env, timeout=60,
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pyotherside.send("probe", s["name"], "spielt", "")
        p = subprocess.Popen(["paplay", wav], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _probe[0] = p
        p.wait()
        pyotherside.send("probe", s["name"], "", "")
    except (OSError, subprocess.SubprocessError) as e:
        pyotherside.send("probe", s["name"], "", str(e))


# ---------------------------------------------------------------- Briefkasten-Dienst
def _systemctl(*args):
    try:
        r = subprocess.run(["systemctl", "--user"] + list(args), timeout=10,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return r.returncode, r.stdout.decode("utf-8", "replace").strip()
    except (OSError, subprocess.SubprocessError):
        return -1, ""


def dienst():
    """{aktiv, apps: [{name, bereit}]} – welche Apps einen Briefkasten haben"""
    code, _ = _systemctl("is-active", "--quiet", DIENST)
    share = os.path.join(HOME, ".local", "share")
    apps = []
    for box in sorted(glob.glob(os.path.join(share, "*", "*", "piper-ansage")) +
                      glob.glob(os.path.join(share, "*", "piper-ansage"))):
        if not os.path.isdir(box):
            continue
        info = os.path.join(box, "dienst.json")
        try:
            frisch = time.time() - os.path.getmtime(info) < 180
        except OSError:
            frisch = False
        apps.append({"name": os.path.basename(os.path.dirname(box)), "bereit": frisch})
    return {"aktiv": code == 0, "apps": apps}


def dienst_starten():
    _systemctl("enable", DIENST)
    code, _ = _systemctl("restart", DIENST)
    time.sleep(1.5)                     # Dienst Zeit geben, die Briefkästen zu finden
    return dienst()


def freier_platz_mb():
    try:
        os.makedirs(STIMMEN, exist_ok=True)
        st = os.statvfs(STIMMEN)
        return int(st.f_bavail * st.f_frsize / 1024 / 1024)
    except OSError:
        return -1


# Einfacher Test am PC: python3 qml/py/stimmen.py
if __name__ == "__main__":
    print(json.dumps(liste(), indent=1, ensure_ascii=False)[:1500])
