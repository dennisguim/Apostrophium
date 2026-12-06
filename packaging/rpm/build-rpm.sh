#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SPEC_FILE="$ROOT_DIR/packaging/rpm/apostrophium.spec"
NAME="apostrophium"
VERSION="3.5"
TOPDIR="$(mktemp -d)"
DIST_DIR="$ROOT_DIR/dist"

cleanup() {
    rm -rf "$TOPDIR"
}
trap cleanup EXIT

MISSING_PKGS=()
for cmd_pkg in "rpmbuild:rpm-build" "meson:meson" "ninja:ninja-build" "msgfmt:gettext" "desktop-file-validate:desktop-file-utils" "appstreamcli:appstream" "gcc:gcc"; do
    cmd="${cmd_pkg%%:*}"
    pkg="${cmd_pkg##*:}"
    if ! command -v "$cmd" >/dev/null 2>&1; then
        MISSING_PKGS+=("$pkg")
    fi
done

for devel_pkg in glib2-devel gtk4-devel libadwaita-devel gobject-introspection-devel python3-devel; do
    if ! rpm -q "$devel_pkg" >/dev/null 2>&1; then
        MISSING_PKGS+=("$devel_pkg")
    fi
done

if [ "${#MISSING_PKGS[@]}" -gt 0 ]; then
    echo "Faltam pacotes de build para gerar o RPM. Instale com:"
    echo "  sudo dnf install ${MISSING_PKGS[*]}"
    exit 1
fi

mkdir -p "$TOPDIR"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS} "$DIST_DIR"

TAR_STAGE="$TOPDIR/${NAME}-${VERSION}"
mkdir -p "$TAR_STAGE"
tar -C "$ROOT_DIR" \
    --exclude=".git" \
    --exclude="dist" \
    --exclude="build" \
    --exclude="_build" \
    --exclude="builddir" \
    --exclude="__pycache__" \
    --exclude="*.pyc" \
    -cf - . | tar -C "$TAR_STAGE" -xf -

tar -C "$TOPDIR" -czf "$TOPDIR/SOURCES/${NAME}-${VERSION}.tar.gz" "${NAME}-${VERSION}"
cp "$SPEC_FILE" "$TOPDIR/SPECS/${NAME}.spec"

rpmbuild --define "_topdir $TOPDIR" -ba "$TOPDIR/SPECS/${NAME}.spec"

cp -v "$TOPDIR"/RPMS/noarch/*.rpm "$DIST_DIR/"
cp -v "$TOPDIR"/SRPMS/*.rpm "$DIST_DIR/"

echo ""
echo "RPM gerado com sucesso em $DIST_DIR/"
echo "Para instalar:"
echo "  sudo dnf install $DIST_DIR/${NAME}-${VERSION}-*.noarch.rpm"
