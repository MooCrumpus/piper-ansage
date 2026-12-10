# piper-ansage – Piper voices for Sailfish OS

Natural-sounding, fully offline speech for Sailfish OS, based on
[Piper](https://github.com/rhasspy/piper).

- **`pico2wave` replacement:** `/usr/bin/pico2wave` keeps the PicoTTS command line
  but speaks with Piper. Pure Maps picks it up automatically.
- **App “Piper Voices”:** download voices, choose the default voice per language,
  play samples, and check the announcement service.
- **Announcement service (`piper-briefkasten`):** apps from the Jolla Store run in the
  Sailjail sandbox and cannot start `pico2wave`. They can still get announcements:
  they drop a text file into their *own* data folder, and the service (running outside
  the sandbox) puts a WAV file next to it. Used by TransitHop and VoltHop.

Voices: German (Thorsten, Kerstin, Ramona, Eva, Karlsson, Pavoque), English (Alan,
Jenny, British), French (Siwis, Tom), Spanish (Davefx). Without a matching voice,
the bundled eSpeak NG speaks.

Developed with the help of AI tools (Claude by Anthropic); tested by the author on a
Jolla phone running Sailfish OS 5.

## Installation

Not available in the Jolla Store (it installs into `/usr/bin`, runs without a
sandbox and adds a user service). Download the RPM from the
[releases page](https://github.com/MooCrumpus/piper-ansage/releases), then on
the phone (developer mode, terminal):

```sh
devel-su pkcon -y install-local piper-ansage-1.2.2-1.aarch64.rpm
```

PicoTTS (package `picotts`) is replaced automatically, because both own
`/usr/bin/pico2wave`. Then open **Piper Voices**, tap a voice to download it
(about 20–115 MB each), and tap it again to hear a sample.

Voices are stored in `~/.local/share/piper-ansage/stimmen/` and stay there when
the package is removed. Voices downloaded with version 1.1.0 or older (in
`/usr/share/piper-ansage/stimmen/`) are still used.

## Command line

```sh
piper-stimme liste             # list voices (* = default, + = installed)
piper-stimme laden kerstin     # download
piper-stimme nimm kerstin      # make it the default for its language
piper-stimme weg kerstin       # delete
piper-stimme test kerstin      # speak a sample
pico2wave -w out.wav -l de-DE [-s kerstin] "Text"
```

Run as the normal user (`defaultuser`), not as root.

## For app developers: announcements from the sandbox

Your app needs no extra Sailjail permission. Copy
[`client/piperpost.py`](client/piperpost.py) (also installed under
`/usr/share/piper-ansage/client/`, usable under GPL-3.0-or-later or MIT) into your
app and call it from PyOtherSide:

```python
import piperpost
data = "/home/defaultuser/.local/share/org.example/harbour-example"   # StandardPaths.data
if piperpost.bereit(data):                        # service running?
    wav = piperpost.sprich(data, "Turn left now.", "en-GB", stimme="jenny", ident="say-1")
    # play wav with QtMultimedia
```

The protocol, if you want to implement it yourself:

1. The app creates the folder `<data folder>/piper-ansage/`.
2. The service scans `~/.local/share/*/*/piper-ansage` (and `~/.local/share/*/piper-ansage`)
   every 10 seconds, watches each folder with inotify and writes `dienst.json`
   (`version`, `zeit`, `sprachen`) every minute. A `dienst.json` older than three
   minutes means: service not running.
3. The app writes `<id>.anfrage` atomically (write a temporary file, then rename it).
   `<id>`: letters, digits, `-` and `_`, at most 64 characters. Content (JSON):
   `{"text": "…", "sprache": "de-DE", "stimme": "kerstin"}` (`stimme` is optional).
4. The service deletes the request and writes `<id>.wav`, or `<id>.fehler` with a
   short error message. Results older than one day are cleaned up.

The text is passed to Piper as a single argument and never run through a shell.

## Building

Needs `rpmbuild` (Ubuntu: `sudo apt install rpm`) and, for translations, `lrelease`
(`sudo apt install qttools5-dev-tools`):

```sh
python3 tools/make_ts.py       # translations/*.ts and *.qm from translations/src/*.txt
python3 tests/test_briefkasten.py
sh build.sh                    # -> rpmbuild/RPMS/aarch64/piper-ansage-<version>-1.aarch64.rpm
```

`tools/make_icon.py` redraws the app icon (needs Pillow).

## Feedback

Bug reports and ideas: [issues](https://github.com/MooCrumpus/piper-ansage/issues).

## Licences

- Scripts, app, service and catalogue: © 2026 MooCrumpus, GPL-3.0-or-later (`LICENSE`).
  `client/piperpost.py` may also be used under the MIT licence.
- Piper 2023.11.14-2 (`piper/`, linux_aarch64 release, unmodified): MIT –
  https://github.com/rhasspy/piper
- Contained in it: espeak-ng (GPL-3.0-or-later), piper-phonemize (MIT),
  ONNX Runtime 1.14.1 (MIT).
- Voices are not part of the package. They are downloaded from
  https://huggingface.co/rhasspy/piper-voices; each voice has its own licence
  (see its model card; Thorsten: CC0).

## Deutsch (kurz)

piper-ansage ersetzt `pico2wave` durch Piper, bringt die App **Piper-Stimmen**
(Stimmen laden, Standard je Sprache, Probe anhören) und den **Ansagen-Dienst**, über
den Store-Apps in der Sandbox (TransitHop, VoltHop) sprechen können. Installation:
`devel-su pkcon -y install-local piper-ansage-1.2.2-1.aarch64.rpm`, dann die App
öffnen und eine Stimme antippen. Die App spricht Deutsch, Englisch, Französisch und
Spanisch, je nach Telefonsprache.

### Neu in 1.2.2

- Autorenname jetzt MooCrumpus (wie das GitHub-Konto), sonst unverändert.

### Neu in 1.2.1

- App setzt Rechte fest auf 755/644 und repariert die von 1.2.0 angelegten Stimmen (die waren für alle beschreibbar).

### Neu in 1.2.0

- App „Piper-Stimmen“ mit Download, Standardwahl, Probe und Dienststatus.
- Ansagen-Dienst `piper-briefkasten` für Apps in der Sailjail-Sandbox.
- Stimmen im Home-Ordner: Laden ohne root. Französische und spanische Stimmen.
- PicoTTS wird beim Installieren ersetzt (Obsoletes).
