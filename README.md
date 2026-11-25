# piper-ansage – Piper-Stimmen für Pure Maps, TravelHop & Co. (Sailfish OS)

Ersetzt `/usr/bin/pico2wave` durch ein Skript mit derselben Aufrufform, das
mit Piper spricht. Pure Maps hält es für PicoTTS und nutzt es automatisch.

- Piper 2023.11.14-2 (linux_aarch64, unverändert): https://github.com/rhasspy/piper – MIT-Lizenz
- darin enthalten: espeak-ng (GPLv3), piper-phonemize (MIT), ONNX Runtime 1.14.1 (MIT)
- Stimmen: https://huggingface.co/rhasspy/piper-voices (Lizenz je Stimme, Thorsten: CC0)
- Skripte `pico2wave`, `piper-stimme`, `katalog.txt`: © 2026 PinkChickPower, GPLv3 oder neuer

Stimmen (Deutsch und Englisch) stehen in `katalog.txt`. Laden als root:
`piper-stimme laden kerstin` (bzw. thorsten, jenny, alan …). Die erste
Stimme einer Sprache wird deren Standard, ändern mit `piper-stimme nimm`.
Apps wählen eine bestimmte Stimme mit `pico2wave -s <name>` oder der
Umgebungsvariablen `PIPER_STIMME`; ist sie nicht installiert, spricht die
Standardstimme der Sprache, sonst eSpeak NG.

Vor der Installation PicoTTS entfernen (es besitzt `/usr/bin/pico2wave`).
Stimmen liegen unter `/usr/share/piper-ansage/stimmen/` und bleiben beim
Deinstallieren liegen.

Neu in 1.1.0: englische Stimmen (Alan, Jenny), Stimmwahl je Aufruf,
gemeinsamer Katalog, Standard je Sprache.
