# Alaca

[English](README.md) | **Türkçe** | [Deutsch](README.de.md) | [Русский](README.ru.md)

Linux ve Windows için, gökyüzü saate göre değişen bir yapılacaklar uygulaması. Güneş 7'de doğudan doğar, 19'da batıdan batar. Sonra ay çıkar ve evin ışığı yanar.

![Sabah, akşam ve gece](docs/tr/day.png)

## Kısaca

- İşi konuşur gibi yaz; tarih, saat ve etiketi kendisi ayırır
- Acil işler her zaman en üstte durur
- İşin yanında geriye sayan ve bitince çalan sayaç
- Haftalık, aylık ve yıllık hedefler, bugün yaptıklarına bağlı
- Yarım kalan işler ertesi güne seninle gelir, bitenlerin saati kayıtlı kalır
- Bitirdiklerini ve ulaştığın hedefleri gösteren PDF rapor
- İngilizce, Türkçe, Almanca ve Rusça
- İşlerin bilgisayarında durur: hesap yok, internet yok

## Kurulum

**Fedora 40+**

```bash
sudo dnf install https://github.com/canyorg/alaca/raw/main/dist/alaca-1.9.1-1.noarch.rpm
```

**Ubuntu 24.04, 25.10, 26.04**

```bash
wget https://github.com/canyorg/alaca/raw/main/dist/alaca_1.9.1_all.deb
sudo apt install ./alaca_1.9.1_all.deb
```

Ubuntu 22.04 desteklenmiyor, sistem kütüphaneleri çok eski.

**Windows 10, 11**

