# Türkçe Komut İstemcisi (`tr-komut`)

[🇹🇷 Türkçe](#türkçe) | [🇬🇧 English](#english)

---

## Türkçe

**Türkçe Komut İstemcisi**, komut satırı işlemlerini Türkçe komutlarla hızlı ve pratik biçimde gerçekleştirmek için geliştirilmiş etkileşimli bir komut satırı aracıdır. Windows üzerinde ek kurulum gerektirmeden çalışan taşınabilir `.exe` sürümüyle veya doğrudan Python üzerinden kullanılabilir.

### Öne Çıkan Özellikler
- **Taşınabilir Kullanım:** `TurkceKomutBaslat.exe` ile Python veya ek paket kurulumu gerektirmeden doğrudan çalışır.
- **Türkçe Komut Sözlüğü:** Dosya, klasör, metin işleme, sistem, ağ ve arşiv işlemleri için sade Türkçe komutlar sunar.
- **Boşluklu Yol Desteği:** Çift tırnak (`"..."`) içindeki dosya ve klasör yollarını güvenli biçimde ayrıştırır.

### Kurulum ve Çalıştırma
- **Taşınabilir Uygulama (Windows):** `TurkceKomut/dist/TurkceKomutBaslat.exe` dosyasına çift tıklayarak doğrudan `tr-komut>` satırını açabilirsiniz.
- **Kaynak Koddan Çalıştırma (Python 3):**
  ```bash
  python TurkceKomut/komut.py
  Kategori,Komutlar
Dosya ve Klasör,"liste, git, neredeyim, ac, olustur_klasor, olustur_dosya, kopyala, tasi, sil"
Metin ve Arama,"oku, basi, sonu, bul_dosya, icinde_ara, sirala, benzersiz, say, dosya_turu, coz_base64"
Sistem ve Süreç,"kimim, sistem_bilgi, disk_durumu, klasor_boyutu, gorevler, durdur, izin_ver"
Ağ ve Bağlantı,"ag_bilgi, yokla, portlar, baglan, indir"
Arşivleme,"sikistir, arsiv_ac"
Oturum,"yardim, cik, cikis, çıkış"
tr-komut> liste
tr-komut> olustur_klasor Proje
tr-komut> git Proje
tr-komut> olustur_dosya notlar.txt
tr-komut> bul_dosya isim "*.txt"
tr-komut> sikistir yedek.zip notlar.txt
Lisans
Bu proje MIT Lisansı ile lisanslanmıştır.
English
Türkçe Komut İstemcisi (tr-komut) is an interactive command-line client that lets you perform everyday shell operations using Turkish commands. It can be run directly via Python or as a standalone portable Windows .exe without requiring Python or third-party packages.

Key Features
Portable Execution: Runs out of the box on Windows via TurkceKomutBaslat.exe with zero dependencies.

Turkish Command Set: Covers file/folder management, text processing, system diagnostics, networking, and ZIP archiving.

Quoted Path Support: Safely parses file and folder paths containing spaces when wrapped in double quotes ("...").

Getting Started
Portable Executable (Windows): Double-click TurkceKomut/dist/TurkceKomutBaslat.exe to launch the interactive tr-komut> prompt.

From Source (Python 3):
python TurkceKomut/komut.py
Category,Commands
Files & Folders,"liste, git, neredeyim, ac, olustur_klasor, olustur_dosya, kopyala, tasi, sil"
Text & Search,"oku, basi, sonu, bul_dosya, icinde_ara, sirala, benzersiz, say, dosya_turu, coz_base64"
System & Processes,"kimim, sistem_bilgi, disk_durumu, klasor_boyutu, gorevler, durdur, izin_ver"
Network,"ag_bilgi, yokla, portlar, baglan, indir"
Archiving,"sikistir, arsiv_ac"
Session,"yardim, cik, cikis, çıkış"
tr-komut> liste
tr-komut> olustur_klasor Project
tr-komut> git Project
tr-komut> olustur_dosya notes.txt
tr-komut> bul_dosya isim "*.txt"
tr-komut> sikistir backup.zip notes.txt
License
This project is licensed under the MIT License.
