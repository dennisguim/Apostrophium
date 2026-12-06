%global app_id org.gnome.gitlab.somas.Apostrophe

Name:           apostrophium
Version:        3.5
Release:        1%{?dist}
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
%meson -Dprofile=default
%meson_build

%install
%meson_install
ln -s apostrophe %{buildroot}%{_bindir}/apostrophium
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
%{_datadir}/glib-2.0/schemas/%{app_id}.gschema.xml
%{_datadir}/dbus-1/services/%{app_id}.service
%{_datadir}/icons/hicolor/scalable/apps/%{app_id}.svg
%{_datadir}/icons/hicolor/symbolic/apps/%{app_id}-symbolic.svg

%changelog
* Sun Dec 06 2026 Dennis <dennis@localhost> - 3.5-1
- Initial RPM package for Apostrophium with fast in-memory Markdown preview
