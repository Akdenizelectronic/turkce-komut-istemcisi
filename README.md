# Türkçe Komut İstemcisi (tr-komut) v2.0.0

![Sürüm](https://img.shields.io/badge/s%C3%BCr%C3%BCm-v2.0.0-2563EB)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-4B5563)
![Bağımlılık](https://img.shields.io/badge/ba%C4%9F%C4%B1ml%C4%B1l%C4%B1k-s%C4%B1f%C4%B1r%20%28stdlib%29-16A34A)
![Lisans](https://img.shields.io/badge/lisans-MIT-0D9488)

Windows, Linux ve macOS ortamlarında çalışan, harici paket bağımlılığı bulunmayan, modüler mimarili Türkçe etkileşimli komut istemcisi.

> **Detaylı Dokümantasyon:** Tüm 44 komutun parametreleri, örnek senaryolar ve güvenlik detayları için [Güncel Türkçe Komut İstemcisi Kullanım Kılavuzu (PDF)](./TurkceKomut/G%C3%BCncel%20T%C3%BCrk%C3%A7e%20Komut%20%C4%B0stemcisi%20Kullan%C4%B1m%20K%C4%B1lavuzu%20tr-komut%20v2.0.0.pdf) dosyasını inceleyebilirsiniz.

![tr-komut v2.0.0 Canlı Tavsiye Kutusu](./gorseller/01-tavsiye-kutusu.png)

## V2.0 Özellikleri

- **Modüler Paket Mimarisi (`tr_komut/`):** Tek yönlü bağımlılık grafiği (`core/text` & `i18n` -> `core/registry` -> `parser` & `platform` -> `commands` -> `core/engine` -> `ui`), V3.0 çoklu dil genişlemesine hazır `i18n/` katmanı.
- **Çapraz Platform Gerçek Zamanlı Tavsiye Kutusu:**
  - **Windows:** `msvcrt` + 64-bit `ctypes` Windows Console API (`WriteConsoleW` / `ReadConsoleOutputW` / `WriteConsoleOutputW`) ile ekran geçmişini koruyan canlı öneri kutusu.
  - **Linux / macOS:** Standart `termios`/`tty`/`select` + ANSI (`\x1b7`/`\x1b8`/`\x1b[J`) ile çok baytlı UTF-8 uyumlu canlı öneri kutusu, garantili terminal restorasyonu ve non-TTY ortamlarda otomatik `input()`/`readline` geri dönüşü.
- **Türkçe Karakter ve Takma Ad Desteği:** Türkçe `i/İ`, `ı/I` uyumlu `tr_lower()`, UTF-8/CP857/CP1254 alt süreç çıktı çözümlemesi ve tüm Türkçe karakterli takma adlar (`aç`, `taşı`, `büyükler`, `değiştir`, `özet`, `ağ_kontrol`, `geçmiş`, `sıkıştır`, `arşiv_aç`, `çık`, `çıkış`, `yardım` vb.).
- **Ham Kabuk Modu ve Gelişmiş Zincirleme:**
  - `&&` (önceki başarılıysa), `||` (önceki başarısızsa) ve `;` (sıralı) zincirleme.
  - Tek satırlık ham kabuk öneki: `!<sistem_komutu>` (tek `|` boruları işletim sistemi kabuğunda korunur, ör. `!dir /b | findstr py || !echo yok`).
  - Kalıcı ham kabuk modu: `ham_kabuk` (takma ad `kabuk`) ile `[HAM] tr-komut>` moduna geçiş, `cd` dizin senkronizasyonu ve `turkce` / `ham_kapat` / `cik` ile Türkçe moda dönüş.
- **Yeni V2.0 Otomasyon Komutları:** `yedekle`, `buyukler`, `degistir` (`--onizle`), `ozet`, `ag_kontrol`, `kim_dinliyor`, `gecmis`, `tekrar`.
- **Güvenlik Korumaları:** `arsiv_ac` Zip Slip + Zip Bomb (512 MiB beyan ve akım sınırı), `degistir` ikili dosya reddi + atomik yazma, `indir` `http://`/`https://` şema ve zaman aşımı, `sis_calistir` (`shell=False`) ve `tekrar` özyineleme kilidi.

## Kurulum ve Hızlı Başlangıç

### Seçenek 1: Windows Kurulumsuz Tek Dosya (`.exe`)

Python kurulu olmayan Windows 10/11 bilgisayarlarda doğrudan çalıştırmak için [TurkceKomutBaslat.exe](./TurkceKomut/dist/TurkceKomutBaslat.exe) dosyasını (veya [Releases](https://github.com/Akdenizelectronic/turkce-komut-istemcisi/releases) sayfasından güncel sürümü) indirip çift tıklayabilir ya da terminalden başlatabilirsiniz:

```powershell
.\TurkceKomutBaslat.exe
```

### Seçenek 2: Kaynak Koddan Çalıştırma (Windows / Linux / macOS)

```bash
git clone [https://github.com/Akdenizelectronic/turkce-komut-istemcisi.git](https://github.com/Akdenizelectronic/turkce-komut-istemcisi.git)
cd turkce-komut-istemcisi/TurkceKomut

# Windows
python komut.py

# Linux / macOS
python3 komut.py
```

## Gereksinimler

- Python **3.10 veya üzeri** (yalnızca kaynak koddan çalıştırırken)
- Ek 3. parti Python paketi gerekmez (tamamen Python standart kütüphanesi kullanılır).
- Tek dosya `.exe` derlemek için isteğe bağlı olarak `pyinstaller`.

## Komut Özeti

| Kategori | Komutlar (Türkçe takma adlar dahil) |
| --- | --- |
| **Dosya ve Klasör** | `liste [gizli]`, `git [geri\|klasor]`, `neredeyim`, `ac` (`aç`), `olustur_klasor` (`oluştur_klasör`), `olustur_dosya` (`oluştur_dosya`), `kopyala`, `tasi` (`taşı`), `sil [zorla]`, `yedekle`, `buyukler` (`büyükler`) |
| **Metin ve Arama** | `oku`, `basi` (`başı`), `sonu`, `bul_dosya`, `icinde_ara` (`içinde_ara`), `sirala` (`sırala`), `benzersiz`, `say`, `dosya_turu` (`dosya_türü`), `coz_base64` (`çöz_base64`), `degistir` (`değiştir`, `--onizle`), `ozet` (`özet`) |
| **Sistem, Ağ ve Oturum** | `gorevler` (`görevler`), `durdur`, `sistem_bilgi`, `disk_durumu`, `klasor_boyutu` (`klasör_boyutu`), `izin_ver`, `kimim`, `baglan` (`bağlan`), `yokla`, `ag_bilgi` (`ağ_bilgi`), `portlar`, `ag_kontrol` (`ağ_kontrol`), `kim_dinliyor`, `indir`, `ham_kabuk` (`kabuk`), `gecmis` (`geçmiş`), `tekrar` |
| **Arşiv** | `sikistir` (`sıkıştır`), `arsiv_ac` (`arşiv_aç`) |
| **Yardım ve Çıkış** | `yardim` (`yardım`, `help`, `?`), `cik` (`çık`, `cikis`, `çıkış`, `kapat`, `exit`, `quit`) |

## Kullanım Örnekleri

### Zincirleme ve Ham Kabuk

```text
tr-komut> neredeyim && !echo tamam
tr-komut> olmayan_komut || !echo yedek_calisti
tr-komut> !dir /b | findstr komut.py || !echo bulunamadi
tr-komut> ham_kabuk
[HAM] tr-komut> cd tr_komut
[HAM] tr-komut> turkce
```

### Yeni V2.0 Otomasyon Komutları

```text
# Proje klasörünü tarih-saat damgalı zip olarak yedekle ve özetini gör
tr-komut> yedekle tr_komut Yedekler && ozet Yedekler && buyukler Yedekler 5

# Metin dosyasında önce önizleme yap, sonra atomik olarak değiştir
tr-komut> degistir ayarlar.ini "http://" "https://" --onizle
tr-komut> degistir ayarlar.ini "http://" "https://"

# DNS/TCP gecikmesini ölç ve 8000 portunu dinleyen süreci listele
tr-komut> ag_kontrol && kim_dinliyor 8000

# Oturum geçmişini gör ve 2. komutu tekrar çalıştır
tr-komut> gecmis 10
tr-komut> tekrar 2
```

## Görseller

### Gerçek Zamanlı Tavsiye Kutusu (`a` Filtreleme)
![Canlı Tavsiye Kutusu - a](./gorseller/06-tavsiye-a.png)

### V2.0 Otomasyon Komutları (`ozet`, `buyukler`, `degistir --onizle`)
![Otomasyon Komutları](./gorseller/02-otomasyon.png)

### Ağ ve Sistem Tanılama (`ag_kontrol`, `kim_dinliyor`)
![Ağ ve Sistem Komutları](./gorseller/03-ag-sistem.png)

### Komut Zincirleme ve Kalıcı `[HAM]` Kabuk Modu
![Ham Kabuk ve Zincirleme](./gorseller/04-ham-kabuk.png)

### Kategorili Komut Menüsü (`yardim`)
![Yardım Menüsü](./gorseller/05-yardim.png)

## Klasör Yapısı

```text
TurkceKomut/
├── tr_komut/
│   ├── __init__.py          # Paket sürümü (2.0.0)
│   ├── core/                # text.py, registry.py, engine.py
│   ├── i18n/                # tr.py (tek kaynaklı komut kataloğu ve takma adlar)
│   ├── parser/              # lexer.py (&&, ||, ;, tırnak ve bitişik komut ayrıştırıcı)
│   ├── platform/            # win32.py, posix.py, process.py
│   ├── commands/            # dosya.py, metin.py, sistem.py, ag.py, arsiv.py
│   └── ui/                  # console.py (AramaUI), repl.py (main)
├── dist/
│   └── TurkceKomutBaslat.exe
├── Güncel Türkçe Komut İstemcisi Kullanım Kılavuzu tr-komut v2.0.0.pdf
├── komut.py                 # İnce giriş noktası ve geriye dönük cephe
├── test_birim.py            # Birim testleri (63 test)
├── test_komutlar.py         # Uçtan uca entegrasyon testi
└── TurkceKomutBaslat.spec   # PyInstaller yapılandırması
gorseller/                   # README ekran görüntüleri
LICENSE                      # MIT Lisansı
README.md                    # Proje ana sayfası
```

## Testler

Aşağıdaki komutları `TurkceKomut` klasörü içinden çalıştırın.

Birim testlerini çalıştırmak için:

```bash
python -m unittest test_birim -v
```

Geçici klasörde uçtan uca entegrasyon testlerini çalıştırıp otomatik temizlemek için:

```bash
python test_komutlar.py
```

## Tek Dosya `.exe` Derleme (PyInstaller)

`TurkceKomut` klasörü içinden:

```bash
python -m PyInstaller --clean -y TurkceKomutBaslat.spec
```

Derlenen dosya `dist/TurkceKomutBaslat.exe` konumunda oluşturulur (`upx=False`).

## Lisans

Bu proje **MIT Lisansı** ile lisanslanmıştır. Ayrıntılar için [LICENSE](./LICENSE) dosyasına bakabilirsiniz.
