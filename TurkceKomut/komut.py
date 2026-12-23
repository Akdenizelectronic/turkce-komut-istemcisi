# -*- coding: utf-8 -*-
"""
Türkçe Komut İstemcisi (tr-komut) V2.0 — İnce Giriş Noktası.
Tüm çekirdek, ayrıştırıcı, platform, komut ve arayüz modülleri `tr_komut` paketinde yer alır.
"""

from tr_komut.commands.ag import (
    komut_ag_bilgi,
    komut_ag_kontrol,
    komut_baglan,
    komut_indir,
    komut_kim_dinliyor,
    komut_portlar,
    komut_yokla,
)
from tr_komut.commands.arsiv import (
    ARSIV_AZAMI_TOPLAM_BOYUT,
    komut_arsiv_ac,
    komut_sikistir,
)
from tr_komut.commands.dosya import (
    komut_ac,
    komut_buyukler,
    komut_git,
    komut_kopyala,
    komut_liste,
    komut_neredeyim,
    komut_olustur_dosya,
    komut_olustur_klasor,
    komut_sil,
    komut_tasi,
    komut_yedekle,
)
from tr_komut.commands.metin import (
    DOSYA_TURU_ORNEK_BOYUTU,
    komut_basi_sonu,
    komut_benzersiz,
    komut_bul_dosya,
    komut_coz_base64,
    komut_degistir,
    komut_dosya_turu,
    komut_icinde_ara,
    komut_oku,
    komut_ozet,
    komut_say,
    komut_sirala,
)
from tr_komut.commands.sistem import (
    komut_disk_durumu,
    komut_durdur,
    komut_gorevler,
    komut_izin_ver,
    komut_kimim,
    komut_klasor_boyutu,
    komut_sistem_bilgi,
)
from tr_komut.core.engine import (
    gecmis_temizle,
    ham_kabuk_modu_aktif_mi,
    ham_kabuk_modu_ayarla,
    komut_gecmis,
    komut_tekrar,
    satiri_isle,
    tek_komutu_calistir,
)
from tr_komut.core.registry import KOMUT_KAYDI, komutlar_ara
from tr_komut.core.text import komut_normallestir, tr_lower
from tr_komut.i18n.tr import BILINEN_KOMUTLAR, TURKCE_TAKMA_ADLAR
from tr_komut.parser.lexer import bitisik_komutu_ayir, parcala_girdi, zincir_bol
from tr_komut.platform.process import (
    VARSAYILAN_INDIRME_ZAMAN_ASIMI,
    VARSAYILAN_KOMUT_ZAMAN_ASIMI,
    aktif_kullanici_adi,
    alt_surec_metin_coz,
    ham_kabuk_calistir,
    konsol_utf8_ayarla,
    sis_calistir,
    yol_icinde_mi,
)
from tr_komut.ui.console import AramaUI
from tr_komut.ui.repl import main, yardim_yazdir

__all__ = [
    "ARSIV_AZAMI_TOPLAM_BOYUT",
    "AramaUI",
    "BILINEN_KOMUTLAR",
    "DOSYA_TURU_ORNEK_BOYUTU",
    "KOMUT_KAYDI",
    "TURKCE_TAKMA_ADLAR",
    "VARSAYILAN_INDIRME_ZAMAN_ASIMI",
    "VARSAYILAN_KOMUT_ZAMAN_ASIMI",
    "aktif_kullanici_adi",
    "alt_surec_metin_coz",
    "bitisik_komutu_ayir",
    "gecmis_temizle",
    "ham_kabuk_calistir",
    "ham_kabuk_modu_aktif_mi",
    "ham_kabuk_modu_ayarla",
    "komut_ac",
    "komut_ag_bilgi",
    "komut_ag_kontrol",
    "komut_arsiv_ac",
    "komut_baglan",
    "komut_basi_sonu",
    "komut_benzersiz",
    "komut_bul_dosya",
    "komut_buyukler",
    "komut_coz_base64",
    "komut_degistir",
    "komut_disk_durumu",
    "komut_dosya_turu",
    "komut_durdur",
    "komut_gecmis",
    "komut_git",
    "komut_gorevler",
    "komut_icinde_ara",
    "komut_indir",
    "komut_izin_ver",
    "komut_kim_dinliyor",
    "komut_kimim",
    "komut_klasor_boyutu",
    "komut_kopyala",
    "komut_liste",
    "komut_neredeyim",
    "komut_normallestir",
    "komut_oku",
    "komut_olustur_dosya",
    "komut_olustur_klasor",
    "komut_ozet",
    "komut_portlar",
    "komut_say",
    "komut_sikistir",
    "komut_sil",
    "komut_sirala",
    "komut_sistem_bilgi",
    "komut_tasi",
    "komut_tekrar",
    "komut_yedekle",
    "komut_yokla",
    "komutlar_ara",
    "konsol_utf8_ayarla",
    "main",
    "parcala_girdi",
    "satiri_isle",
    "sis_calistir",
    "tek_komutu_calistir",
    "tr_lower",
    "yardim_yazdir",
    "yol_icinde_mi",
    "zincir_bol",
]

if __name__ == "__main__":
    main()
