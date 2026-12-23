# -*- coding: utf-8 -*-
"""Gerçek zamanlı komut tavsiye kutusu (AramaUI) — Windows Console API ve POSIX ANSI/termios."""

import os
import sys

from tr_komut.core.registry import komutlar_ara
from tr_komut.platform import (
    NORMAL_ATTR,
    SELECTED_ATTR,
    get_console_screen_buffer_info,
    msvcrt,
    posix_bayt_oku_fd,
    posix_canli_destekli_mi,
    posix_ham_terminal,
    posix_hazir_mi_fd,
    posix_terminal_genisligi,
    posix_tus_oku,
    read_console_region,
    set_console_cursor_position,
    set_console_text_attribute,
    write_console_region,
    write_console_w,
)


def _yazdirilabilir_karakter_mi(ch: str) -> bool:
    """Kontrol karakterleri (DEL \\x7f, C0/C1 vb.) hariç yazdırılabilir karakterleri kabul eder."""
    if not ch or len(ch) != 1:
        return False
    kod = ord(ch)
    if kod < 32 or kod == 127 or (0x80 <= kod <= 0x9F):
        return False
    return ch.isprintable()


def _aktif_komut_parcasi(satir: str) -> str:
    """Zincirdeki son komut parçasını (tırnak içi ayırıcıları koruyarak) döndürür."""
    aktif_tirnak: str | None = None
    son_baslangic = 0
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
            if satir[i:i + 2] in ("&&", "||"):
                son_baslangic = i + 2
                i += 2
                continue
            if ch == ";":
                son_baslangic = i + 1
                i += 1
                continue
        i += 1

    return satir[son_baslangic:]


def _oneri_satiri_bicimle(komut_adi: str, aciklama: str, komut_genisligi: int = 0) -> str:
    if komut_genisligi > 0:
        return f" {komut_adi:<{komut_genisligi}} - {aciklama} "
    return f" {komut_adi} - {aciklama} "


def _readline_hazirla() -> bool:
    """Windows dışı non-raw ortamlarda varsa readline geçmiş/tamamlama desteğini etkinleştirir."""
    if os.name == "nt":
        return False
    try:
        import readline
    except ImportError:
        return False

    def tamamlayici(metin: str, durum: int):
        eslesenler = [k for k, _ in komutlar_ara(metin)]
        return eslesenler[durum] if durum < len(eslesenler) else None

    try:
        readline.set_completer(tamamlayici)
        readline.parse_and_bind("tab: complete")
        return True
    except Exception:
        return False


