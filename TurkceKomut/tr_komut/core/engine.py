# -*- coding: utf-8 -*-
"""Komut yürütme motoru: tek komut yönlendirme, && / || / ; zincirleme, ham kabuk ve geçmiş/tekrar."""

from dataclasses import dataclass, field
import os
import shlex

from tr_komut import commands as _komutlar  # noqa: F401 - açık statik kayıt
from tr_komut.core.registry import KOMUT_KAYDI
from tr_komut.core.text import bom_temizle, komut_normallestir
from tr_komut.parser.lexer import parcala_girdi, zincir_bol
from tr_komut.platform.process import ham_kabuk_calistir

GECMIS_AZAMI_BOYUT = 200
_GECMIS_HARIC_ADLAR = ("gecmis", "tekrar")


@dataclass
class OturumDurumu:
    ham_kabuk_modu: bool = False
    gecmis: list[str] = field(default_factory=list)
    tekrar_derinligi: int = 0


OTURUM_DURUMU = OturumDurumu()


def ham_kabuk_modu_aktif_mi() -> bool:
    return OTURUM_DURUMU.ham_kabuk_modu


def ham_kabuk_modu_ayarla(aktif: bool) -> None:
    OTURUM_DURUMU.ham_kabuk_modu = bool(aktif)


def gecmis_temizle(oturum: OturumDurumu | None = None) -> None:
    durum = oturum if oturum is not None else OTURUM_DURUMU
    durum.gecmis.clear()


def _gecmise_kaydedilmeli_mi(satir: str, durum: OturumDurumu) -> bool:
    if not satir or durum.tekrar_derinligi > 0:
        return False
    if durum.ham_kabuk_modu:
        return komut_normallestir(satir) not in _GECMIS_HARIC_ADLAR
    adimlar = zincir_bol(satir)
    if not adimlar:
        return False
    for adim, _ in adimlar:
        temiz = adim.strip()
        if not temiz or temiz.startswith("!"):
            continue
        parcalar = parcala_girdi(temiz)
        if parcalar and komut_normallestir(parcalar[0]) in _GECMIS_HARIC_ADLAR:
            return False
    return True


def _gecmise_ekle(satir: str, durum: OturumDurumu) -> None:
    if not _gecmise_kaydedilmeli_mi(satir, durum):
        return
    durum.gecmis.append(satir)
    if len(durum.gecmis) > GECMIS_AZAMI_BOYUT:
        del durum.gecmis[:-GECMIS_AZAMI_BOYUT]


def komut_ham_kabuk(args: list[str] | None = None, durum: OturumDurumu | None = None) -> bool:
    del args
    hedef = durum if durum is not None else OTURUM_DURUMU
    hedef.ham_kabuk_modu = True
    print("Ham kabuk moduna geçildi. Türkçe moda dönmek için 'turkce', 'ham_kapat' veya 'cik' yazın.")
    return True


def komut_gecmis(args: list[str], durum: OturumDurumu | None = None) -> bool:
    hedef = durum if durum is not None else OTURUM_DURUMU
    if args and komut_normallestir(args[0]) == "temizle":
        hedef.gecmis.clear()
        print("Oturum geçmişi temizlendi.")
        return True

    adet = 20
    if args:
        aday = args[0].strip()
        if not (aday.isascii() and aday.isdigit()) or int(aday) <= 0:
            print(f"Hata: Geçersiz adet: '{args[0]}'. Pozitif tam sayı veya 'temizle' girin.")
            return False
        adet = int(aday)

    if not hedef.gecmis:
        print("Henüz kayıtlı komut geçmişi yok.")
        return True

    baslangic = max(0, len(hedef.gecmis) - adet)
    for numara in range(baslangic + 1, len(hedef.gecmis) + 1):
        print(f"{numara:>3}  {hedef.gecmis[numara - 1]}")
    return True


def _tekrar_yurut(args: list[str], durum: OturumDurumu) -> tuple[bool, bool]:
    if durum.tekrar_derinligi > 0:
        print("Hata: Özyinelemeli 'tekrar' çağrısı engellendi.")
        return True, False

    if not durum.gecmis:
        print("Hata: Tekrar edilecek komut geçmişi boş.")
        return True, False

    if not args:
        hedef_satir = durum.gecmis[-1]
    else:
        aday = args[0].strip()
        if not (aday.isascii() and aday.isdigit()):
            print(f"Hata: Geçersiz geçmiş numarası: '{args[0]}' (1-{len(durum.gecmis)} arası olmalı).")
            return True, False
        numara = int(aday)
        if not (1 <= numara <= len(durum.gecmis)):
            print(f"Hata: Geçmiş numarası aralık dışında: {numara} (1-{len(durum.gecmis)} arası olmalı).")
            return True, False
        hedef_satir = durum.gecmis[numara - 1]

    print(f"Tekrar ediliyor: {hedef_satir}")
    durum.tekrar_derinligi += 1
    try:
        return _satir_yurut(hedef_satir, durum, kaydet=False)
    finally:
        durum.tekrar_derinligi -= 1


def komut_tekrar(args: list[str], durum: OturumDurumu | None = None) -> bool:
    hedef = durum if durum is not None else OTURUM_DURUMU
    _, basarili = _tekrar_yurut(args, hedef)
    return basarili


KOMUT_KAYDI.isleyici_bagla("ham_kabuk", komut_ham_kabuk)
KOMUT_KAYDI.isleyici_bagla("gecmis", komut_gecmis)
KOMUT_KAYDI.isleyici_bagla("tekrar", komut_tekrar)


