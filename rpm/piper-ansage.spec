Name:       piper-ansage
Summary:    Piper-Stimmen als pico2wave-Ersatz, mit App und Ansagen-Dienst
Version:    1.2.1
Release:    1
License:    GPLv3+ and MIT
URL:        https://github.com/MooCrumpus/piper-ansage
AutoReqProv: no
Requires:   curl
Requires:   python3-base
Requires:   pulseaudio
Requires:   sailfishsilica-qt5
Requires:   libsailfishapp-launcher
Requires:   pyotherside-qml-plugin-python3-qt5
# PicoTTS besitzt ebenfalls /usr/bin/pico2wave und wird beim Installieren ersetzt
Obsoletes:  picotts < 99
# systemd-Benutzerdienste (Makro fehlt bei manchen rpmbuild-Fassungen)
%{!?_userunitdir:%define _userunitdir /usr/lib/systemd/user}
%define __strip /bin/true
%define _build_id_links none
%define debug_package %{nil}
%define __brp_strip /bin/true
%define __brp_strip_static_archive /bin/true
%define __brp_strip_comment_note /bin/true
# Payload mit gzip wie beim Original (Ubuntu-rpm 6 nimmt sonst zstd, das kann das Telefon evtl. nicht)
%define _binary_payload w9.gzdio
# Paketformat 4 wie beim Original (rpm 6 baut sonst Format 6, das rpm auf dem Telefon ist älter)
%define _rpmformat 4

# Bau im Projektordner (siehe build.sh):
#   rpmbuild --target aarch64 --define "_sourcedir $PWD" --define "_topdir $PWD/rpmbuild" -bb rpm/piper-ansage.spec
# Die Quelldateien liegen direkt im Projektordner, deshalb kein Source0 und kein prep-Abschnitt.
# Piper wird unverändert mitgeliefert und nicht gestrippt (siehe Defines oben).
# Kein Store-Paket: Dateien in /usr/bin, App ohne Sandbox, Benutzerdienst.

%description
Ersetzt /usr/bin/pico2wave durch Piper mit natürlich klingenden Stimmen
(Deutsch, Englisch, Französisch, Spanisch), ganz ohne Internet.
Pure Maps nutzt es von selbst. Die App „Piper-Stimmen“ lädt Stimmen,
wählt die Standardstimme je Sprache und spielt Proben ab.
Der Dienst piper-briefkasten spricht Ansagen für Apps in der Sandbox
(TransitHop, VoltHop): Sie legen Texte in ihrem eigenen Datenordner ab.

%install
rm -rf %{buildroot}
# Skripte mit der Aufrufform von PicoTTS
install -d %{buildroot}%{_bindir}
install -m 755 %{_sourcedir}/bin/pico2wave   %{buildroot}%{_bindir}/pico2wave
install -m 755 %{_sourcedir}/bin/piper-stimme %{buildroot}%{_bindir}/piper-stimme
# Programmordner: Beschreibung, Stimmenkatalog, Dienst, Vorlage für Apps, Piper-Release
install -d %{buildroot}%{_datadir}/%{name}
install -m 644 %{_sourcedir}/README.md      %{buildroot}%{_datadir}/%{name}/README.md
install -m 644 %{_sourcedir}/LICENSE        %{buildroot}%{_datadir}/%{name}/LICENSE
install -m 644 %{_sourcedir}/katalog.txt    %{buildroot}%{_datadir}/%{name}/katalog.txt
install -m 644 %{_sourcedir}/briefkasten.py %{buildroot}%{_datadir}/%{name}/briefkasten.py
install -d %{buildroot}%{_datadir}/%{name}/client
install -m 644 %{_sourcedir}/client/piperpost.py %{buildroot}%{_datadir}/%{name}/client/piperpost.py
# cp -a erhält die Symlinks der Bibliotheken und die Rechte
cp -a %{_sourcedir}/piper %{buildroot}%{_datadir}/%{name}/piper
# Leere Ordner aus dem Piper-Release (Git speichert keine leeren Ordner)
install -d %{buildroot}%{_datadir}/%{name}/piper/pkgconfig
# Alter gemeinsamer Stimmenordner (bis 1.1.0); wird weiter gelesen, neue Stimmen
# landen in ~/.local/share/piper-ansage/stimmen. Inhalt gehört nicht zum Paket.
install -d %{buildroot}%{_datadir}/%{name}/stimmen

# App „Piper-Stimmen“ (sailfish-qml erwartet qml/piper-ansage.qml)
cp -r %{_sourcedir}/qml %{buildroot}%{_datadir}/%{name}/qml
find %{buildroot}%{_datadir}/%{name}/qml -name __pycache__ -prune -exec rm -rf {} \;
install -d %{buildroot}%{_datadir}/%{name}/translations
install -m 644 %{_sourcedir}/translations/*.qm %{buildroot}%{_datadir}/%{name}/translations/
install -d %{buildroot}%{_datadir}/applications
install -m 644 %{_sourcedir}/piper-ansage.desktop %{buildroot}%{_datadir}/applications/piper-ansage.desktop
for s in 86 108 128 172; do
    install -d %{buildroot}%{_datadir}/icons/hicolor/${s}x${s}/apps
    install -m 644 %{_sourcedir}/icons/${s}x${s}/piper-ansage.png \
        %{buildroot}%{_datadir}/icons/hicolor/${s}x${s}/apps/piper-ansage.png
done

# Benutzerdienst piper-briefkasten, startet mit der Sitzung
install -d %{buildroot}%{_userunitdir}/post-user-session.target.wants
install -m 644 %{_sourcedir}/systemd/piper-briefkasten.service %{buildroot}%{_userunitdir}/
ln -s ../piper-briefkasten.service \
    %{buildroot}%{_userunitdir}/post-user-session.target.wants/piper-briefkasten.service

%post
# Dienst in der laufenden Sitzung (neu) starten; systemctl-user findet den angemeldeten Benutzer
systemctl-user daemon-reload >/dev/null 2>&1 || :
systemctl-user restart piper-briefkasten.service >/dev/null 2>&1 || :

%preun
if [ "$1" = 0 ]; then
    systemctl-user stop piper-briefkasten.service >/dev/null 2>&1 || :
fi

%postun
systemctl-user daemon-reload >/dev/null 2>&1 || :

%files
%defattr(-,root,root,755)
%{_bindir}/pico2wave
%{_bindir}/piper-stimme
%dir %{_datadir}/%{name}
%{_datadir}/%{name}/README.md
%{_datadir}/%{name}/LICENSE
%{_datadir}/%{name}/katalog.txt
%{_datadir}/%{name}/briefkasten.py
%{_datadir}/%{name}/client
%{_datadir}/%{name}/piper
%dir %{_datadir}/%{name}/stimmen
%{_datadir}/%{name}/qml
%{_datadir}/%{name}/translations
%{_datadir}/applications/piper-ansage.desktop
%{_datadir}/icons/hicolor/*/apps/piper-ansage.png
%{_userunitdir}/piper-briefkasten.service
%{_userunitdir}/post-user-session.target.wants/piper-briefkasten.service
