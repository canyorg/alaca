Name:           alaca
Version:        1.2
Release:        1
Summary:        To-do list where the sun sets as you finish your tasks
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
A to-do list for GNOME. The sun in the landscape sets as today's tasks get
done, and the light in the house comes on when everything is finished.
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
/usr/share/fonts/alaca
%license /usr/share/licenses/alaca
