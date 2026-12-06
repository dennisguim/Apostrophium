# Apostrophium

A lightweight fork of [Apostrophe](https://gitlab.gnome.org/World/apostrophe), focused on making the Markdown preview faster and less heavy.

## Why this fork exists

Apostrophe is one of the nicest distraction-free Markdown editors on GNOME, but it can feel sluggish in everyday use, especially when switching to or updating the rendered preview.

The main bottleneck is that the original app spawns an external `pandoc` process every time the preview refreshes, and injects MathJax unconditionally even on plain documents. On top of running inside a Flatpak sandbox, that adds noticeable lag while writing.

Apostrophium keeps the original GTK4 / Libadwaita interface and WebKit preview styling, while replacing the live preview backend with an in-memory parser.

## What changed

- **Fast in-memory preview**: Uses `markdown-it-py` (with `mdit-py-plugins` for tables, task lists, footnotes, definition lists, and math, plus optional `pygments` syntax highlighting) instead of spawning `pandoc` on every preview update.
- **On-demand MathJax**: MathJax is only added to the preview HTML when the document actually contains math blocks.
- **Optional Pandoc**: Pandoc is no longer required at startup or for previewing and copying HTML. It is only used if you export to formats like PDF or DOCX.
- **Native Fedora RPM and Debian/Ubuntu DEB packaging**: Includes RPM and DEB build scripts under `packaging/` with its own application ID (`io.github.dennisguim.Apostrophium`) so it can be installed alongside the Flatpak version without conflicts.
- **Fallback option**: If you ever want the original Pandoc preview behavior, run the app with `APOSTROPHE_PREVIEW_ENGINE=pandoc`.

## Building and installing as an RPM (Fedora)

Install the build dependencies:

```bash
sudo dnf install rpm-build meson ninja-build gcc gettext desktop-file-utils appstream glib2-devel gtk4-devel libadwaita-devel gobject-introspection-devel python3-devel
```

Build the RPM:

```bash
./packaging/rpm/build-rpm.sh
```

Install the generated package from `dist/`:

```bash
sudo dnf install ./dist/apostrophium-*.noarch.rpm
```

To install without optional export dependencies (`pandoc-cli` / TeXLive), pass `--setopt=install_weak_deps=False`:

```bash
sudo dnf install --setopt=install_weak_deps=False ./dist/apostrophium-*.noarch.rpm
```

## Building and installing as a DEB (Ubuntu 24.04+ / Debian)

You can build the `.deb` package directly on Debian/Ubuntu, or from Fedora using Podman:

```bash
./packaging/deb/build-deb.sh
```

Install the generated package from `dist/`:

```bash
sudo apt install ./dist/apostrophium_*.deb
```

To install without optional export dependencies (`pandoc`), pass `--no-install-recommends`:

```bash
sudo apt install --no-install-recommends ./dist/apostrophium_*.deb
```

## Credits

All credit for the original application, design, and codebase goes to the [Apostrophe](https://gitlab.gnome.org/World/apostrophe) project, originally created by Wolf Vollprecht and maintained by Manuel Genoves and contributors.

Licensed under the GNU General Public License v3.0 (GPL-3.0-or-later). See [LICENSE](LICENSE) for details.
