# -*- coding: utf-8 -*-
"""Metin işleme, arama, dosya türü ve Base64 komutları."""

import base64
import binascii
import codecs
from collections import Counter
import os
import re
import tempfile

from tr_komut.core.text import boyut_bicimle, komut_normallestir, tr_lower
from tr_komut.platform.process import sis_calistir

DOSYA_TURU_ORNEK_BOYUTU = 4096


def komut_oku(args: list[str]) -> bool:
    if not args:
        print("Kullanım: oku <dosya_adi>")
        return False
    try:
        with open(args[0], "r", encoding="utf-8", errors="replace") as f:
            print(f.read(), end="")
        print()
        return True
    except FileNotFoundError:
        print(f"Hata: '{args[0]}' bulunamadı.")
        return False
    except Exception as exc:
        print(f"Hata: '{args[0]}' okunamadı ({exc})")
        return False


def komut_basi_sonu(args: list[str], mod: str) -> bool:
    adet = 10
    kalan = list(args)
    if kalan and kalan[0].isdigit():
        adet = int(kalan[0])
        kalan = kalan[1:]
    if not kalan:
        print(f"Kullanım: {mod} [satir_sayisi] <dosya_adi>")
        return False
    try:
        with open(kalan[0], "r", encoding="utf-8", errors="replace") as f:
            satirlar = f.readlines()
        if adet == 0:
            secilen = []
        elif mod == "basi":
            secilen = satirlar[:adet]
        else:
            secilen = satirlar[-adet:]
        print("".join(secilen), end="")
        if secilen and not secilen[-1].endswith("\n"):
            print()
        return True
    except FileNotFoundError:
        print(f"Hata: '{kalan[0]}' bulunamadı.")
        return False
    except Exception as exc:
        print(f"Hata: '{kalan[0]}' okunamadı ({exc})")
        return False


def komut_basi(args: list[str]) -> bool:
    return komut_basi_sonu(args, "basi")


def komut_sonu(args: list[str]) -> bool:
    return komut_basi_sonu(args, "sonu")


def komut_bul_dosya(args: list[str]) -> bool:
    if not args:
        print('Kullanım: bul_dosya [isim] "<desen>" [klasor]')
        return False
    kalan = list(args)
    if komut_normallestir(kalan[0]) == "isim":
        kalan = kalan[1:]
    if not kalan:
        print('Kullanım: bul_dosya isim "<desen>"')
        return False
    desen = kalan[0]
    kok = kalan[1] if len(kalan) > 1 else "."
    if not os.path.exists(kok):
        print(f"Hata: '{kok}' bulunamadı.")
        return False
    desen_kucuk = tr_lower(desen)
    regex_desen = re.compile("^" + re.escape(desen_kucuk).replace(r"\*", ".*").replace(r"\?", ".") + "$")
    for r_kok, _, dosyalar in os.walk(kok):
        for d in dosyalar:
            if regex_desen.match(tr_lower(d)):
                print(os.path.join(r_kok, d))
    return True


def komut_icinde_ara(args: list[str]) -> bool:
    if len(args) < 2:
        print('Kullanım: icinde_ara "<ifade>" <dosya_veya_klasor>')
        return False
    ifade, hedef = args[0], args[1]
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return False

    tek_dosya = not os.path.isdir(hedef)
    dosyalar: list[str] = []
    if os.path.isdir(hedef):
        for r_kok, _, d_listesi in os.walk(hedef):
            for d in d_listesi:
                dosyalar.append(os.path.join(r_kok, d))
    else:
        dosyalar.append(hedef)

    for dosya in dosyalar:
        try:
            with open(dosya, "r", encoding="utf-8", errors="replace") as f:
                for no, satir in enumerate(f, 1):
                    if ifade in satir:
                        print(f"{dosya}:{no}: {satir.rstrip()}")
        except (OSError, UnicodeDecodeError) as exc:
            if tek_dosya:
                print(f"Hata: '{dosya}' okunamadı ({exc})")
                return False
    return True


def komut_sirala(args: list[str]) -> bool:
    if not args:
        print("Kullanım: sirala <dosya_adi>")
        return False
    try:
        with open(args[0], "r", encoding="utf-8", errors="replace") as f:
            satirlar = [s.rstrip("\r\n") for s in f.readlines()]
        for s in sorted(satirlar):
            print(s)
        return True
    except FileNotFoundError:
        print(f"Hata: '{args[0]}' bulunamadı.")
        return False
    except Exception as exc:
        print(f"Hata: '{args[0]}' sıralanamadı ({exc})")
        return False


