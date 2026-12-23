# Türkçe Komut İstemcisi (tr-komut) v2.0.0

Windows, Linux ve macOS ortamlarında çalışan, harici paket bağımlılığı bulunmayan, modüler mimarili Türkçe etkileşimli komut istemcisi.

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

## Klasör Yapısı

```text
tr_komut/
├── __init__.py          # Paket sürümü (2.0.0)
├── core/                # text.py, registry.py, engine.py
├── i18n/                # tr.py (tek kaynaklı komut kataloğu ve takma adlar)
├── parser/              # lexer.py (&&, ||, ;, tırnak ve bitişik komut ayrıştırıcı)
├── platform/            # win32.py, posix.py, process.py
├── commands/            # dosya.py, metin.py, sistem.py, ag.py, arsiv.py
└── ui/                  # console.py (AramaUI), repl.py (main)
komut.py                 # İnce giriş noktası ve geriye dönük cephe
```

## Gereksinimler

- Python **3.10 veya üzeri**
- Ek 3. parti Python paketi gerekmez (yalnızca standart kütüphane kullanılır).
- Tek dosya `.exe` derlemek için isteğe bağlı olarak `pyinstaller`.

## Kullanım

```bash
python komut.py
```

### Komut Özeti

| Kategori | Komutlar (Türkçe takma adlar dahil) |
| --- | --- |
| **Dosya ve Klasör** | `liste [gizli]`, `git [geri\|klasor]`, `neredeyim`, `ac` (`aç`), `olustur_klasor` (`oluştur_klasör`), `olustur_dosya` (`oluştur_dosya`), `kopyala`, `tasi` (`taşı`), `sil [zorla]`, `yedekle`, `buyukler` (`büyükler`) |
| **Metin ve Arama** | `oku`, `basi` (`başı`), `sonu`, `bul_dosya`, `icinde_ara` (`içinde_ara`), `sirala` (`sırala`), `benzersiz`, `say`, `dosya_turu` (`dosya_türü`), `coz_base64` (`çöz_base64`), `degistir` (`değiştir`, `--onizle`), `ozet` (`özet`) |
| **Sistem, Ağ ve Oturum** | `gorevler` (`görevler`), `durdur`, `sistem_bilgi`, `disk_durumu`, `klasor_boyutu` (`klasör_boyutu`), `izin_ver`, `kimim`, `baglan` (`bağlan`), `yokla`, `ag_bilgi` (`ağ_bilgi`), `portlar`, `ag_kontrol` (`ağ_kontrol`), `kim_dinliyor`, `indir`, `ham_kabuk` (`kabuk`), `gecmis` (`geçmiş`), `tekrar` |
| **Arşiv** | `sikistir` (`sıkıştır`), `arsiv_ac` (`arşiv_aç`) |
| **Yardım ve Çıkış** | `yardim` (`yardım`, `help`, `?`), `cik` (`çık`, `cikis`, `çıkış`, `kapat`, `exit`, `quit`) |

### Zincirleme ve Ham Kabuk Örnekleri

```text
tr-komut> neredeyim && !echo tamam
tr-komut> olmayan_komut || !echo yedek_calisti
tr-komut> !dir /b | findstr komut.py || !echo bulunamadi
tr-komut> ham_kabuk
[HAM] tr-komut> cd tr_komut
[HAM] tr-komut> turkce
```

## Testler

Birim testlerini çalıştırmak için:

```bash
python -m unittest test_birim -v
```

Geçici klasörde uçtan uca entegrasyon testlerini çalıştırıp otomatik temizlemek için:

```bash
python test_komutlar.py
```

## Tek Dosya `.exe` Derleme (PyInstaller)

```bash
python -m PyInstaller --clean -y TurkceKomutBaslat.spec
```

Derlenen dosya `dist/TurkceKomutBaslat.exe` konumunda oluşturulur (`upx=False`).
