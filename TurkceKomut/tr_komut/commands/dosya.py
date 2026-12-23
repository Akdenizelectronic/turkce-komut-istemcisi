# -*- coding: utf-8 -*-
"""Dosya ve klasör yönetimi komutları."""

import datetime
import os
import re
import shutil
import sys
import zipfile

from tr_komut.core.text import boyut_bicimle, komut_normallestir, tr_lower
from tr_komut.platform.process import sis_calistir, yol_icinde_mi


def komut_liste(args: list[str]) -> bool:
    gizli = "gizli" in [komut_normallestir(a) for a in args]
    hedefler = [a for a in args if komut_normallestir(a) != "gizli"]
    dizin = hedefler[0] if hedefler else "."

    if not os.path.exists(dizin):
        print(f"Hata: '{dizin}' bulunamadı.")
        return False
    if not os.path.isdir(dizin):
        print(f"Hata: '{dizin}' bir klasör değil.")
        return False

    try:
        ogeler = sorted(os.listdir(dizin), key=tr_lower)
        if not gizli:
            ogeler = [o for o in ogeler if not o.startswith(".")]
        for oge in ogeler:
            tam_yol = os.path.join(dizin, oge)
            tur = "<KLASÖR>" if os.path.isdir(tam_yol) else "<DOSYA> "
            print(f"{tur} {oge}")
        return True
    except NotADirectoryError:
        print(f"Hata: '{dizin}' bir klasör değil.")
        return False
    except PermissionError:
        print(f"Hata: '{dizin}' içeriğini listelemek için erişim izni yok.")
        return False
    except OSError as exc:
        print(f"Hata: '{dizin}' listelenemedi ({exc}).")
        return False


def komut_git(args: list[str]) -> bool:
    if not args:
        ev_dizini = os.path.expanduser("~")
        try:
            os.chdir(ev_dizini)
            print(os.getcwd())
            return True
        except Exception as exc:
            print(f"Hata: '{ev_dizini}' dizinine geçilemedi ({exc})")
            return False

    hedef = args[0]
    if komut_normallestir(hedef) == "geri":
        hedef = ".."
    hedef = hedef.strip('"').strip("'")

    try:
        os.chdir(hedef)
        print(os.getcwd())
        return True
    except FileNotFoundError:
        print(f"Hata: '{hedef}' adlı klasör bulunamadı.")
        return False
    except NotADirectoryError:
        print(f"Hata: '{hedef}' bir klasör değil.")
        return False
    except PermissionError:
        print(f"Hata: '{hedef}' klasörüne geçiş izni yok.")
        return False
    except OSError as exc:
        print(f"Hata: '{hedef}' dizinine geçilemedi ({exc}).")
        return False


def komut_neredeyim(args: list[str] | None = None) -> bool:
    del args
    print(os.getcwd())
    return True


def komut_ac(args: list[str]) -> bool:
    if not args:
        print("Kullanım: ac <dosya_veya_klasor>")
        return False
    hedef = args[0]
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return False
    try:
        if os.name == "nt":
            os.startfile(hedef)
        elif sys.platform == "darwin":
            kod, _, err = sis_calistir(["open", hedef], etkilesimli=True)
            if kod != 0 and err:
                print(f"Hata: {err}")
            return kod == 0
        else:
            kod, _, err = sis_calistir(["xdg-open", hedef], etkilesimli=True)
            if kod != 0 and err:
                print(f"Hata: {err}")
            return kod == 0
        return True
    except Exception as exc:
        print(f"Hata: '{hedef}' açılamadı ({exc})")
        return False


def komut_olustur_klasor(args: list[str]) -> bool:
    if not args:
        print("Kullanım: olustur_klasor <klasor_adi>")
        return False
    try:
        os.makedirs(args[0], exist_ok=True)
        print(f"Klasör hazır: {args[0]}")
        return True
    except Exception as exc:
        print(f"Hata: Klasör oluşturulamadı ({exc})")
        return False


