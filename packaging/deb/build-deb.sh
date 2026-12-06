#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
NAME="apostrophium"
VERSION="3.5"
REVISION="4"
ARCH="all"
APP_ID="io.github.dennisguim.Apostrophium"
DIST_DIR="$ROOT_DIR/dist"
DEB_NAME="${NAME}_${VERSION}-${REVISION}_${ARCH}.deb"

build_inside_debian_env() {
    local workdir
    workdir="$(mktemp -d)"
    trap 'rm -rf "$workdir"' RETURN

    local builddir="$workdir/build"
    local stage="$workdir/stage"
    local pkgroot="$workdir/pkg"

    meson setup "$builddir" "$ROOT_DIR" --prefix=/usr -Dprofile=apostrophium
    meson compile -C "$builddir"
    DESTDIR="$stage" meson install -C "$builddir"

    ln -s apostrophe "$stage/usr/bin/apostrophium"

    python3 - <<PY
from pathlib import Path
desktop_path = Path("$stage/usr/share/applications/${APP_ID}.desktop")
lines = desktop_path.read_text(encoding="utf-8").splitlines()
out = []
in_main = False
for line in lines:
    if line.startswith("["):
        in_main = (line.strip() == "[Desktop Entry]")
        out.append(line)
        continue
    if in_main and (line.startswith("Name=") or line.startswith("Name[")):
        if line.startswith("Name="):
            out.append("Name=Apostrophium")
        continue
    if line.startswith("Exec=apostrophe"):
        out.append(line.replace("Exec=apostrophe", "Exec=apostrophium", 1))
        continue
    if in_main and line.startswith("Keywords"):
        k, v = line.split("=", 1)
        if "apostrophium;" not in v.lower():
            v = "apostrophium;" + v
        out.append(f"{k}={v}")
        continue
    out.append(line)
desktop_path.write_text("\n".join(out) + "\n", encoding="utf-8")
PY

    desktop-file-validate "$stage/usr/share/applications/${APP_ID}.desktop"

    mkdir -p "$pkgroot/DEBIAN"
    cp -a "$stage"/. "$pkgroot"/

    local installed_size
    installed_size="$(du -sk "$pkgroot" | cut -f1)"

    cat > "$pkgroot/DEBIAN/control" <<EOF
Package: ${NAME}
Version: ${VERSION}-${REVISION}
Section: editors
Priority: optional
Architecture: ${ARCH}
Maintainer: Dennis <dennis@localhost>
Installed-Size: ${installed_size}
Depends: python3 (>= 3.8), python3-gi, python3-markdown-it, python3-mdit-py-plugins, python3-pygments, python3-regex, python3-chardet, python3-enchant, gir1.2-gtk-4.0, gir1.2-adw-1, gir1.2-gtksource-5, gir1.2-spelling-1, libspelling-1-1 | libspelling-1-2, gir1.2-webkit-6.0, hicolor-icon-theme
Recommends: python3-pypandoc, pandoc
Homepage: https://github.com/dennisguim/Apostrophium
Description: Lightweight Markdown editor based on Apostrophe
 Apostrophium is a fork of GNOME Apostrophe optimized for lower latency
 and lighter live Markdown preview rendering using an in-memory markdown-it
 pipeline instead of spawning Pandoc on every preview refresh. Pandoc remains
 optional for advanced export formats.
EOF

    cat > "$pkgroot/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = "configure" ]; then
    if command -v glib-compile-schemas >/dev/null 2>&1; then
        glib-compile-schemas /usr/share/glib-2.0/schemas || true
    fi
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database -q /usr/share/applications || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -qtf /usr/share/icons/hicolor || true
    fi
fi
EOF
    chmod 0755 "$pkgroot/DEBIAN/postinst"

    cat > "$pkgroot/DEBIAN/postrm" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = "remove" ] || [ "$1" = "purge" ]; then
    if command -v glib-compile-schemas >/dev/null 2>&1; then
        glib-compile-schemas /usr/share/glib-2.0/schemas || true
    fi
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database -q /usr/share/applications || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -qtf /usr/share/icons/hicolor || true
    fi
fi
EOF
    chmod 0755 "$pkgroot/DEBIAN/postrm"

    mkdir -p "$DIST_DIR"
    dpkg-deb --root-owner-group --build "$pkgroot" "$DIST_DIR/$DEB_NAME"
}

if command -v dpkg-deb >/dev/null 2>&1 && command -v meson >/dev/null 2>&1 && [ -f /etc/debian_version ]; then
    build_inside_debian_env
    exit 0
fi

if ! command -v podman >/dev/null 2>&1; then
    echo "Erro: dpkg-deb (Debian/Ubuntu) ou podman nao encontrado para gerar o .deb."
    exit 1
fi

mkdir -p "$DIST_DIR"
podman run --rm \
    -v "$ROOT_DIR:/work:Z" \
    -w /work \
    docker.io/library/ubuntu:24.04 \
    bash -lc '
        set -euo pipefail
        export DEBIAN_FRONTEND=noninteractive
        apt-get update -qq
        apt-get install -y -qq --no-install-recommends \
            meson ninja-build gettext desktop-file-utils \
            libglib2.0-dev libgtk-4-dev libadwaita-1-dev \
            gobject-introspection libgirepository1.0-dev \
            python3 python3-dev dpkg-dev
        /work/packaging/deb/build-deb.sh
    '

echo ""
echo "DEB gerado com sucesso em $DIST_DIR/$DEB_NAME"
echo "Para instalar no Ubuntu/Debian:"
echo "  sudo apt install $DIST_DIR/$DEB_NAME"
