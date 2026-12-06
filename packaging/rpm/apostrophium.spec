%global app_id io.github.dennisguim.Apostrophium
%global schema_id org.gnome.gitlab.somas.Apostrophe

Name:           apostrophium
Version:        3.5
Release:        5%{?dist}
Summary:        Lightweight Markdown editor based on Apostrophe with fast in-memory preview
License:        GPL-3.0-or-later
URL:            https://github.com/dennisguim/Apostrophium
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch

BuildRequires:  meson >= 0.53.0
BuildRequires:  ninja-build
BuildRequires:  gcc
BuildRequires:  gettext
BuildRequires:  desktop-file-utils
BuildRequires:  appstream
BuildRequires:  glib2-devel
BuildRequires:  gtk4-devel >= 4.0.0
BuildRequires:  libadwaita-devel
BuildRequires:  gobject-introspection-devel
BuildRequires:  python3-devel >= 3.8

Requires:       python3 >= 3.8
Requires:       python3-gobject
Requires:       python3-markdown-it-py
Requires:       python3-mdit-py-plugins
Requires:       python3-pygments
Requires:       python3-regex
Requires:       python3-chardet
Requires:       python3-enchant
Requires:       gtk4 >= 4.0.0
Requires:       libadwaita
Requires:       gtksourceview5
Requires:       libspelling
Requires:       webkitgtk6.0
Requires:       hicolor-icon-theme

Recommends:     python3-pypandoc
Recommends:     pandoc-cli

%description
Apostrophium is a fork of GNOME Apostrophe optimized for lower latency
and lighter live Markdown preview rendering using an in-memory markdown-it-py
pipeline instead of spawning Pandoc on every preview refresh. Pandoc remains
optional for advanced export formats.

%prep
%autosetup -n %{name}-%{version}

%build
%meson -Dprofile=apostrophium
%meson_build

%install
%meson_install
ln -s apostrophe %{buildroot}%{_bindir}/apostrophium
python3 - <<'PY'
from pathlib import Path
desktop_path = Path("%{buildroot}%{_datadir}/applications/%{app_id}.desktop")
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
%find_lang apostrophe

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/%{app_id}.desktop

%files -f apostrophe.lang
%license LICENSE
%doc README.md AUTHORS NEWS
%{_bindir}/apostrophe
%{_bindir}/apostrophium
%{python3_sitelib}/apostrophe/
%{_datadir}/apostrophe/
%{_datadir}/applications/%{app_id}.desktop
%{_datadir}/metainfo/%{app_id}.metainfo.xml
%{_datadir}/glib-2.0/schemas/%{schema_id}.gschema.xml
%{_datadir}/dbus-1/services/%{app_id}.service
%{_datadir}/icons/hicolor/scalable/apps/%{app_id}.svg
%{_datadir}/icons/hicolor/symbolic/apps/%{app_id}-symbolic.svg

%changelog
* Sun Dec 06 2026 Dennis <dennis@localhost> - 3.5-5
- Reduce RAM usage and GUI load across background workers, markup handler, WebKit preview, and panels

* Sun Dec 06 2026 Dennis <dennis@localhost> - 3.5-4
- Replace AdwSpinner with GtkSpinner for Libadwaita 1.5 compatibility and guard missing libspelling at runtime

* Sun Dec 06 2026 Dennis <dennis@localhost> - 3.5-3
- Use transparent-background keyboard SVG icon for Apostrophium

* Sun Dec 06 2026 Dennis <dennis@localhost> - 3.5-2
- Use dedicated app ID and desktop entry name (Apostrophium) to avoid Flatpak collision in GNOME search

* Sun Dec 06 2026 Dennis <dennis@localhost> - 3.5-1
- Initial RPM package for Apostrophium with fast in-memory Markdown preview
