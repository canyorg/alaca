# Alaca

[English](README.md) | **Türkçe** | [Deutsch](README.de.md) | [Русский](README.ru.md)

Gökyüzü saate göre değişen bir yapılacaklar uygulaması. Güneş 7'de doğudan doğar, 19'da batıdan batar. Sonra ay çıkar ve evin ışığı yanar.

![Sabah, akşam ve gece](docs/tr/day.png)

## Neler yapıyor

- **Yazman yeterli.** `Cuma 18:30 Elif’le yemek #arkadaşlar !` yazınca tarihi, saati, etiketi ve kırmızı ünlemi olan bir iş olur.
- **Haftalık, aylık ve yıllık hedefler.** `Her hafta 3 kez koşu` üçe kadar sayar ve gelecek hafta yeniden başlar. Hedeften bugüne bir adım ekle, adımı bitirince hedef de ilerler. Yarım kalanı sonraki döneme taşıyabilirsin.
- **Yeni gün kendiliğinden başlar.** Gece yarısı yarının işleri bugüne geçer, bitmeyenler *Yarım kalanlar* başlığıyla gelir, bitenler ise bitirdiğin saatle birlikte *Bitenler*'e gider.
- **Sayaç.** İşe sağ tıkla, 10 dakika, 1 saat ya da `17:30` gibi bir bitiş saati ver. 10 ve 5 dakika kala haber verir, süre dolunca zil çalar.
- Sağ tıkla **yarına ertele**, vazgeçersen geri al.
- **Tekrar eden işler:** her gün, her hafta, her ay.
- **Her zaman üstte** tutma, Linux'ta ayrıca tüm çalışma alanlarına sabitleme.
- **Dört dil:** İngilizce, Türkçe, Almanca, Rusça. Sistem dilini izler, menüden değiştirebilirsin.
- **Sana özel.** İşlerin bilgisayarındaki bir dosyada durur. Hesap yok, internet yok.

![Hedefler, yazarak hedef ekleme, bugüne adım ekleme](docs/tr/goals.png)

![Dünden kalanlar, bitirme saatiyle bitenler](docs/tr/days.png)

![Sağ tık menüsü, sayaç, yazarak ekleme](docs/tr/features.png)

## Kurulum

**Fedora 40+**

```bash
sudo dnf install https://github.com/canyorg/alaca/raw/main/dist/alaca-1.5-1.noarch.rpm
```

**Ubuntu 24.04, 25.10, 26.04**

```bash
wget https://github.com/canyorg/alaca/raw/main/dist/alaca_1.5_all.deb
sudo apt install ./alaca_1.5_all.deb
```

Ubuntu 22.04 desteklenmiyor: libadwaita sürümü (1.1) çok eski, Alaca 1.5 istiyor.

**Windows 10, 11**

[Releases](https://github.com/canyorg/alaca/releases/latest) sayfasından `Alaca-Setup.exe` dosyasını indir. İmzalı olmadığı için Windows sorabilir: *Ek bilgi*, sonra *Yine de çalıştır*.

![Alaca, Windows](docs/tr/windows.png)

## Neler yazabilirsin

| Anlamı | Örnekler |
| --- | --- |
| Tarih | `bugün`, `yarın`, `cuma`, `haftaya salı`, `3 ocak`, `5 gün sonra` |
| Saat | `15:30`, `saat 9` |
| Tekrar | `her gün`, `her hafta`, `her ay`, `her pazartesi` |
| Etiket | `#okul` |
| Önemli | `!` |
| Hedefler | `3 kez`, `12 kitap`, `bu ay`, `her hafta`, `gelecek yıl` |

Alaca hangi dildeyse o dili anlar. Metin olarak kalmasını istediğin bir şeyi ayırırsa üstündeki × işaretine tıkla.

## Kısayollar

| Tuş | İş |
| --- | --- |
| Ctrl+N | Yeni iş |
| Ctrl+F | Ara |
| Alt+1–6 | Görünüm değiştir |
| Shift+F10 | Seçili işin menüsü |
| Delete | Seçili işi sil |
| Ctrl+Shift+Z | Silmeyi ya da ertelemeyi geri al |
| Ctrl+Q | Çık |

## Bilmende fayda var

- İşler `~/.local/share/alaca/tasks.json` dosyasında durur (Windows: `%LOCALAPPDATA%\alaca\tasks.json`).
- Sayaç çalışırken pencereyi kapatırsan Alaca arka planda kalır, süre dolunca açılır.
- 15:30 gibi saati olan işlerin hatırlatması yalnızca Alaca açıkken gelir.
- Wayland bir uygulamanın kendini üstte tutmasına izin vermez. Bu ayar açıkken Alaca XWayland ile çalışır ve bir kez yeniden başlar.

## Kaynaktan çalıştırma

```bash
git clone https://github.com/canyorg/alaca.git
cd alaca
python3 alaca.py
```

## Lisans

Kod MIT lisanslıdır. Başlık yazı tipleri Bricolage Grotesque ve Onest, SIL Open Font License ile dağıtılır, bkz. [`fonts`](fonts).