def komut_benzersiz(args: list[str]) -> bool:
    if not args:
        print("Kullanım: benzersiz <dosya_adi>")
        return False
    try:
        with open(args[0], "r", encoding="utf-8", errors="replace") as f:
            satirlar = [s.rstrip("\r\n") for s in f.readlines()]
        gorulen = set()
        for s in satirlar:
            if s not in gorulen:
                gorulen.add(s)
                print(s)
        return True
    except FileNotFoundError:
        print(f"Hata: '{args[0]}' bulunamadı.")
        return False
    except Exception as exc:
        print(f"Hata: '{args[0]}' işlenemedi ({exc})")
        return False


def komut_say(args: list[str]) -> bool:
    if not args:
        print("Kullanım: say <dosya_adi>")
        return False
    try:
        with open(args[0], "r", encoding="utf-8", errors="replace") as f:
            icerik = f.read()
        satir_sayisi = len(icerik.splitlines())
        kelime_sayisi = len(icerik.split())
        karakter_sayisi = len(icerik)
        print(f"Satır: {satir_sayisi} | Kelime: {kelime_sayisi} | Karakter: {karakter_sayisi}")
        return True
    except FileNotFoundError:
        print(f"Hata: '{args[0]}' bulunamadı.")
        return False
    except Exception as exc:
        print(f"Hata: '{args[0]}' sayılamadı ({exc})")
        return False


def _utf8_metin_mi(veri: bytes, dosya_sonu_mu: bool) -> bool:
    if b"\x00" in veri:
        return False
    cozucu = codecs.getincrementaldecoder("utf-8")(errors="strict")
    try:
        cozucu.decode(veri, final=dosya_sonu_mu)
        return True
    except UnicodeDecodeError:
        return False


def komut_dosya_turu(args: list[str]) -> bool:
    if not args:
        print("Kullanım: dosya_turu <dosya_adi>")
        return False
    hedef = args[0]
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return False
    if os.path.isdir(hedef):
        print("Klasör (dizin)")
        return True
    if os.name != "nt":
        kod, out, err = sis_calistir(["file", hedef])
        print((out or err).strip())
        return kod == 0
    try:
        with open(hedef, "rb") as f:
            ornek = f.read(DOSYA_TURU_ORNEK_BOYUTU + 1)
        dosya_sonu_mu = len(ornek) <= DOSYA_TURU_ORNEK_BOYUTU
        bas = ornek[:DOSYA_TURU_ORNEK_BOYUTU]
        if bas.startswith(b"MZ"):
            tanim = "Windows çalıştırılabilir dosyası (.exe / .dll)"
        elif bas.startswith(b"PK\x03\x04"):
            tanim = "ZIP / sıkıştırılmış arşiv veya ofis belgesi"
        elif bas.startswith(b"%PDF"):
            tanim = "PDF belgesi"
        elif _utf8_metin_mi(bas, dosya_sonu_mu=dosya_sonu_mu):
            tanim = "Metin tabanlı dosya (UTF-8 / ASCII)"
        else:
            tanim = f"İkili (binary) dosya (ilk baytlar: {bas[:8].hex(' ')})"
        uzanti = os.path.splitext(hedef)[1] or "(uzantısız)"
        print(f"{hedef} -> {tanim} | Uzantı: {uzanti}")
        return True
    except Exception as exc:
        print(f"Hata: {exc}")
        return False


def komut_coz_base64(args: list[str]) -> bool:
    if not args:
        print("Kullanım: coz_base64 <dosya_veya_metin>")
        return False
    hedef = args[0]
    try:
        if os.path.exists(hedef):
            if os.path.isdir(hedef):
                print(f"Hata: '{hedef}' bir klasör; Base64 çözmek için dosya veya metin verin.")
                return False
            with open(hedef, "r", encoding="utf-8", errors="replace") as f:
                ham = "".join(f.read().split())
        else:
            ham = "".join(hedef.split())
        if not ham:
            print("Hata: Geçersiz Base64 verisi (boş girdi).")
            return False
        cozulen = base64.b64decode(ham, validate=True)
        print(cozulen.decode("utf-8", errors="replace"))
        return True
    except (binascii.Error, ValueError) as exc:
        print(f"Hata: Geçersiz Base64 verisi ({exc})")
        return False
    except OSError as exc:
        print(f"Hata: Base64 dosyası okunamadı ({exc})")
        return False


