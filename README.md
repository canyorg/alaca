# Alaca

İşlerin bittikçe güneşin battığı bir yapılacaklar uygulaması. Bugünün işleri bitince ay çıkar ve evin ışığı yanar.

*A to-do app for Fedora/GNOME where the sun sets as you finish your day's tasks. GTK4 + libadwaita, Turkish interface.*

![Alaca](docs/screenshot.png)

## Kurulum

Fedora 40 ve üstü:

```bash
sudo dnf install https://github.com/canyorg/alaca/releases/download/v1.0/alaca-1.0-1.noarch.rpm
```

Kaynaktan çalıştırmak için:

```bash
sudo dnf install python3-gobject python3-cairo gtk4 libadwaita
git clone https://github.com/canyorg/alaca.git
cd alaca
./alaca.py
```

## Yazarak ekleme

`yarın 15:30 dişçi #sağlık !` yazıp Enter'a basman yeterli.

| Yazdığın | Anlamı |
| --- | --- |
| `yarın`, `cuma`, `haftaya salı`, `3 ocak`, `5 gün sonra` | Tarih |
| `15:30`, `saat 9` | Saat |
| `her gün`, `her hafta`, `her ay`, `her pazartesi` | Tekrar |
| `#okul` | Etiket |
| `!` | Önemli |

Yanlış algılanan bir şey olursa kutunun üstündeki × ile kaldırabilirsin.

## Kısayollar

| Tuş | İş |
| --- | --- |
| Ctrl+N | Yeni iş |
| Ctrl+F | Ara |
| Alt+1–4 | Görünüm değiştir |
| Delete | Seçili işi sil |
| Ctrl+Shift+Z | Silineni geri al |
| Ctrl+Q | Çık |

## Bilinmesi gerekenler

- Veriler yalnızca bilgisayarında durur: `~/.local/share/alaca/tasks.json`
- Saat bildirimleri uygulama açıkken gelir.

## RPM oluşturma

```bash
sudo dnf install rpm-build
rpmbuild -bb alaca.spec --define "srcdir $PWD"
```

## Lisans

Kod MIT lisanslıdır. Bricolage Grotesque yazı tipi [SIL OFL 1.1](fonts/OFL.txt) ile dağıtılır.