class AramaUI:
    """Windows Console API ve POSIX ANSI/termios üzerinde ortak satır ve öneri kutusu yöneticisi."""

    def __init__(self, prompt: str = "tr-komut> ", max_ozellik: int = 7):
        self.prompt = prompt
        self.max_ozellik = max_ozellik
        self.satir = ""
        self.karsi_komut: list[tuple[str, str]] = []
        self.secili_indeks = 0
        self.is_open = False
        self.kutu_genisligi = 46
        self.kutup_satir = 0
        self.cizilen_satir_sayisi = 0
        self.prompt_y = 0
        self.onceki_satir_uzunlugu = 0
        self._komut_sutun_genisligi = 0
        self._yedek_bolge = None
        self._readline_hazir = False
        self.oneri_aktif = True

    def _imleci_satir_sonuna_al(self):
        if os.name == "nt":
            set_console_cursor_position(len(self.prompt) + len(self.satir), self.prompt_y)

    def _satir_duzelt(self):
        temiz_uzunluk = max(len(self.satir), self.onceki_satir_uzunlugu) + 4
        self.onceki_satir_uzunlugu = len(self.satir)
        if os.name == "nt":
            write_console_w(self.prompt + (" " * temiz_uzunluk), 0, self.prompt_y)
            write_console_w(self.prompt + self.satir, 0, self.prompt_y)
            self._imleci_satir_sonuna_al()
        else:
            genislik = posix_terminal_genisligi(80)
            gorunen = (self.prompt + self.satir)[: max(1, genislik - 1)]
            sys.stdout.write("\r\x1b[2K" + gorunen)
            sys.stdout.flush()

    def _kutu_y_hesapla(self, gorunen_adet: int) -> int:
        toplam_satir = gorunen_adet + 2
        if os.name != "nt":
            return self.prompt_y + 1

        csbi = get_console_screen_buffer_info()
        if not csbi:
            return self.prompt_y + 1

        win_top = int(csbi.srWindow.Top)
        win_bottom = int(csbi.srWindow.Bottom)
        cur_y = self.prompt_y

        alt_y = cur_y + 1
        if alt_y + toplam_satir - 1 <= win_bottom:
            return alt_y

        ust_y = cur_y - toplam_satir
        if ust_y >= win_top:
            return ust_y

        return max(win_top, min(win_bottom - toplam_satir + 1, alt_y))

    def _satir_metni_hazirla(self, indeks: int) -> str:
        k, v = self.karsi_komut[indeks]
        raw_text = _oneri_satiri_bicimle(k, v, self._komut_sutun_genisligi)
        if len(raw_text) > self.kutu_genisligi:
            if self.kutu_genisligi > 3:
                raw_text = raw_text[: self.kutu_genisligi - 3] + "..."
            else:
                raw_text = raw_text[: self.kutu_genisligi]
        return raw_text.ljust(self.kutu_genisligi)

    def _icerik_satiri_ciz(self, indeks: int):
        y_pos = self.kutup_satir + 1 + indeks
        ic_metin = self._satir_metni_hazirla(indeks)
        secili = indeks == self.secili_indeks

        if os.name == "nt":
            write_console_w("|", 0, y_pos)
            if secili:
                set_console_text_attribute(SELECTED_ATTR)
                write_console_w(ic_metin, 1, y_pos)
                set_console_text_attribute(NORMAL_ATTR)
            else:
                write_console_w(ic_metin, 1, y_pos)
            write_console_w("|", 1 + self.kutu_genisligi, y_pos)
        else:
            if secili:
                sys.stdout.write(f"|\x1b[30m\x1b[47m{ic_metin}\x1b[0m|")
            else:
                sys.stdout.write(f"|{ic_metin}|")

    def _posix_kutuyu_yaz(self, gorunen_adet: int, alan_ac: bool) -> None:
        toplam_satir = gorunen_adet + 2
        ust_alt = "+" + ("-" * self.kutu_genisligi) + "+"
        genislik = posix_terminal_genisligi(80)
        gorunen_satir = (self.prompt + self.satir)[: max(1, genislik - 1)]

        parcalar: list[str] = []
        if alan_ac:
            # Terminal en altındayken bile geçmişi silmeden kutu için alt satır aç
            parcalar.append("\n" * toplam_satir)
            parcalar.append(f"\x1b[{toplam_satir}A")
            parcalar.append("\r\x1b[2K" + gorunen_satir)

        # DEC imleç kaydet -> kutuyu alt satırlara çiz -> imleci prompt sonuna geri yükle
        parcalar.append("\x1b7")
        parcalar.append(f"\r\n\x1b[2K{ust_alt}")
        for i in range(gorunen_adet):
            ic_metin = self._satir_metni_hazirla(i)
            if i == self.secili_indeks:
                parcalar.append(f"\r\n\x1b[2K|\x1b[30m\x1b[47m{ic_metin}\x1b[0m|")
            else:
                parcalar.append(f"\r\n\x1b[2K|{ic_metin}|")
        parcalar.append(f"\r\n\x1b[2K{ust_alt}")
        parcalar.append("\x1b8")
        sys.stdout.write("".join(parcalar))
        sys.stdout.flush()

    def kutu_ciz(self):
        if not self.karsi_komut:
            self.temizle_kutu()
            return

        gorunen = self.karsi_komut[: self.max_ozellik]
        if self.is_open and self.cizilen_satir_sayisi > 0:
            self.temizle_kutu()

        self._komut_sutun_genisligi = max(len(k) for k, _ in gorunen)
        max_icerik = max(
            len(_oneri_satiri_bicimle(k, v, self._komut_sutun_genisligi))
            for k, v in gorunen
        )
        if os.name == "nt":
            csbi = get_console_screen_buffer_info()
            win_w = (int(csbi.srWindow.Right) - int(csbi.srWindow.Left) + 1) if csbi else 80
            max_kutu_genisligi = max(24, min(80, win_w - 2))
            self.kutu_genisligi = max(36, min(max_icerik, max_kutu_genisligi))
        else:
            win_w = posix_terminal_genisligi(80)
            max_kutu_genisligi = max(12, min(80, win_w - 2))
            self.kutu_genisligi = min(max(min(36, max_kutu_genisligi), max_icerik), max_kutu_genisligi)

        self.kutup_satir = self._kutu_y_hesapla(len(gorunen))
        self.cizilen_satir_sayisi = len(gorunen) + 2

        ust_alt = "+" + ("-" * self.kutu_genisligi) + "+"
        if os.name == "nt":
            kutu_tam_genislik = self.kutu_genisligi + 2
            yedek = read_console_region(0, self.kutup_satir, kutu_tam_genislik, self.cizilen_satir_sayisi)
            if self.kutup_satir < self.prompt_y and yedek is None:
                self.is_open = False
                self.cizilen_satir_sayisi = 0
                return
            self._yedek_bolge = yedek

            write_console_w(ust_alt, 0, self.kutup_satir)
            for i in range(len(gorunen)):
                self._icerik_satiri_ciz(i)
            write_console_w(ust_alt, 0, self.kutup_satir + len(gorunen) + 1)
            self.is_open = True
            self._imleci_satir_sonuna_al()
        else:
            self._posix_kutuyu_yaz(len(gorunen), alan_ac=True)
            self.is_open = True

    def temizle_kutu(self):
        if not self.is_open or self.cizilen_satir_sayisi <= 0:
            self.is_open = False
            self.cizilen_satir_sayisi = 0
            self._yedek_bolge = None
            return

        if os.name == "nt":
            geri_yuklendi = False
            if self._yedek_bolge is not None:
                geri_yuklendi = write_console_region(*self._yedek_bolge)
                self._yedek_bolge = None

            if not geri_yuklendi and self.kutup_satir > self.prompt_y:
                csbi = get_console_screen_buffer_info()
                genislik = min(int(csbi.dwSize.X), self.kutu_genisligi + 2) if csbi else (self.kutu_genisligi + 2)
                bos = " " * genislik
                for sat in range(self.kutup_satir, self.kutup_satir + self.cizilen_satir_sayisi):
                    write_console_w(bos, 0, sat)
            self._imleci_satir_sonuna_al()
        else:
            # Yalnızca promptun altındaki kutuyu temizle (\x1b[J), önceki geçmişe dokunma
            sys.stdout.write("\x1b7\r\n\x1b[J\x1b8")
            sys.stdout.flush()

        self.is_open = False
        self.cizilen_satir_sayisi = 0

    def guncelle_oneri(self):
        if not self.oneri_aktif:
            self.temizle_kutu()
            self.karsi_komut.clear()
            return

        aktif_ham = _aktif_komut_parcasi(self.satir)
        aktif_parca = aktif_ham.lstrip()

        if (
            not aktif_parca
            or aktif_parca.startswith("!")
            or any(ch.isspace() for ch in aktif_parca)
            or any(ch in ('"', "'", "(") for ch in aktif_parca)
        ):
            self.temizle_kutu()
            self.karsi_komut.clear()
            return

        eslesenler = komutlar_ara(aktif_parca)
        if eslesenler:
            self.karsi_komut = eslesenler
            self.secili_indeks = 0
            self.kutu_ciz()
        else:
            self.temizle_kutu()
            self.karsi_komut.clear()

    def _secimi_hareket_ettir(self, delta: int):
        if not self.is_open or not self.karsi_komut:
            return
        gorunen_sayi = min(len(self.karsi_komut), self.max_ozellik)
        if gorunen_sayi <= 0:
            return
        eski = self.secili_indeks
        self.secili_indeks = (self.secili_indeks + delta) % gorunen_sayi
        if os.name == "nt":
            if eski < gorunen_sayi:
                self._icerik_satiri_ciz(eski)
            self._icerik_satiri_ciz(self.secili_indeks)
            self._imleci_satir_sonuna_al()
        else:
            self._posix_kutuyu_yaz(gorunen_sayi, alan_ac=False)

    def _tab_ile_tamamla(self):
        if not self.is_open or not self.karsi_komut:
            return
        aktif_ham = _aktif_komut_parcasi(self.satir)
        aktif_parca = aktif_ham.lstrip()
        if not aktif_parca or any(ch.isspace() for ch in aktif_parca):
            self.temizle_kutu()
            self.karsi_komut.clear()
            return

        gorunen = self.karsi_komut[: self.max_ozellik]
        if self.secili_indeks >= len(gorunen):
            self.secili_indeks = 0
        secili_komut, _ = gorunen[self.secili_indeks]

        on_kisim = self.satir[: len(self.satir) - len(aktif_ham)]
        bastaki_bosluk = aktif_ham[: len(aktif_ham) - len(aktif_parca)]
        self.satir = on_kisim + bastaki_bosluk + secili_komut + " "

        self.temizle_kutu()
        self.karsi_komut.clear()
        self._satir_duzelt()

    def _olay_isle(self, olay: str) -> tuple[bool, str | None]:
        """Platformdan bağımsız standart tuş olayını işler. Dönüş: (satir_bitti_mi, sonuc_satiri)."""
        if not olay:
            return False, None

        if olay == "CTRL_C":
            self.temizle_kutu()
            self.karsi_komut.clear()
            if self.satir:
                self.satir = ""
                print("^C")
                return True, ""
            raise KeyboardInterrupt

        if olay == "CTRL_D":
            if not self.satir:
                self.temizle_kutu()
                self.karsi_komut.clear()
                raise EOFError
            return False, None

        if olay == "ENTER":
            self.temizle_kutu()
            self.karsi_komut.clear()
            print()
            return True, self.satir

        if olay == "ESC":
            if self.is_open:
                self.temizle_kutu()
                self.karsi_komut.clear()
                self._satir_duzelt()
            return False, None

        if olay == "TAB":
            self._tab_ile_tamamla()
            return False, None

        if olay == "BACKSPACE":
            if self.satir:
                self.satir = self.satir[:-1]
                self._satir_duzelt()
                self.guncelle_oneri()
            return False, None

        if olay == "UP":
            self._secimi_hareket_ettir(-1)
            return False, None

        if olay == "DOWN":
            self._secimi_hareket_ettir(1)
            return False, None

        if olay.startswith("CHAR:"):
            ch = olay[5:]
            if _yazdirilabilir_karakter_mi(ch):
                self.satir += ch
                self._satir_duzelt()
                self.guncelle_oneri()
            return False, None

        return False, None

    def _tus_isle(self, ch: str, sonraki_tus=None) -> tuple[bool, str | None]:
        """Windows msvcrt tuşunu ortak olay işleyiciye çevirir."""
        if not ch:
            return False, None
        if ch == "\x03":
            return self._olay_isle("CTRL_C")
        if ch in ("\x04", "\x1a"):
            return self._olay_isle("CTRL_D")
        if ch in ("\r", "\n"):
            return self._olay_isle("ENTER")
        if ch == "\x1b":
            return self._olay_isle("ESC")
        if ch == "\t":
            return self._olay_isle("TAB")
        if ch == "\b":
            return self._olay_isle("BACKSPACE")
        if ch in ("\xe0", "\x00"):
            ch2 = sonraki_tus() if sonraki_tus is not None else ""
            if ch2 == "H":
                return self._olay_isle("UP")
            if ch2 == "P":
                return self._olay_isle("DOWN")
            if ch2 == "K":
                return self._olay_isle("LEFT")
            if ch2 == "M":
                return self._olay_isle("RIGHT")
            if ch2 == "S":
                return self._olay_isle("DELETE")
            return False, None
        return self._olay_isle(f"CHAR:{ch}")

    def _durumu_sifirla(self) -> None:
        self.satir = ""
        self.karsi_komut = []
        self.secili_indeks = 0
        self.is_open = False
        self.cizilen_satir_sayisi = 0
        self.onceki_satir_uzunlugu = 0
        self._yedek_bolge = None

    def _posix_girdi_isle(self) -> str:
        self._durumu_sifirla()
        self._satir_duzelt()
        with posix_ham_terminal() as fd:
            while True:
                olay = posix_tus_oku(
                    lambda: posix_bayt_oku_fd(fd),
                    hazir_mi=lambda t: posix_hazir_mi_fd(fd, t),
                )
                if olay is None:
                    self.temizle_kutu()
                    self.karsi_komut.clear()
                    if not self.satir:
                        raise EOFError
                    print()
                    return self.satir
                bitti, sonuc = self._olay_isle(olay)
                if bitti:
                    return sonuc or ""

    def girdi_isle(self) -> str:
        if os.name != "nt":
            if posix_canli_destekli_mi():
                return self._posix_girdi_isle()
            if not self._readline_hazir and sys.stdin is not None and sys.stdin.isatty():
                self._readline_hazir = _readline_hazirla()
            return input(self.prompt)

        if msvcrt is None or not sys.stdin.isatty():
            return input(self.prompt)

        csbi = get_console_screen_buffer_info()
        if csbi is None:
            return input(self.prompt)

        self._durumu_sifirla()
        self.prompt_y = int(csbi.dwCursorPosition.Y)
        write_console_w(self.prompt, 0, self.prompt_y)
        self._imleci_satir_sonuna_al()

        while True:
            ch = msvcrt.getwch()
            bitti, sonuc = self._tus_isle(ch, sonraki_tus=msvcrt.getwch)
            if bitti:
                return sonuc or ""
