Name:       piper-ansage
Summary:    Neuronale Stimmen (Piper) als pico2wave-Ersatz
Version:    1.1.0
Release:    1
License:    GPLv3+ and MIT
URL:        https://github.com/rhasspy/piper
AutoReqProv: no
Requires:   curl
%define __strip /bin/true
%define _build_id_links none
%define debug_package %{nil}
%define __brp_strip /bin/true
%define __brp_strip_static_archive /bin/true
%define __brp_strip_comment_note /bin/true

# Bau im Projektordner (siehe build.sh):
#   rpmbuild --target aarch64 --define "_sourcedir $PWD" --define "_topdir $PWD/rpmbuild" -bb rpm/piper-ansage.spec
# Die Quelldateien liegen direkt im Projektordner, deshalb kein Source0 und kein prep-Abschnitt.
# Piper wird unverändert mitgeliefert und nicht gestrippt (siehe Defines oben).

%description
Ersetzt /usr/bin/pico2wave durch Piper mit deutschen und englischen Stimmen
(Thorsten, Kerstin, Alan, Jenny …). Für Pure Maps, TransitHop, VoltHop und andere Apps.

%install
rm -rf %{buildroot}
# Skripte mit der Aufrufform von PicoTTS
install -d %{buildroot}%{_bindir}
install -m 755 %{_sourcedir}/bin/pico2wave   %{buildroot}%{_bindir}/pico2wave
install -m 755 %{_sourcedir}/bin/piper-stimme %{buildroot}%{_bindir}/piper-stimme
# Programmordner: Beschreibung, Stimmenkatalog, Piper-Release
install -d %{buildroot}%{_datadir}/%{name}
install -m 644 %{_sourcedir}/README.md   %{buildroot}%{_datadir}/%{name}/README.md
install -m 644 %{_sourcedir}/katalog.txt %{buildroot}%{_datadir}/%{name}/katalog.txt
# cp -a erhält die Symlinks der Bibliotheken und die Rechte
cp -a %{_sourcedir}/piper %{buildroot}%{_datadir}/%{name}/piper
# Leere Ordner aus dem Piper-Release (Git speichert keine leeren Ordner)
install -d %{buildroot}%{_datadir}/%{name}/piper/pkgconfig
# Stimmen lädt piper-stimme zur Laufzeit hierher; sie gehören nicht zum Paket
# und bleiben beim Deinstallieren liegen.
install -d %{buildroot}%{_datadir}/%{name}/stimmen

%files
%defattr(-,root,root,-)
%{_bindir}/pico2wave
%{_bindir}/piper-stimme
%dir %{_datadir}/%{name}
%{_datadir}/%{name}/README.md
%{_datadir}/%{name}/katalog.txt
%{_datadir}/%{name}/piper
%dir %{_datadir}/%{name}/stimmen