def komut_degistir(args: list[str]) -> bool:
    onizle = any(komut_normallestir(a) == "--onizle" for a in args)
    kalan = [a for a in args if komut_normallestir(a) != "--onizle"]
    if len(kalan) < 3:
        print("Kullanım: degistir <dosya> <eski> <yeni> [--onizle]")
        return False

    dosya, eski, yeni = kalan[0], kalan[1], kalan[2]
    if eski == "":
        print("Hata: Aranacak ifade (<eski>) boş olamaz.")
        return False
    if not os.path.exists(dosya):
        print(f"Hata: '{dosya}' bulunamadı.")
        return False
    if os.path.isdir(dosya):
        print(f"Hata: '{dosya}' bir klasör; metin dosyası belirtin.")
        return False

    try:
        with open(dosya, "rb") as f:
            ham = f.read()
    except OSError as exc:
        print(f"Hata: '{dosya}' okunamadı ({exc})")
        return False

    if b"\x00" in ham:
        print(f"Hata: '{dosya}' ikili (binary) dosya olduğu için değiştirme engellendi.")
        return False

    try:
        icerik = ham.decode("utf-8")
    except UnicodeDecodeError:
        print(f"Hata: '{dosya}' geçerli UTF-8 metin dosyası değil; değiştirme engellendi.")
        return False

    toplam = icerik.count(eski)
    if toplam == 0:
        print(f"Eşleşme bulunamadı; '{dosya}' değiştirilmedi.")
        return True

    if onizle:
        etkilenen_satirlar: list[int] = []
        konum = 0
        while True:
            indeks = icerik.find(eski, konum)
            if indeks == -1:
                break
            satir_no = icerik.count("\n", 0, indeks) + 1
            if not etkilenen_satirlar or etkilenen_satirlar[-1] != satir_no:
                etkilenen_satirlar.append(satir_no)
            konum = indeks + len(eski)
        print(f"Önizleme: '{dosya}' içinde {toplam} eşleşme bulundu (dosya değiştirilmedi).")
        print("Etkilenecek satırlar: " + ", ".join(str(no) for no in etkilenen_satirlar))
        return True

    yeni_icerik = icerik.replace(eski, yeni)
    ust_dizin = os.path.dirname(os.path.abspath(dosya)) or "."
    gecici_yol: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=ust_dizin,
            prefix=".tr_degistir_",
            delete=False,
        ) as gecici_dosya:
            gecici_yol = gecici_dosya.name
            gecici_dosya.write(yeni_icerik.encode("utf-8"))
        os.replace(gecici_yol, dosya)
        gecici_yol = None
        print(f"Değiştirildi: '{dosya}' içinde {toplam} eşleşme güncellendi.")
        return True
    except OSError as exc:
        print(f"Hata: '{dosya}' güncellenemedi ({exc})")
        return False
    finally:
        if gecici_yol and os.path.exists(gecici_yol):
            try:
                os.remove(gecici_yol)
            except OSError:
                pass


def komut_ozet(args: list[str]) -> bool:
    hedef = args[0] if args else "."
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return False

    if os.path.isfile(hedef):
        try:
            boyut = os.path.getsize(hedef)
            with open(hedef, "rb") as f:
                ham = f.read()
        except OSError as exc:
            print(f"Hata: '{hedef}' okunamadı ({exc})")
            return False

        metin_mi = _utf8_metin_mi(ham, dosya_sonu_mu=True)
        print(f"Dosya: {hedef}")
        print(f"Boyut: {boyut_bicimle(boyut)} ({boyut} bayt)")
        if metin_mi:
            icerik = ham.decode("utf-8")
            print("Tür:   Metin (UTF-8)")
            print(
                f"Satır: {len(icerik.splitlines())} | "
                f"Kelime: {len(icerik.split())} | "
                f"Karakter: {len(icerik)}"
            )
        else:
            print("Tür:   İkili (binary)")
        return True

    dosya_sayisi = 0
    klasor_sayisi = 0
    toplam_boyut = 0
    atlanan = 0
    uzantilar: Counter[str] = Counter()

    def _yuruyus_hatasi(_exc: OSError) -> None:
        nonlocal atlanan
        atlanan += 1

    for r_kok, alt_klasorler, dosyalar in os.walk(hedef, onerror=_yuruyus_hatasi):
        klasor_sayisi += len(alt_klasorler)
        for d in dosyalar:
            dosya_sayisi += 1
            uzanti = tr_lower(os.path.splitext(d)[1]) or "(uzantısız)"
            uzantilar[uzanti] += 1
            try:
                toplam_boyut += os.path.getsize(os.path.join(r_kok, d))
            except OSError:
                atlanan += 1

    print(f"Klasör: {hedef}")
    print(
        f"Dosya: {dosya_sayisi} | Alt klasör: {klasor_sayisi} | "
        f"Toplam boyut: {boyut_bicimle(toplam_boyut)} ({toplam_boyut} bayt)"
    )
    en_yaygin = uzantilar.most_common(5)
    if en_yaygin:
        dagilim = ", ".join(f"{uz} ({adet})" for uz, adet in en_yaygin)
        print(f"En yaygın uzantılar: {dagilim}")
    if atlanan > 0:
        print(f"Not: Erişim hatası nedeniyle {atlanan} öğe atlandı.")
    return True
