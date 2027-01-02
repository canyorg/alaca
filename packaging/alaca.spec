Name:           alaca
Version:        1.9.1
Release:        1
Summary:        To-do list under a sky that follows the time of day
License:        MIT AND OFL-1.1
URL:            https://github.com/canyorg/alaca
BuildArch:      noarch
AutoReqProv:    no
Obsoletes:      ufuk < 1.1
Requires:       python3 >= 3.10
Requires:       python3-gobject
Requires:       python3-cairo
Requires:       gtk4 >= 4.12
Requires:       libadwaita >= 1.5
Requires:       hicolor-icon-theme
Requires:       libX11
Requires:       (pipewire-utils or pulseaudio-utils or alsa-utils)
Recommends:     xorg-x11-server-Xwayland

%global __brp_python_bytecompile %{nil}

%description
A to-do list for GNOME with tasks, timers and goals. The landscape at the top
follows the clock: sunrise in the morning, moon and lit windows at night.
English, Turkish, German and Russian.

%install
sh %{srcdir}/packaging/install.sh %{buildroot}
install -Dm644 %{srcdir}/LICENSE %{buildroot}/usr/share/licenses/alaca/LICENSE
install -m644 %{srcdir}/fonts/OFL-*.txt %{buildroot}/usr/share/licenses/alaca/

%files
/usr/bin/alaca
/usr/share/alaca
/usr/share/applications/io.github.canyorg.Alaca.desktop
/usr/share/icons/hicolor/scalable/apps/io.github.canyorg.Alaca.svg
/usr/share/icons/hicolor/scalable/actions/alaca-urgent-symbolic.svg
/usr/share/fonts/alaca
%license /usr/share/licenses/alaca