def _zincir_veya_boru_iceriyor_mu(satir: str) -> bool:
    aktif_tirnak: str | None = None
    i = 0
    n = len(satir)
    while i < n:
        ch = satir[i]
        if ch in ('"', "'"):
            if aktif_tirnak is None:
                aktif_tirnak = ch
            elif aktif_tirnak == ch:
                aktif_tirnak = None
            i += 1
            continue
        if aktif_tirnak is None:
            if satir[i:i + 2] in ("&&", "||") or ch in (";", "|", "&", ">", "<"):
                return True
        i += 1
    return False


def _ham_cd_isle(satir: str) -> tuple[bool, bool]:
    """Ham kabuk modunda tek başına `cd` komutunu ana süreçte senkronize eder."""
    if _zincir_veya_boru_iceriyor_mu(satir):
        return False, False

    try:
        lexer = shlex.shlex(satir, posix=False)
        lexer.whitespace_split = True
        lexer.commenters = ""
        parcalar = list(lexer)
    except ValueError:
        parcalar = satir.split()

    if not parcalar or parcalar[0].lower() != "cd":
        return False, False

    argumanlar = parcalar[1:]
    if os.name == "nt" and argumanlar and argumanlar[0].lower() == "/d":
        argumanlar = argumanlar[1:]

    if not argumanlar:
        if os.name == "nt":
            print(os.getcwd())
            return True, True
        hedef = os.path.expanduser("~")
    else:
        hedef = " ".join(argumanlar).strip()
        if len(hedef) >= 2 and (
            (hedef[0] == '"' and hedef[-1] == '"')
            or (hedef[0] == "'" and hedef[-1] == "'")
        ):
            hedef = hedef[1:-1]
        hedef = os.path.expanduser(hedef)

    try:
        os.chdir(hedef)
        print(os.getcwd())
        return True, True
    except FileNotFoundError:
        print(f"Hata: '{hedef}' adlı klasör bulunamadı.")
        return True, False
    except NotADirectoryError:
        print(f"Hata: '{hedef}' bir klasör değil.")
        return True, False
    except PermissionError:
        print(f"Hata: '{hedef}' klasörüne geçiş izni yok.")
        return True, False
    except OSError as exc:
        print(f"Hata: '{hedef}' dizinine geçilemedi ({exc}).")
        return True, False


def tek_komutu_calistir(parcalar: list[str]) -> tuple[bool, bool]:
    if not parcalar:
        return True, True

    tanim = KOMUT_KAYDI.bul(parcalar[0])
    if tanim is None:
        print(f"Tanınmayan komut: '{parcalar[0]}'. Komutları görmek için 'yardim' yazabilirsiniz.")
        return True, False

    if tanim.oturumu_kapatir:
        return False, True

    if tanim.isleyici is None:
        print(f"Hata: '{parcalar[0]}' komutu için işleyici kayıtlı değil.")
        return True, False

    return True, bool(tanim.isleyici(parcalar[1:]))


def _adimi_calistir(adim: str, durum: OturumDurumu) -> tuple[bool, bool]:
    temiz = adim.strip()
    if not temiz:
        return True, True

    if temiz.startswith("!"):
        ham_komut = temiz[1:].strip()
        if not ham_komut:
            print("Kullanım: !<sistem_komutu> (ör. !echo merhaba veya !dir | findstr py)")
            return True, False
        kod = ham_kabuk_calistir(ham_komut)
        return True, kod == 0

    parcalar = parcala_girdi(temiz)
    if parcalar:
        tanim = KOMUT_KAYDI.bul(parcalar[0])
        if tanim is not None:
            if tanim.ad == "ham_kabuk":
                return True, komut_ham_kabuk(parcalar[1:], durum=durum)
            if tanim.ad == "gecmis":
                return True, komut_gecmis(parcalar[1:], durum=durum)
            if tanim.ad == "tekrar":
                return _tekrar_yurut(parcalar[1:], durum)
    return tek_komutu_calistir(parcalar)


def _satir_yurut(satir: str, durum: OturumDurumu, kaydet: bool = True) -> tuple[bool, bool]:
    temiz = bom_temizle(satir).strip()
    if not temiz:
        return True, True

    if durum.ham_kabuk_modu:
        norm = komut_normallestir(temiz)
        if norm in ("turkce", "ham_kapat", "cik"):
            durum.ham_kabuk_modu = False
            print("Türkçe komut moduna dönüldü.")
            return True, True
        if norm in ("cikis", "kapat", "exit", "quit"):
            durum.ham_kabuk_modu = False
            return False, True

        if kaydet:
            _gecmise_ekle(temiz, durum)

        cd_yakalandi, cd_basarili = _ham_cd_isle(temiz)
        if cd_yakalandi:
            return True, cd_basarili

        kod = ham_kabuk_calistir(temiz)
        return True, kod == 0

    if kaydet:
        _gecmise_ekle(temiz, durum)

    onceki_basarili = True
    onceki_ayirici: str | None = None

    for adim, ayirici in zincir_bol(temiz):
        if onceki_ayirici == "&&" and not onceki_basarili:
            onceki_ayirici = ayirici
            continue
        if onceki_ayirici == "||" and onceki_basarili:
            onceki_ayirici = ayirici
            continue

        devam, basarili = _adimi_calistir(adim, durum)
        if not devam:
            return False, True

        onceki_basarili = basarili
        onceki_ayirici = ayirici

    return True, onceki_basarili


def satiri_isle(satir: str, oturum: OturumDurumu | None = None) -> bool:
    durum = oturum if oturum is not None else OTURUM_DURUMU
    devam, _ = _satir_yurut(satir, durum, kaydet=True)
    return devam
