# -*- coding: utf-8 -*-
"""Türkçe uyumlu metin, büyük/küçük harf ve UTF-8/BOM yardımcıları."""

import unicodedata

_TR_ASCII_CEVIRI = str.maketrans({
    "ç": "c",
    "ğ": "g",
    "ı": "i",
    "ö": "o",
    "ş": "s",
    "ü": "u",
})


def tr_lower(metin: str) -> str:
    """Türkçe i/İ ve ı/I kurallarına uygun küçük harf dönüşümü yapar."""
    if not metin:
        return ""
    metin = unicodedata.normalize("NFC", metin)
    metin = metin.replace("İ", "i").replace("I", "ı")
    return metin.lower().replace("i\u0307", "i")


def komut_normallestir(metin: str) -> str:
    """Komut ve anahtar kelime karşılaştırmaları için Türkçe uyumlu normalize eder."""
    return tr_lower(metin).translate(_TR_ASCII_CEVIRI)


def bom_temizle(metin: str) -> str:
    """Satır başındaki UTF-8 BOM (\\ufeff) karakterini temizler."""
    return metin.lstrip("\ufeff")


def satir_sonu_normallestir(metin: str) -> str:
    """Windows/eski Mac satır sonlarını standart \\n biçimine dönüştürür."""
    return metin.replace("\r\n", "\n").replace("\r", "\n")


def boyut_bicimle(bayt: int) -> str:
    """Bayt cinsinden boyutu insan-okunur (B, KB, MB, GB) biçime çevirir."""
    if bayt < 1024:
        return f"{bayt} B"
    if bayt < 1024 ** 2:
        return f"{bayt / 1024:.2f} KB"
    if bayt < 1024 ** 3:
        return f"{bayt / (1024 ** 2):.2f} MB"
    return f"{bayt / (1024 ** 3):.2f} GB"
