# -*- coding: utf-8 -*-
import base64
import contextlib
import io
import os
import shutil
import tempfile
import zipfile

import komut


def _calistir_ve_yakala(satir: str) -> tuple[bool, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        devam = komut.satiri_isle(satir)
    cikti = buf.getvalue()
    print(cikti, end="")
    return devam, cikti


def test_et() -> None:
    eski_dizin = os.getcwd()
    gecici_klasor = tempfile.mkdtemp(prefix="tr_komut_test_")

    try:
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
            "yedekle notlar.txt yedekler_klasoru",
            "degistir notlar.txt muz kiraz --onizle",
            "degistir notlar.txt muz kiraz",
            "ozet notlar.txt",
            "ozet .",
            "buyukler . 3",
            "gecmis 5",
            "tekrar",
            "sistem_bilgi",
            "disk_durumu",
            "klasor_boyutu",
            "ag_bilgi",
            "yokla 127.0.0.1",
        ]

        ciktilar: dict[str, str] = {}
        for satir in test_komutlari:
            print("=" * 60)
            print(f"TEST KOMUTU: {satir}")
            print("-" * 60)
            devam, cikti = _calistir_ve_yakala(satir)
            assert devam is True, f"Beklenmeyen oturum kapanışı: {satir}"
            ciktilar[satir] = cikti

        # Temel doğrulamalar (assert)
        assert not os.path.exists("Proje"), "Proje klasörü silinmiş olmalıydı."
        assert "liste.txt" in ciktilar["liste"] and "tasindi.txt" in ciktilar["liste"]
        assert ciktilar["basi 2 notlar.txt"].splitlines() == ["elma", "armut"]
        assert ciktilar["sonu 2 notlar.txt"].splitlines() == ["muz", "cilek"]
        assert "notlar.txt" in ciktilar['bul_dosya isim "*.txt"']
        assert "gizli_anahtar=42" in ciktilar['icinde_ara "gizli_anahtar" notlar.txt']
        assert ciktilar["sirala notlar.txt"].splitlines() == [
            "armut",
            "cilek",
            "elma",
            "elma",
            "gizli_anahtar=42",
            "muz",
        ]
        assert ciktilar["benzersiz notlar.txt"].splitlines() == [
            "elma",
            "armut",
            "gizli_anahtar=42",
            "muz",
            "cilek",
        ]
        assert "Satır: 6 | Kelime: 6 | Karakter: 43" in ciktilar["say notlar.txt"]
        assert "Metin tabanlı dosya" in ciktilar["dosya_turu notlar.txt"]
        assert "Merhaba Turkce Komut!" in ciktilar["coz_base64 sifre_b64.txt"]
        assert zipfile.is_zipfile("yedek_test.zip")
        assert os.path.isfile(os.path.join("cikartilan_klasor", "ornek_arsiv.txt"))
        assert "Yedek oluşturuldu:" in ciktilar["yedekle notlar.txt yedekler_klasoru"]
        assert os.path.isdir("yedekler_klasoru") and any(
            d.endswith(".zip") for d in os.listdir("yedekler_klasoru")
        )
        assert "Önizleme:" in ciktilar["degistir notlar.txt muz kiraz --onizle"]
        assert "Değiştirildi:" in ciktilar["degistir notlar.txt muz kiraz"]
        with open("notlar.txt", "r", encoding="utf-8") as f:
            not_icerik = f.read()
        assert "kiraz" in not_icerik and "muz" not in not_icerik
        assert "Metin (UTF-8)" in ciktilar["ozet notlar.txt"]
        assert "En yaygın uzantılar:" in ciktilar["ozet ."]
        assert "1." in ciktilar["buyukler . 3"]
        assert "buyukler . 3" in ciktilar["gecmis 5"]
        assert "Tekrar ediliyor: buyukler . 3" in ciktilar["tekrar"]
        assert "GB" in ciktilar["disk_durumu"] and "%" in ciktilar["disk_durumu"]
        assert "bayt" in ciktilar["klasor_boyutu"]
        assert "127.0.0.1" in ciktilar["yokla 127.0.0.1"]

        print("\nTüm testler ve doğrulamalar başarıyla geçti.")
    finally:
        os.chdir(eski_dizin)
        shutil.rmtree(gecici_klasor, ignore_errors=True)
        print("Geçici test klasörü temizlendi ve çalışma dizini geri alındı.")


if __name__ == "__main__":
    test_et()
