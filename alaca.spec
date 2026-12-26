Name:           alaca
Version:        1.1
Release:        1
Summary:        Yapılacaklar listesi: işler bittikçe güneş batar
License:        MIT AND OFL-1.1
URL:            https://github.com/canyorg/alaca
Obsoletes:      ufuk < 1.1
BuildArch:      noarch
AutoReqProv:    no
Requires:       python3 >= 3.10
Requires:       python3-gobject
Requires:       python3-cairo
Requires:       gtk4 >= 4.12
Requires:       libadwaita >= 1.5
Requires:       hicolor-icon-theme
Requires:       libX11
Requires:       (pipewire-utils or pulseaudio-utils or alsa-utils)
Recommends:     xorg-x11-server-Xwayland

%description
GTK4 ve libadwaita ile yazılmış yapılacaklar uygulaması. Bugünün işleri
bittikçe manzaradaki güneş batar, hepsi bitince evin ışığı yanar.

%install
S=%{srcdir}
install -Dm755 $S/alaca.py %{buildroot}/usr/bin/alaca
install -Dm644 $S/data/io.github.canyorg.Alaca.desktop %{buildroot}/usr/share/applications/io.github.canyorg.Alaca.desktop
install -Dm644 $S/data/hicolor/scalable/apps/io.github.canyorg.Alaca.svg %{buildroot}/usr/share/icons/hicolor/scalable/apps/io.github.canyorg.Alaca.svg
install -Dm644 $S/data/zil.wav %{buildroot}/usr/share/alaca/zil.wav
install -Dm644 $S/fonts/BricolageGrotesque_700Bold.ttf %{buildroot}/usr/share/fonts/alaca/BricolageGrotesque_700Bold.ttf
install -Dm644 $S/fonts/OFL.txt %{buildroot}/usr/share/licenses/alaca/OFL.txt

%files
/usr/bin/alaca
/usr/share/applications/io.github.canyorg.Alaca.desktop
/usr/share/icons/hicolor/scalable/apps/io.github.canyorg.Alaca.svg
%dir /usr/share/alaca
/usr/share/alaca/zil.wav
%dir /usr/share/fonts/alaca
/usr/share/fonts/alaca/BricolageGrotesque_700Bold.ttf
%dir /usr/share/licenses/alaca
%license /usr/share/licenses/alaca/OFL.txt
