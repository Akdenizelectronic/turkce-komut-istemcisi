# -*- coding: utf-8 -*-
"""Sıkıştırma ve Zip Slip + Zip Bomb korumalı arşiv açma komutları."""

import os
import zipfile

from tr_komut.core.text import tr_lower
from tr_komut.platform.process import yol_icinde_mi

# Zip bomb koruması için varsayılan azami toplam açılmış boyut (512 MiB)
ARSIV_AZAMI_TOPLAM_BOYUT = 512 * 1024 * 1024
_OKUMAPARCA_BOYUTU = 64 * 1024


def komut_sikistir(args: list[str]) -> bool:
    if len(args) < 2:
        print("Kullanım: sikistir <arsiv_adi.zip> <dosya_veya_klasor>")
        return False
    arsiv_adi, kaynak = args[0], args[1]
    if not tr_lower(arsiv_adi).endswith(".zip"):
        arsiv_adi += ".zip"
    if not os.path.exists(kaynak):
        print(f"Hata: '{kaynak}' bulunamadı.")
        return False

    arsiv_norm = os.path.normcase(os.path.realpath(os.path.abspath(arsiv_adi)))
    kaynak_tam = os.path.abspath(kaynak)
    kaynak_norm = os.path.normcase(os.path.realpath(kaynak_tam))
    if not os.path.isdir(kaynak_tam) and kaynak_norm == arsiv_norm:
        print("Hata: Dosya kendi üzerine arşivlenemez.")
        return False

    try:
        with zipfile.ZipFile(arsiv_adi, "w", zipfile.ZIP_DEFLATED) as zf:
            if os.path.isdir(kaynak_tam):
                taban = os.path.dirname(kaynak_tam)
                if taban == kaynak_tam:
                    taban = kaynak_tam
                for r_kok, alt_klasorler, dosyalar in os.walk(kaynak_tam):
                    yazilan_dosya = 0
                    for d in dosyalar:
                        tam = os.path.join(r_kok, d)
                        if os.path.normcase(os.path.realpath(os.path.abspath(tam))) == arsiv_norm:
                            continue
                        rel = os.path.relpath(tam, taban)
                        zf.write(tam, rel)
                        yazilan_dosya += 1
                    if not alt_klasorler and yazilan_dosya == 0:
                        rel_klasor = os.path.relpath(r_kok, taban)
                        if rel_klasor and rel_klasor != ".":
                            zf.writestr(rel_klasor.replace("\\", "/").rstrip("/") + "/", "")
            else:
                zf.write(kaynak_tam, os.path.basename(kaynak_tam))
        print(f"Arşiv oluşturuldu: {arsiv_adi}")
        return True
    except Exception as exc:
        print(f"Hata: Sıkıştırma başarısız ({exc})")
        return False


def komut_arsiv_ac(args: list[str]) -> bool:
    if not args:
        print("Kullanım: arsiv_ac <arsiv_adi.zip> [hedef_klasor]")
        return False
    arsiv_adi = args[0]
    hedef = args[1] if len(args) > 1 else "."
    if not os.path.exists(arsiv_adi):
        print(f"Hata: '{arsiv_adi}' bulunamadı.")
        return False
    try:
        hedef_kok = os.path.realpath(os.path.abspath(hedef))
        with zipfile.ZipFile(arsiv_adi, "r") as zf:
            uyeler = zf.infolist()
            toplam_beyan = 0
            hedef_yollar: list[tuple[zipfile.ZipInfo, str]] = []

            for bilgi in uyeler:
                ham_yol = bilgi.filename.replace("\\", "/")
                surucu, _ = os.path.splitdrive(bilgi.filename)
                if surucu or ham_yol.startswith("/") or os.path.isabs(bilgi.filename):
                    print(f"Hata: Güvenlik engeli - arşivde mutlak yol bulundu: '{bilgi.filename}'")
                    return False
                hedef_yol = os.path.realpath(os.path.abspath(os.path.join(hedef_kok, bilgi.filename)))
                if not yol_icinde_mi(hedef_yol, hedef_kok):
                    print(f"Hata: Güvenlik engeli - arşivde hedef klasör dışına çıkan yol bulundu: '{bilgi.filename}'")
                    return False
                toplam_beyan += max(0, int(bilgi.file_size))
                if toplam_beyan > ARSIV_AZAMI_TOPLAM_BOYUT:
                    print(
                        "Hata: Güvenlik engeli - arşiv toplam açılmış boyutu azami sınırı "
                        f"({ARSIV_AZAMI_TOPLAM_BOYUT} bayt) aşıyor."
                    )
                    return False
                hedef_yollar.append((bilgi, hedef_yol))

            os.makedirs(hedef_kok, exist_ok=True)
            gercek_toplam = 0
            for bilgi, hedef_yol in hedef_yollar:
                if bilgi.is_dir():
                    os.makedirs(hedef_yol, exist_ok=True)
                    continue
                ust_dizin = os.path.dirname(hedef_yol)
                if ust_dizin:
                    os.makedirs(ust_dizin, exist_ok=True)
                with zf.open(bilgi, "r") as kaynak_akis, open(hedef_yol, "wb") as hedef_dosya:
                    while True:
                        kalan_butce = ARSIV_AZAMI_TOPLAM_BOYUT - gercek_toplam
                        okuma_miktari = min(_OKUMAPARCA_BOYUTU, kalan_butce + 1)
                        parca = kaynak_akis.read(okuma_miktari)
                        if not parca:
                            break
                        gercek_toplam += len(parca)
                        if gercek_toplam > ARSIV_AZAMI_TOPLAM_BOYUT:
                            hedef_dosya.close()
                            try:
                                os.remove(hedef_yol)
                            except OSError:
                                pass
                            print(
                                "Hata: Güvenlik engeli - arşiv açılırken toplam boyut sınırı "
                                f"({ARSIV_AZAMI_TOPLAM_BOYUT} bayt) aşıldı."
                            )
                            return False
                        hedef_dosya.write(parca)

        print(f"Arşiv açıldı: {arsiv_adi} -> {hedef}")
        return True
    except Exception as exc:
        print(f"Hata: Arşiv açılamadı ({exc})")
        return False