[Releases](https://github.com/canyorg/alaca/releases/latest) sayfasından `Alaca-Setup.exe` dosyasını indir. İmzalı olmadığı için Windows sorabilir: *Ek bilgi*, sonra *Yine de çalıştır*.

![Alaca, Windows](docs/tr/windows.png)

## Nasıl kullanılır

### 1. İş ekle

Alttaki kutuya yaz, Enter'a bas:

```
Cuma 18:30 Elif’le yemek #arkadaşlar !
```

Sen yazarken Alaca ne anladığını kutunun üstünde gösterir: gün, saat, etiket ve önemli olup olmadığı. Metin olarak kalmasını istediğinin × işaretine tıkla. Tarih yazmazsan iş bulunduğun sekmeye göre eklenir: **Yarın** sekmesindeysen yarına.

### 2. Acil bir iş varsa

Yazarken **+** düğmesinin yanındaki sirene bas, `!!` ya da `acil` yaz veya Ctrl+U kullan. Listedeki bir iş için fareyi üstüne getirip sirene tıkla.

Acil işler **Acil** başlığıyla her şeyin üstünde durur ve bitene kadar ertesi güne de gelir. **Önemli** bunun bir adım altıdır: kırmızı `!` işi kendi gününün diğer işlerinin önüne alır.

![Acil iş ekleme, en üstte duran acil işler](docs/tr/urgent.png)

### 3. Gün içinde

- **Bitir:** Daireye tıkla. Yanlışlıkla olduysa tekrar tıkla.
- **Önemli yap:** Fareyi işin üstüne getir, sağdaki `!` işaretine tıkla.
- **Değiştir:** İşe tıkla; tarih, saat, tekrar, etiket ve not burada.
- **Diğerleri:** Sağ tıkla: **Yarına ertele**, **Süre ver**, **Sil**. Silme ve erteleme geri alınabilir.

![Sağ tık menüsü, sayaç, yazarak ekleme](docs/tr/features.png)

### 4. İşe süre ver

İşe sağ tıkla, **Süre ver** de, 10 ile 60 dakika arasından seç. **Başka bir süre…** kısmına istediğin dakikayı ya da `17:30` gibi bir bitiş saati yazabilirsin. Sayaca tıklayınca duraklar. 10 ve 5 dakika kala bildirim gelir, süre dolunca zil çalar.

### 5. Gün bitince

Gece yarısı yarının işleri bugünün işleri olur. Bitiremediklerin en üstte **Yarım kalanlar** başlığıyla seninle gelir. Bitirdiklerin **Bitenler** sekmesinde, gün gün ve saatiyle durur.

![Dünden kalanlar, bitirme saatiyle bitenler](docs/tr/days.png)

### 6. Hedef koy

**Hedefler** sekmesini aç, **Hafta**, **Ay** ya da **Yıl** seç ve yaz:

```
Her hafta 3 kez koşu
Bu yıl 12 kitap oku
Gelecek yıl B1 sınavı
```

1. Her yaptığında halkaya bir kez tıkla.
2. **+** ile bugüne bir adım ekle. O işi bitirince hedef de ilerler.
3. Süresinde yetişmeyen hedef **Yarım kalanlar** altında bekler. **Devam et** onu bu haftaya, aya ya da yıla alır.

İleriyi planlamak için **Sonraki** düğmesini aç. `her hafta` yazdığın hedef kendiliğinden yeniden başlar ve kaç hafta üst üste başardığını gösterir.

![Hedefler, yazarak hedef ekleme, bugüne adım ekleme](docs/tr/goals.png)

### 7. Rapor al

Sağ üstteki menüyü aç, **Rapor al** de ve seç: **Şu ana kadar hepsi**, **Bu hafta**, **Bu ay** ya da **Bu yıl**. Alaca PDF'i nereye kaydedeceğini sorar. İçinde ulaştığın, devam eden ve ulaşamadığın hedefler, günü ve saatiyle biten bütün işler ve bekleyen işler var.

**Bitenleri temizle** ile sildiğin işler rapordan da çıkar, önce raporu al.

![Rapor](docs/tr/report.png)

### 8. Göz önünde tut

Sol üstteki raptiyeye tıkla. Kırmızıysa sabitlidir: pencere olduğu yerde kalır, sürüklenmez. Bütün pencerelerin üstünde, Linux'ta ayrıca her çalışma alanında durur. Yeniden açıldığında da aynı yere gelir. Taşımak için raptiyeye tekrar tıkla, sonra pencereyi gökyüzünün herhangi bir yerinden tutup sürükle.

Sağ üstteki menüden ayrı ayrı da ayarlanır: **Her zaman üstte**, **Sabitle (tüm çalışma alanlarında)** (yalnızca Linux), **Bilgisayarla birlikte aç** ve **Dil**.

## Neler yazabilirsin

| Anlamı | Örnekler |
| --- | --- |
| Tarih | `bugün`, `yarın`, `cuma`, `haftaya salı`, `3 ocak`, `5 gün sonra` |
| Saat | `15:30`, `saat 9` |
| Tekrar | `her gün`, `her hafta`, `her ay`, `her pazartesi` |
| Etiket | `#okul` |
| Acil | `!!`, `acil` |
| Önemli | `!` |
| Hedeflerde | `3 kez`, `12 kitap`, `bu ay`, `her hafta`, `gelecek yıl` |

Alaca hangi dile ayarlıysa o dili anlar.

## Kısayollar

| Tuş | İş |
| --- | --- |
| Ctrl+N | Yeni iş |
| Ctrl+F | Ara |
| Ctrl+U | Acil yap |
| Ctrl+P | Ekrana sabitle |
| Alt+1–6 | Görünüm değiştir |
| Shift+F10 | Seçili işin menüsü |
| Delete | Seçili işi sil |
| Ctrl+Shift+Z | Silmeyi ya da ertelemeyi geri al |
| Ctrl+Q | Çık |

## Bilmende fayda var

- **Güncelleme:** Ctrl+Q ile kapat, yeni sürümü aynı şekilde kur. İşlerin silinmez.
- **Yedek:** Her şey tek dosyada: `~/.local/share/alaca/tasks.json` (Windows: `%LOCALAPPDATA%\alaca\tasks.json`). Yanındaki `backup` klasöründe Alaca'yı kullandığın son yedi günün kopyası durur.
- **Pencereyi kapatınca** sayaç çalışıyorsa ya da bugün için bir hatırlatma varsa Alaca yalnızca gizlenir ve zamanı gelince haber verir. Ctrl+Q gerçekten kapatır, o zaman hiçbir şey çalmaz.
- **Wayland** bir uygulamanın kendini üstte tutmasına izin vermez. Bu ayar açıkken Alaca XWayland ile çalışır ve bir kez yeniden başlar.
- **Kaldırma:** `sudo dnf remove alaca` ya da `sudo apt remove alaca`, Windows'ta *Yüklü uygulamalar*.

## Kaynaktan çalıştırma

```bash
git clone https://github.com/canyorg/alaca.git
cd alaca
python3 alaca.py
```

Python 3.10, PyGObject, pycairo, GTK 4.12 ve libadwaita 1.5 ya da daha yenisi gerekir.

## Lisans

Kod MIT lisanslıdır. Başlık yazı tipleri Bricolage Grotesque ve Onest, SIL Open Font License ile dağıtılır, bkz. [`fonts`](fonts).
