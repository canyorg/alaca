# Alaca

İşlerin bittikçe güneşin battığı bir yapılacaklar uygulaması. Bugünün işleri bitince ay çıkar ve evin ışığı yanar.

*A to-do app for Fedora/GNOME where the sun sets as you finish your day's tasks. GTK4 + libadwaita, Turkish interface.*

![Alaca](docs/screenshot.png)

## Kurulum

Fedora 40 ve üstü:

```bash
sudo dnf install https://github.com/canyorg/alaca/raw/main/dist/alaca-1.1-1.noarch.rpm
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

## Sağ tık menüsü

- **Önemli yap:** işin yanına kırmızı ünlem koyar. Satırın sağındaki `!` işaretine tıklamak da aynı işi yapar.
- **Yarına ertele**
- **Süre ver:** geri sayım başlatır. 10 ve 5 dakika kala bildirim gelir, süre dolunca zil çalar. Sayaca tıklayınca duraklar.

Sayaç çalışırken pencereyi kapatırsan Alaca arka planda kalır ve süre dolunca açılır.

## Her zaman üstte ve sabitleme

Sağ üstteki menüden açılır. "Sabitle" pencereyi bütün çalışma alanlarında gösterir. Wayland uygulamalara bu izni vermediği için, bu ayarlar açıkken Alaca XWayland üzerinden çalışır ve ilk açışta kendini yeniden başlatır.

## Kısayollar

| Tuş | İş |
| --- | --- |
| Ctrl+N | Yeni iş |
| Ctrl+F | Ara |
| Alt+1–5 | Görünüm değiştir |
| Shift+F10 | Seçili işin menüsü |
| Delete | Seçili işi sil |
| Ctrl+Shift+Z | Silineni geri al |
| Ctrl+Q | Çık |

## Bilinmesi gerekenler

- Veriler yalnızca bilgisayarında durur: `~/.local/share/alaca/tasks.json`
- `15:30` gibi saatlerin bildirimi uygulama açıkken gelir.

## RPM oluşturma

```bash
sudo dnf install rpm-build
rpmbuild -bb alaca.spec --define "srcdir $PWD"
```

## Lisans

Kod MIT lisanslıdır. Bricolage Grotesque yazı tipi [SIL OFL 1.1](fonts/OFL.txt) ile dağıtılır.
