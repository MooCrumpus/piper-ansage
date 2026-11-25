#!/bin/sh
# build.sh – baut piper-ansage als aarch64-RPM (ohne SDK, mit rpmbuild).
# Ergebnis: rpmbuild/RPMS/aarch64/piper-ansage-<version>-1.aarch64.rpm
# Braucht rpmbuild (Ubuntu: sudo apt install rpm).
# Teil von piper-ansage, © 2026 PinkChickPower, GPLv3 oder neuer.
set -e
cd "$(dirname "$0")"
rpmbuild --target aarch64 \
    --define "_sourcedir $PWD" \
    --define "_topdir $PWD/rpmbuild" \
    --define "_rpmformat 4" \
    -bb rpm/piper-ansage.spec
ls -l rpmbuild/RPMS/aarch64/
