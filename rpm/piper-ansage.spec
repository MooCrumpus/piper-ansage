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
# Payload mit gzip wie beim Original (Ubuntu-rpm 6 nimmt sonst zstd, das kann das Telefon evtl. nicht)
%define _binary_payload w9.gzdio
# Paketformat 4 wie beim Original (rpm 6 baut sonst Format 6, das rpm auf dem Telefon ist älter)
%define _rpmformat 4

# Bau im Projektordner (siehe build.sh):
#   rpmbuild --target aarch64 --define "_sourcedir $PWD" --define "_topdir $PWD/rpmbuild" -bb rpm/piper-ansage.spec
# Die Quelldateien liegen direkt im Projektordner, deshalb kein Source0 und kein prep-Abschnitt.
# Piper wird unverändert mitgeliefert und nicht gestrippt (siehe Defines oben).

%description
Ersetzt /usr/bin/pico2wave durch Piper mit deutschen und englischen Stimmen
(Thorsten, Kerstin, Alan, Jenny …). Für Pure Maps, VoltHop, TransitHop und andere Apps.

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
%defattr(-,root,root,755)
%{_bindir}/pico2wave
%{_bindir}/piper-stimme
%dir %{_datadir}/%{name}
%{_datadir}/%{name}/README.md
%{_datadir}/%{name}/katalog.txt
%{_datadir}/%{name}/piper
%dir %{_datadir}/%{name}/stimmen
