# -*- coding: utf-8 -*-
"""Tek kaynaklı komut kayıt tablosu (KomutTanimi, kayıt, arama, yardım üretimi)."""

from dataclasses import dataclass
from typing import Callable

from tr_komut.core.text import komut_normallestir, tr_lower
from tr_komut.i18n import tr as tr_dil

KomutIsleyici = Callable[[list[str]], bool]


@dataclass
class KomutTanimi:
    ad: str
    aciklama: str
    kategori: str
    isleyici: KomutIsleyici | None = None
    ek_adlar: tuple[str, ...] = ()
    turkce_takma: tuple[str, ...] = ()
    oturumu_kapatir: bool = False


class KomutKaydi:
    """Tüm komut adları, takma adlar ve işleyiciler için tek kaynaklı kayıt."""

    def __init__(self) -> None:
        self._tanimlar: dict[str, KomutTanimi] = {}
        self._norm_harita: dict[str, str] = {}
        self._katalogu_yukle()

    def _katalogu_yukle(self) -> None:
        for ad, meta in tr_dil.KOMUT_KATALOGU.items():
            tanim = KomutTanimi(
                ad=ad,
                aciklama=str(meta["aciklama"]),
                kategori=str(meta["kategori"]),
                ek_adlar=tuple(meta.get("ek_adlar", ())),  # type: ignore[arg-type]
                turkce_takma=tuple(meta.get("turkce_takma", ())),  # type: ignore[arg-type]
                oturumu_kapatir=bool(meta.get("oturumu_kapatir", False)),
            )
            self.kaydet(tanim)

    def kaydet(self, tanim: KomutTanimi) -> None:
        mevcut = self._tanimlar.get(tanim.ad)
        if mevcut is not None and tanim.isleyici is None:
            tanim.isleyici = mevcut.isleyici
        self._tanimlar[tanim.ad] = tanim
        self._norm_harita[komut_normallestir(tanim.ad)] = tanim.ad
        for ek in tanim.ek_adlar:
            self._norm_harita[komut_normallestir(ek)] = tanim.ad
        for takma in tanim.turkce_takma:
            self._norm_harita[komut_normallestir(takma)] = tanim.ad

    def isleyici_bagla(self, kanonik_ad: str, isleyici: KomutIsleyici) -> None:
        tanim = self._tanimlar.get(kanonik_ad)
        if tanim is None:
            raise KeyError(f"Kayıtsız komut: {kanonik_ad}")
        tanim.isleyici = isleyici

    def bul(self, komut_adi: str) -> KomutTanimi | None:
        kanonik = self._norm_harita.get(komut_normallestir(komut_adi))
        if kanonik is None:
            return None
        return self._tanimlar.get(kanonik)

    def bilinen_komutlar(self) -> dict[str, str]:
        sonuc: dict[str, str] = {}
        for tanim in self._tanimlar.values():
            sonuc[tanim.ad] = tanim.aciklama
            for ek in tanim.ek_adlar:
                sonuc[ek] = tanim.aciklama
        return sonuc

    def turkce_takma_adlar(self) -> dict[str, str]:
        sonuc: dict[str, str] = {}
        for tanim in self._tanimlar.values():
            for takma in tanim.turkce_takma:
                hedef = "cikis" if takma == "çıkış" else tanim.ad
                sonuc[takma] = hedef
        return sonuc

    def bilinen_normlar(self) -> set[str]:
        return set(self._norm_harita.keys())

    def yardim_satirlari(self) -> list[str]:
        satirlar: list[str] = []
        for kat_kodu, baslik in tr_dil.YARDIM_KATEGORILERI:
            adlar = [t.ad for t in self._tanimlar.values() if t.kategori == kat_kodu]
            if adlar:
                satirlar.append(f"{baslik} {', '.join(adlar)}")
        satirlar.extend(tr_dil.YARDIM_EK_SATIRLAR)
        return satirlar

    def komutlar_ara(self, on_ek: str) -> list[tuple[str, str]]:
        if not on_ek:
            return []
        on_ek_tr = tr_lower(on_ek)
        on_ek_norm = komut_normallestir(on_ek)

        bilinen = self.bilinen_komutlar()
        takmalar = self.turkce_takma_adlar()

        sonuclar: list[tuple[str, str]] = []
        gorulen_kanonik: set[str] = set()

        for k in sorted(bilinen):
            if tr_lower(k).startswith(on_ek_tr):
                sonuclar.append((k, bilinen[k]))
                gorulen_kanonik.add(komut_normallestir(k))

        for takma, kanonik in sorted(takmalar.items()):
            if tr_lower(takma).startswith(on_ek_tr) and kanonik not in gorulen_kanonik:
                sonuclar.append((takma, bilinen[kanonik]))
                gorulen_kanonik.add(kanonik)

        if not sonuclar:
            for k in sorted(bilinen):
                kanonik = komut_normallestir(k)
                if kanonik.startswith(on_ek_norm) and kanonik not in gorulen_kanonik:
                    sonuclar.append((k, bilinen[k]))
                    gorulen_kanonik.add(kanonik)

        return sonuclar


KOMUT_KAYDI = KomutKaydi()


def komutlar_ara(on_ek: str) -> list[tuple[str, str]]:
    return KOMUT_KAYDI.komutlar_ara(on_ek)


def yardim_metni_olustur() -> str:
    return "\n".join(KOMUT_KAYDI.yardim_satirlari())
