# -*- coding: utf-8 -*-
"""Alt süreç yürütme, çıktı kodlaması çözümleme, yol/kullanıcı ve konsol UTF-8 yardımcıları."""

import getpass
import os
import subprocess
import sys

from tr_komut.core.text import satir_sonu_normallestir
from tr_komut.platform import (
    konsol_kod_sayfasi_utf8_yap,
    windows_kod_sayfalarini_al,
)

VARSAYILAN_KOMUT_ZAMAN_ASIMI = 30
VARSAYILAN_INDIRME_ZAMAN_ASIMI = 30

_TURKCE_HARFLER = set("çğıİöşüÇĞÖŞÜ")
_BOZUK_KODLAMA_KARAKTERLERI = set("■¦‡€˜÷²³º\xad§Ÿ”šÌ")


def _turkce_kodlama_skoru(metin: str) -> int:
    skor = 0
    for ch in metin:
        if ch in _TURKCE_HARFLER:
            skor += 3
        elif ch.isalpha():
            skor += 1
        elif ch in _BOZUK_KODLAMA_KARAKTERLERI:
            skor -= 5
        elif ord(ch) < 32 and ch not in ("\r", "\n", "\t"):
            skor -= 5
    return skor


def _kod_sayfasi_adaylari() -> list[str]:
    adaylar = list(windows_kod_sayfalarini_al()) if os.name == "nt" else []
    for varsayilan in ("cp857", "cp1254"):
        if varsayilan not in adaylar:
            adaylar.append(varsayilan)
    return adaylar


def alt_surec_metin_coz(veri: bytes) -> str:
    """Alt süreç ham bayt çıktısını UTF-8, CP857 ve CP1254 önceliğiyle çözer."""
    if not veri:
        return ""
    if veri.startswith(b"\xef\xbb\xbf"):
        return satir_sonu_normallestir(veri.decode("utf-8-sig", errors="replace"))
    if veri.startswith((b"\xff\xfe", b"\xfe\xff")):
        return satir_sonu_normallestir(veri.decode("utf-16", errors="replace"))

    try:
        return satir_sonu_normallestir(veri.decode("utf-8"))
    except UnicodeDecodeError:
        pass

    adaylar = _kod_sayfasi_adaylari()
    en_iyi_metin: str | None = None
    en_iyi_skor: tuple[int, int] | None = None

    for oncelik, kodlama in enumerate(adaylar):
        try:
            cozulen = veri.decode(kodlama)
        except (UnicodeDecodeError, LookupError):
            continue
        skor = (_turkce_kodlama_skoru(cozulen), -oncelik)
        if en_iyi_skor is None or skor > en_iyi_skor:
            en_iyi_skor = skor
            en_iyi_metin = cozulen

    if en_iyi_metin is not None:
        return satir_sonu_normallestir(en_iyi_metin)

    yedek = adaylar[0] if adaylar else "utf-8"
    return satir_sonu_normallestir(veri.decode(yedek, errors="replace"))


def konsol_utf8_ayarla() -> None:
    """Windows konsol kod sayfasını ve Python standart akışlarını UTF-8'e yapılandırır."""
    if os.name == "nt":
        konsol_kod_sayfasi_utf8_yap()

    for akis in (sys.stdout, sys.stderr, sys.stdin):
        if akis is not None and hasattr(akis, "reconfigure"):
            try:
                akis.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def aktif_kullanici_adi() -> str:
    """Geçerli kullanıcı adını OSError fırlatmadan güvenli biçimde döndürür."""
    ad = os.environ.get("USERNAME") or os.environ.get("USER")
    if ad:
        return ad
    try:
        ad = getpass.getuser()
        if ad:
            return ad
    except Exception:
        pass
    if hasattr(os, "getlogin"):
        try:
            ad = os.getlogin()
            if ad:
                return ad
        except OSError:
            pass
    return ""


def yol_icinde_mi(ic_yol: str, dis_yol: str) -> bool:
    """ic_yol'un dis_yol ile aynı veya onun alt yolu olup olmadığını güvenli biçimde denetler."""
    ic_norm = os.path.normcase(os.path.realpath(os.path.abspath(ic_yol)))
    dis_norm = os.path.normcase(os.path.realpath(os.path.abspath(dis_yol)))
    try:
        return os.path.commonpath([dis_norm, ic_norm]) == dis_norm
    except ValueError:
        return False


def sis_calistir(
    komut_listesi: list[str],
    etkilesimli: bool = False,
    zaman_asimi: float | None = VARSAYILAN_KOMUT_ZAMAN_ASIMI,
) -> tuple[int, str, str]:
    if not komut_listesi:
        return 1, "", "Boş sistem komutu."
    try:
        if etkilesimli:
            kod = subprocess.call(komut_listesi)
            return kod, "", ""
        sonuc = subprocess.run(
            komut_listesi,
            capture_output=True,
            timeout=zaman_asimi,
        )
        out = alt_surec_metin_coz(sonuc.stdout)
        err = alt_surec_metin_coz(sonuc.stderr)
        return sonuc.returncode, out, err
    except subprocess.TimeoutExpired:
        return 1, "", f"Komut zaman aşımına uğradı ({zaman_asimi} sn): {komut_listesi[0]}"
    except FileNotFoundError:
        return 1, "", f"Sistem komutu bulunamadı: {komut_listesi[0]}"
    except OSError as exc:
        return 1, "", str(exc)
    except Exception as exc:
        return 1, "", str(exc)


def ham_kabuk_calistir(komut_metni: str) -> int:
    """Kullanıcının açıkça istediği ham sistem komutunu işletim sistemi kabuğunda çalıştırır."""
    temiz = komut_metni.strip()
    if not temiz:
        print("Kullanım: !<sistem_komutu> (ör. !echo merhaba)")
        return 1

    if os.name == "nt":
        kabuk = os.environ.get("COMSPEC") or "cmd.exe"
        komut_listesi = [kabuk, "/d", "/c", temiz]
    else:
        kabuk = os.environ.get("SHELL") or "/bin/sh"
        komut_listesi = [kabuk, "-c", temiz]

    surec: subprocess.Popen[bytes] | None = None
    try:
        surec = subprocess.Popen(
            komut_listesi,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        ham_out, ham_err = surec.communicate()
        out = alt_surec_metin_coz(ham_out)
        err = alt_surec_metin_coz(ham_err)
        if out:
            print(out, end="" if out.endswith("\n") else "\n")
        if err:
            print(err, end="" if err.endswith("\n") else "\n", file=sys.stderr)
        return int(surec.returncode if surec.returncode is not None else 1)
    except KeyboardInterrupt:
        if surec is not None and surec.poll() is None:
            try:
                surec.terminate()
                surec.wait(timeout=2)
            except Exception:
                try:
                    surec.kill()
                except Exception:
                    pass
        print("\n^C (Ham komut durduruldu)")
        return 130
    except FileNotFoundError:
        print(f"Hata: Sistem kabuğu bulunamadı: {kabuk}")
        return 127
    except OSError as exc:
        print(f"Hata: Ham komut çalıştırılamadı ({exc})")
        return 1
