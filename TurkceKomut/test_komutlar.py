import base64
import os
import shutil
import tempfile
import zipfile

import komut


def test_et() -> None:
    eski_dizin = os.getcwd()
    gecici_klasor = tempfile.mkdtemp(prefix="tr_komut_test_")
    os.chdir(gecici_klasor)

    print(f"Test dizini: {gecici_klasor}\n")

    with open("notlar.txt", "w", encoding="utf-8") as f:
        f.write(
            "elma\n"
            "armut\n"
            "elma\n"
            "gizli_anahtar=42\n"
            "muz\n"
            "cilek\n"
        )

    with open("sifre_b64.txt", "w", encoding="utf-8") as f:
        f.write(base64.b64encode("Merhaba Turkce Komut!".encode("utf-8")).decode("ascii"))

    with open("ornek_arsiv.txt", "w", encoding="utf-8") as f:
        f.write("Arsiv icerigi test satiri.\n")

    with zipfile.ZipFile("gelen_arsiv.zip", "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write("ornek_arsiv.txt")

    os.makedirs("cikartilan_klasor", exist_ok=True)

    test_komutlari = [
        "neredeyim",
        "kimim",
        "olustur_klasor Proje",
        "git Proje",
        "neredeyim",
        "olustur_dosya liste.txt",
        "kopyala liste.txt liste_yedek.txt",
        "tasi liste_yedek.txt tasindi.txt",
        "liste",
        "sil tasindi.txt",
        "git geri",
        "sil zorla Proje",
        "oku notlar.txt",
        "basi 2 notlar.txt",
        "sonu 2 notlar.txt",
        'bul_dosya isim "*.txt"',
        'icinde_ara "gizli_anahtar" notlar.txt',
        "sirala notlar.txt",
        "benzersiz notlar.txt",
        "say notlar.txt",
        "dosya_turu notlar.txt",
        "coz_base64 sifre_b64.txt",
        "sikistir yedek_test.zip ornek_arsiv.txt",
        "arsiv_ac gelen_arsiv.zip cikartilan_klasor",
        "sistem_bilgi",
        "disk_durumu",
        "klasor_boyutu",
        "ag_bilgi",
        "yokla 127.0.0.1",
    ]

    for satir in test_komutlari:
        print("=" * 60)
        print(f"TEST KOMUTU: {satir}")
        print("-" * 60)
        komut.satiri_isle(satir)

    os.chdir(eski_dizin)
    shutil.rmtree(gecici_klasor, ignore_errors=True)
    print("\nTüm testler tamamlandı ve geçici test klasörü temizlendi.")


if __name__ == "__main__":
    test_et()