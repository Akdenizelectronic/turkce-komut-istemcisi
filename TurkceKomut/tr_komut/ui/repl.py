# -*- coding: utf-8 -*-
"""Ana REPL döngüsü (main) ve yardım yazdırma işlevi."""

from tr_komut import __version__
from tr_komut.core.engine import ham_kabuk_modu_aktif_mi, satiri_isle
from tr_komut.core.registry import yardim_metni_olustur
from tr_komut.platform.process import konsol_utf8_ayarla
from tr_komut.ui.console import AramaUI

VARSAYILAN_ISTEM = "tr-komut> "
HAM_KABUK_ISTEMI = "[HAM] tr-komut> "


def yardim_yazdir() -> None:
    print(yardim_metni_olustur())


def main() -> None:
    konsol_utf8_ayarla()

    print(
        f"Türkçe Komut İstemcisi v{__version__} hazır. "
        "Komutları görmek için 'yardim', çıkmak için 'cikis' yaz."
    )
    ui = AramaUI(prompt=VARSAYILAN_ISTEM)
    while True:
        try:
            ham_aktif = ham_kabuk_modu_aktif_mi()
            ui.prompt = HAM_KABUK_ISTEMI if ham_aktif else VARSAYILAN_ISTEM
            ui.oneri_aktif = not ham_aktif

            girdi = ui.girdi_isle()
            if not satiri_isle(girdi):
                print("Oturum kapatıldı.")
                break
        except (EOFError, KeyboardInterrupt):
            print("\nOturum kapatıldı.")
            break
        except Exception as exc:
            print(f"Beklenmeyen hata: {exc}")