def komut_olustur_dosya(args: list[str]) -> bool:
    if not args:
        print("Kullanım: olustur_dosya <dosya_adi>")
        return False
    try:
        with open(args[0], "a", encoding="utf-8"):
            pass
        print(f"Dosya hazır: {args[0]}")
        return True
    except Exception as exc:
        print(f"Hata: Dosya oluşturulamadı ({exc})")
        return False


def komut_kopyala(args: list[str]) -> bool:
    if len(args) < 2:
        print("Kullanım: kopyala <kaynak> <hedef>")
        return False
    kaynak, hedef = args[0], args[1]
    if not os.path.exists(kaynak):
        print(f"Hata: '{kaynak}' bulunamadı.")
        return False
    try:
        if os.path.isdir(kaynak):
            if os.path.exists(hedef) and not os.path.isdir(hedef):
                print(f"Hata: '{hedef}' bir dosya; klasör dosyanın içine kopyalanamaz.")
                return False
            hedef_klasor = (
                os.path.join(hedef, os.path.basename(os.path.normpath(kaynak)))
                if os.path.isdir(hedef)
                else hedef
            )
            if yol_icinde_mi(hedef_klasor, kaynak):
                print(f"Hata: '{kaynak}' klasörü kendi içine kopyalanamaz.")
                return False
            shutil.copytree(kaynak, hedef_klasor, dirs_exist_ok=True)
        else:
            shutil.copy2(kaynak, hedef)
        print(f"Kopyalandı: {kaynak} -> {hedef}")
        return True
    except Exception as exc:
        print(f"Hata: Kopyalama başarısız ({exc})")
        return False


def komut_tasi(args: list[str]) -> bool:
    if len(args) < 2:
        print("Kullanım: tasi <kaynak> <hedef>")
        return False
    kaynak, hedef = args[0], args[1]
    if not os.path.exists(kaynak):
        print(f"Hata: '{kaynak}' bulunamadı.")
        return False
    try:
        shutil.move(kaynak, hedef)
        print(f"Taşındı: {kaynak} -> {hedef}")
        return True
    except Exception as exc:
        print(f"Hata: Taşıma başarısız ({exc})")
        return False


def komut_sil(args: list[str]) -> bool:
    zorla = "zorla" in [komut_normallestir(a) for a in args]
    hedefler = [a for a in args if komut_normallestir(a) != "zorla"]
    if not hedefler:
        print("Kullanım: sil [zorla] <dosya_veya_klasor>")
        return False

    tum_basarili = True
    aktif_dizin = os.path.abspath(os.getcwd())

    for hedef in hedefler:
        if not os.path.exists(hedef):
            print(f"Hata: '{hedef}' bulunamadı.")
            tum_basarili = False
            continue

        if os.path.isdir(hedef):
            if yol_icinde_mi(aktif_dizin, hedef):
                print(f"Hata: Şu an '{hedef}' (veya alt klasörü) içindesiniz. Önce 'git geri' veya 'git' ile çıkın.")
                tum_basarili = False
                continue

        try:
            if os.path.isdir(hedef):
                if zorla:
                    shutil.rmtree(hedef)
                    print(f"Klasör silindi: {hedef}")
                else:
                    os.rmdir(hedef)
                    print(f"Boş klasör silindi: {hedef}")
            else:
                os.remove(hedef)
                print(f"Dosya silindi: {hedef}")
        except OSError as exc:
            print(f"Hata: '{hedef}' silinemedi ({exc}). Klasör doluysa 'sil zorla <klasor>' deneyin.")
            tum_basarili = False

    return tum_basarili


def _guvenli_yedek_adi(kaynak_tam: str) -> str:
    ham = os.path.basename(os.path.normpath(kaynak_tam))
    temiz = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", ham).strip(" .")
    return temiz or "yedek"


