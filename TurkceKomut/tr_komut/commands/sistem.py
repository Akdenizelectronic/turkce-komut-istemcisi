# -*- coding: utf-8 -*-
"""Sistem, disk, süreç, yetki, kimlik ve yardım komutları."""

import os
import platform
import shutil

from tr_komut.core.registry import yardim_metni_olustur
from tr_komut.core.text import komut_normallestir
from tr_komut.platform import disk_suruculerini_bul
from tr_komut.platform.process import aktif_kullanici_adi, sis_calistir


def komut_yardim(args: list[str] | None = None) -> bool:
    del args
    print(yardim_metni_olustur())
    return True


def komut_gorevler(args: list[str] | None = None) -> bool:
    del args
    if os.name == "nt":
        kod, out, err = sis_calistir(["tasklist"])
    else:
        kod, out, err = sis_calistir(["ps", "aux"])
    print((out or err).strip())
    return kod == 0


def komut_durdur(args: list[str]) -> bool:
    if not args:
        print("Kullanım: durdur <program_veya_pid>")
        return False
    hedef = args[0]
    if os.name == "nt":
        if hedef.isdigit():
            kod, out, err = sis_calistir(["taskkill", "/PID", hedef, "/F"])
        else:
            kod, out, err = sis_calistir(["taskkill", "/IM", hedef, "/F"])
    else:
        kod, out, err = sis_calistir(["kill", hedef])
    print((out or err).strip() or "İşlem gönderildi.")
    return kod == 0


def komut_sistem_bilgi(args: list[str] | None = None) -> bool:
    del args
    print(f"Sistem: {platform.system()} {platform.release()} ({platform.version()})")
    print(f"Mimari: {platform.machine()}")
    print(f"Bilgisayar Adı: {platform.node()}")
    if os.name == "nt":
        _, out, _ = sis_calistir(["systeminfo"])
        for satir in out.splitlines()[:12]:
            print(satir)
    return True


def komut_disk_durumu(args: list[str] | None = None) -> bool:
    del args
    gib = 1024 ** 3
    satirlar: list[str] = []
    for yol in disk_suruculerini_bul():
        try:
            kullanim = shutil.disk_usage(yol)
        except OSError:
            continue
        toplam_gb = kullanim.total / gib
        kullanilan_gb = kullanim.used / gib
        bos_gb = kullanim.free / gib
        yuzde = (kullanim.used / kullanim.total * 100.0) if kullanim.total else 0.0
        satirlar.append(
            f"{yol:<8} {toplam_gb:>8.2f} GB  {kullanilan_gb:>10.2f} GB  {bos_gb:>8.2f} GB  %{yuzde:>5.1f}"
        )

    if not satirlar:
        print("Hata: Disk bilgisi okunamadı.")
        return False

    print(f"{'Sürücü':<8} {'Toplam':>11}  {'Kullanılan':>13}  {'Boş':>11}  {'Doluluk':>6}")
    for s in satirlar:
        print(s)
    return True


def komut_klasor_boyutu(args: list[str]) -> bool:
    hedef = args[0] if args else "."
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return False
    if os.name != "nt":
        kod, out, err = sis_calistir(["du", "-sh", hedef])
        print((out or err).strip())
        return kod == 0
    toplam = 0
    if os.path.isfile(hedef):
        try:
            toplam = os.path.getsize(hedef)
        except OSError:
            toplam = 0
    else:
        for r_kok, _, dosyalar in os.walk(hedef):
            for d in dosyalar:
                try:
                    toplam += os.path.getsize(os.path.join(r_kok, d))
                except OSError:
                    pass
    mb = toplam / (1024 * 1024)
    print(f"{hedef}: {mb:.2f} MB ({toplam} bayt)")
    return True


def komut_izin_ver(args: list[str]) -> bool:
    if not args:
        print("Kullanım: izin_ver [calistir] <dosya_adi>")
        return False
    kalan = [a for a in args if komut_normallestir(a) != "calistir"]
    if not kalan:
        print("Kullanım: izin_ver [calistir] <dosya_adi>")
        return False
    hedef = kalan[0]
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return False
    if os.name != "nt":
        kod, out, err = sis_calistir(["chmod", "+x", hedef])
        print((out or err).strip() or f"Çalıştırma izni verildi: {hedef}")
        return kod == 0
    kullanici = aktif_kullanici_adi()
    if not kullanici:
        print("Hata: Geçerli kullanıcı adı belirlenemedi.")
        return False
    kod, out, err = sis_calistir(["icacls", hedef, "/grant", f"{kullanici}:RX"])
    print((out or err).strip())
    return kod == 0


def komut_kimim(args: list[str] | None = None) -> bool:
    del args
    print(aktif_kullanici_adi() or "(bilinmiyor)")
    return True
