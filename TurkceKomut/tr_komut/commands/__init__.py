# -*- coding: utf-8 -*-
"""Tüm komut modüllerini AÇIK STATİK import ile kayıt tablosuna bağlar (PyInstaller güvenli)."""

from tr_komut.commands import ag, arsiv, dosya, metin, sistem
from tr_komut.core.registry import KOMUT_KAYDI, KomutIsleyici

_ISLEYICI_HARITASI: dict[str, KomutIsleyici] = {
    "yardim":         sistem.komut_yardim,
    "liste":          dosya.komut_liste,
    "git":            dosya.komut_git,
    "neredeyim":      dosya.komut_neredeyim,
    "ac":             dosya.komut_ac,
    "olustur_klasor": dosya.komut_olustur_klasor,
    "olustur_dosya":  dosya.komut_olustur_dosya,
    "kopyala":        dosya.komut_kopyala,
    "tasi":           dosya.komut_tasi,
    "sil":            dosya.komut_sil,
    "yedekle":        dosya.komut_yedekle,
    "buyukler":       dosya.komut_buyukler,
    "oku":            metin.komut_oku,
    "basi":           metin.komut_basi,
    "sonu":           metin.komut_sonu,
    "bul_dosya":      metin.komut_bul_dosya,
    "icinde_ara":     metin.komut_icinde_ara,
    "sirala":         metin.komut_sirala,
    "benzersiz":      metin.komut_benzersiz,
    "say":            metin.komut_say,
    "dosya_turu":     metin.komut_dosya_turu,
    "coz_base64":     metin.komut_coz_base64,
    "degistir":       metin.komut_degistir,
    "ozet":           metin.komut_ozet,
    "gorevler":       sistem.komut_gorevler,
    "durdur":         sistem.komut_durdur,
    "sistem_bilgi":   sistem.komut_sistem_bilgi,
    "disk_durumu":    sistem.komut_disk_durumu,
    "klasor_boyutu":  sistem.komut_klasor_boyutu,
    "izin_ver":       sistem.komut_izin_ver,
    "kimim":          sistem.komut_kimim,
    "baglan":         ag.komut_baglan,
    "yokla":          ag.komut_yokla,
    "ag_bilgi":       ag.komut_ag_bilgi,
    "portlar":        ag.komut_portlar,
    "ag_kontrol":     ag.komut_ag_kontrol,
    "kim_dinliyor":   ag.komut_kim_dinliyor,
    "indir":          ag.komut_indir,
    "sikistir":       arsiv.komut_sikistir,
    "arsiv_ac":       arsiv.komut_arsiv_ac,
}

_KAYIT_TAMAMLANDI = False


def tum_komutlari_kaydet() -> None:
    global _KAYIT_TAMAMLANDI
    if _KAYIT_TAMAMLANDI:
        return
    for kanonik_ad, isleyici in _ISLEYICI_HARITASI.items():
        KOMUT_KAYDI.isleyici_bagla(kanonik_ad, isleyici)
    _KAYIT_TAMAMLANDI = True


tum_komutlari_kaydet()