def komut_yedekle(args: list[str]) -> bool:
    if not args:
        print("Kullanım: yedekle <kaynak> [hedef_klasor]")
        return False

    kaynak = args[0]
    if not os.path.exists(kaynak):
        print(f"Hata: '{kaynak}' bulunamadı.")
        return False

    kaynak_tam = os.path.abspath(kaynak)
    if len(args) > 1:
        hedef_klasor = os.path.abspath(args[1])
        if os.path.exists(hedef_klasor) and not os.path.isdir(hedef_klasor):
            print(f"Hata: '{args[1]}' bir klasör değil.")
            return False
        try:
            os.makedirs(hedef_klasor, exist_ok=True)
        except OSError as exc:
            print(f"Hata: Hedef klasör oluşturulamadı ({exc})")
            return False
    else:
        hedef_klasor = os.path.dirname(kaynak_tam) or os.getcwd()

    temel_ad = _guvenli_yedek_adi(kaynak_tam)
    damga = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    arsiv_yolu = os.path.join(hedef_klasor, f"{temel_ad}_{damga}.zip")
    sayac = 1
    while os.path.exists(arsiv_yolu):
        arsiv_yolu = os.path.join(hedef_klasor, f"{temel_ad}_{damga}_{sayac}.zip")
        sayac += 1

    arsiv_norm = os.path.normcase(os.path.realpath(os.path.abspath(arsiv_yolu)))
    try:
        with zipfile.ZipFile(arsiv_yolu, "w", zipfile.ZIP_DEFLATED) as zf:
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
                        zf.write(tam, os.path.relpath(tam, taban))
                        yazilan_dosya += 1
                    if not alt_klasorler and yazilan_dosya == 0:
                        rel_klasor = os.path.relpath(r_kok, taban)
                        if rel_klasor and rel_klasor != ".":
                            zf.writestr(rel_klasor.replace("\\", "/").rstrip("/") + "/", "")
            else:
                zf.write(kaynak_tam, os.path.basename(kaynak_tam))

        boyut = os.path.getsize(arsiv_yolu)
        print(f"Yedek oluşturuldu: {arsiv_yolu} ({boyut_bicimle(boyut)})")
        return True
    except Exception as exc:
        if os.path.exists(arsiv_yolu):
            try:
                os.remove(arsiv_yolu)
            except OSError:
                pass
        print(f"Hata: Yedekleme başarısız ({exc})")
        return False


def komut_buyukler(args: list[str]) -> bool:
    yol = "."
    adet = 10

    if len(args) == 1:
        if os.path.exists(args[0]):
            yol = args[0]
        elif re.fullmatch(r"[+-]?\d+", args[0].strip()):
            adet = int(args[0].strip())
            if adet <= 0:
                print(f"Hata: Geçersiz adet: '{args[0]}'. Pozitif bir tam sayı girin.")
                return False
        else:
            yol = args[0]
    elif len(args) >= 2:
        yol = args[0]
        if not re.fullmatch(r"[+-]?\d+", args[1].strip()):
            print(f"Hata: Geçersiz adet: '{args[1]}'. Pozitif bir tam sayı girin.")
            return False
        adet = int(args[1].strip())
        if adet <= 0:
            print(f"Hata: Geçersiz adet: '{args[1]}'. Pozitif bir tam sayı girin.")
            return False

    if not os.path.exists(yol):
        print(f"Hata: '{yol}' bulunamadı.")
        return False
    if not os.path.isdir(yol):
        print(f"Hata: '{yol}' bir klasör değil.")
        return False

    atlanan = 0

    def _yuruyus_hatasi(_exc: OSError) -> None:
        nonlocal atlanan
        atlanan += 1

    kayitlar: list[tuple[int, str]] = []
    kok_tam = os.path.abspath(yol)
    for r_kok, _, dosyalar in os.walk(kok_tam, onerror=_yuruyus_hatasi):
        for d in dosyalar:
            tam = os.path.join(r_kok, d)
            try:
                boyut = os.path.getsize(tam)
            except OSError:
                atlanan += 1
                continue
            goreli = os.path.relpath(tam, kok_tam)
            kayitlar.append((boyut, goreli))

    kayitlar.sort(key=lambda oge: (-oge[0], tr_lower(oge[1])))
    secilenler = kayitlar[:adet]

    if not secilenler:
        print("Klasörde dosya bulunamadı.")
    else:
        for sira, (boyut, goreli) in enumerate(secilenler, 1):
            print(f"{sira:>2}. {boyut_bicimle(boyut):>10}  {goreli}")

    if atlanan > 0:
        print(f"Not: Erişim hatası nedeniyle {atlanan} öğe atlandı.")
    return True
