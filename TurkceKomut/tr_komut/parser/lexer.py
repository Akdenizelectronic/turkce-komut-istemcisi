# -*- coding: utf-8 -*-
"""Komut zinciri, bitişik komut ve tırnaklı argüman ayrıştırıcısı."""

import re
import shlex
import unicodedata

from tr_komut.core.registry import KOMUT_KAYDI
from tr_komut.core.text import bom_temizle, komut_normallestir

_BITISIK_AYIRICILAR = ("(", '"', "'", ".", "/", "\\")


def zincir_bol(satir: str) -> list[tuple[str, str | None]]:
    satir = bom_temizle(satir)
    parcalar: list[tuple[str, str | None]] = []
    tampon: list[str] = []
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
            tampon.append(ch)
            i += 1
            continue

        if aktif_tirnak is None:
            if satir[i:i + 2] == "&&":
                metin = "".join(tampon).strip()
                if metin:
                    parcalar.append((metin, "&&"))
                tampon = []
                i += 2
                continue
            if satir[i:i + 2] == "||":
                metin = "".join(tampon).strip()
                if metin:
                    parcalar.append((metin, "||"))
                tampon = []
                i += 2
                continue
            if ch == ";":
                metin = "".join(tampon).strip()
                if metin:
                    parcalar.append((metin, ";"))
                tampon = []
                i += 1
                continue

        tampon.append(ch)
        i += 1

    son = "".join(tampon).strip()
    if son:
        parcalar.append((son, None))
    return parcalar


def _dis_parantez_cift_mi(metin: str) -> bool:
    if len(metin) < 2 or not (metin.startswith("(") and metin.endswith(")")):
        return False
    derinlik = 0
    for indeks, ch in enumerate(metin):
        if ch == "(":
            derinlik += 1
        elif ch == ")":
            derinlik -= 1
            if derinlik < 0:
                return False
            if derinlik == 0 and indeks != len(metin) - 1:
                return False
    return derinlik == 0


def _eksik_tirnagi_kapat(satir: str) -> str:
    aktif_tirnak: str | None = None
    for ch in satir:
        if ch in ('"', "'"):
            if aktif_tirnak is None:
                aktif_tirnak = ch
            elif aktif_tirnak == ch:
                aktif_tirnak = None
    if aktif_tirnak is not None:
        return satir + aktif_tirnak
    return satir


def bitisik_komutu_ayir(satir: str) -> str:
    satir = unicodedata.normalize("NFC", bom_temizle(satir).strip())
    if not satir:
        return ""

    parcalar = satir.split(None, 1)
    ilk_parca = parcalar[0]
    kalan_satir = parcalar[1] if len(parcalar) > 1 else ""

    ilk_norm = komut_normallestir(ilk_parca)
    bilinen_normlar = KOMUT_KAYDI.bilinen_normlar()
    if ilk_norm in bilinen_normlar:
        return satir

    adaylar = sorted(
        (k for k in bilinen_normlar if k != "?"),
        key=len,
        reverse=True,
    )
    for k in adaylar:
        if len(ilk_parca) > len(k) and komut_normallestir(ilk_parca[:len(k)]) == k:
            sonraki_ch = ilk_parca[len(k)]
            # Harf, rakam veya alt çizgi ile devam eden kelimeleri (ör. "silah", "github") bölme
            if sonraki_ch not in _BITISIK_AYIRICILAR:
                continue

            if sonraki_ch == "(":
                kalan_tam = satir[len(k):].lstrip()
                if _dis_parantez_cift_mi(kalan_tam):
                    ic = kalan_tam[1:-1].strip()
                    return f"{k} {ic}".strip()

            ilk_parca_kalan = ilk_parca[len(k):]
            kalan = f"{ilk_parca_kalan} {kalan_satir}".strip()
            if _dis_parantez_cift_mi(kalan):
                kalan = kalan[1:-1].strip()
            return f"{k} {kalan}".strip()

    return satir


def parcala_girdi(satir: str) -> list[str]:
    satir = bom_temizle(satir).strip()
    if not satir:
        return []

    satir = bitisik_komutu_ayir(satir)
    if not satir:
        return []

    satir = _eksik_tirnagi_kapat(satir)

    try:
        lexer = shlex.shlex(satir, posix=False)
        lexer.whitespace_split = True
        lexer.commenters = ""
        ham_parcalar = list(lexer)
    except ValueError:
        return satir.split()

    temiz_parcalar = []
    for token in ham_parcalar:
        m = re.match(r'^"([^"]*)"(.+)$', token) or re.match(r"^'([^']*)'(.+)$", token)
        if m:
            icerik, fazla = m.group(1), m.group(2)
            print(f"Uyarı: Tırnak kapandıktan sonraki '{fazla}' karakteri ayrı/fazla algılandı.")
            temiz_parcalar.append(icerik)
            temiz_parcalar.append(fazla)
            continue

        if len(token) >= 2 and (
            (token[0] == '"' and token[-1] == '"')
            or (token[0] == "'" and token[-1] == "'")
        ):
            token = token[1:-1]

        temiz_parcalar.append(token)

    return temiz_parcalar
