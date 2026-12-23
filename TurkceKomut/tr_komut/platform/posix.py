# -*- coding: utf-8 -*-
"""Linux ve macOS ortamları için ham terminal (termios/tty), UTF-8/ANSI tuş çözücü ve platform sarmalayıcıları."""

import codecs
import contextlib
import io
import os
import shutil
import sys
from typing import Callable

if os.name != "nt":
    try:
        import select
        import termios
        import tty
    except ImportError:
        select = None
        termios = None
        tty = None
else:
    select = None
    termios = None
    tty = None

NORMAL_ATTR = 0x07
SELECTED_ATTR = 0x70

INVALID_HANDLE_VALUE = -1
msvcrt = None
wintypes = None
kernel32 = None

_CSI_HARITA = {
    "A": "UP",
    "B": "DOWN",
    "C": "RIGHT",
    "D": "LEFT",
    "3~": "DELETE",
}

_SS3_HARITA = {
    "A": "UP",
    "B": "DOWN",
    "C": "RIGHT",
    "D": "LEFT",
}


def get_stdout_handle():
    return None


def get_console_screen_buffer_info():
    return None


def set_console_cursor_position(x: int, y: int) -> bool:
    del x, y
    return False


def set_console_text_attribute(attr: int) -> bool:
    del attr
    return False


def write_console_w(text: str, x: int, y: int) -> bool:
    del text, x, y
    return False


def read_console_region(x: int, y: int, width: int, height: int):
    del x, y, width, height
    return None


def write_console_region(x: int, y: int, width: int, height: int, buf) -> bool:
    del x, y, width, height, buf
    return False


def konsol_kod_sayfasi_utf8_yap() -> None:
    return None


def windows_kod_sayfalarini_al() -> list[str]:
    return []


def disk_suruculerini_bul() -> list[str]:
    return ["/"]


def posix_terminal_genisligi(varsayilan: int = 80) -> int:
    try:
        genislik = shutil.get_terminal_size(fallback=(varsayilan, 24)).columns
        return max(20, int(genislik))
    except Exception:
        return varsayilan


def posix_canli_destekli_mi() -> bool:
    """POSIX ham canlı tavsiye kutusunun güvenle etkinleştirilip etkinleştirilemeyeceğini denetler."""
    if os.name == "nt":
        return False
    if termios is None or tty is None or select is None:
        return False
    if sys.stdin is None or sys.stdout is None:
        return False
    try:
        return bool(sys.stdin.isatty() and sys.stdout.isatty())
    except Exception:
        return False


def posix_bayt_oku_fd(fd: int) -> bytes:
    try:
        return os.read(fd, 1)
    except OSError:
        return b""


def posix_hazir_mi_fd(fd: int, bekleme: float = 0.03) -> bool:
    if select is None:
        return False
    try:
        okunabilir, _, _ = select.select([fd], [], [], bekleme)
        return bool(okunabilir)
    except (OSError, ValueError):
        return False


@contextlib.contextmanager
def posix_ham_terminal(fd: int | None = None):
    """POSIX terminalini güvenli ham/cbreak moda alır ve her durumda orijinal ayarları geri yükler."""
    if termios is None or tty is None:
        raise RuntimeError("POSIX termios/tty bu ortamda desteklenmiyor.")

    hedef_fd = sys.stdin.fileno() if fd is None else fd
    eski_ayar = termios.tcgetattr(hedef_fd)
    try:
        tty.setcbreak(hedef_fd)
        # OPOST (satır sonu dönüşümü) korunurken ISIG kapatılır ki Ctrl+C 0x03 olarak yakalansın
        try:
            yeni_ayar = termios.tcgetattr(hedef_fd)
            if isinstance(yeni_ayar, list) and len(yeni_ayar) >= 7:
                yeni_ayar = list(yeni_ayar)
                yeni_ayar[3] = yeni_ayar[3] & ~(termios.ICANON | termios.ECHO | termios.ISIG)
                termios.tcsetattr(hedef_fd, termios.TCSADRAIN, yeni_ayar)
        except Exception:
            pass
        yield hedef_fd
    finally:
        termios.tcsetattr(hedef_fd, termios.TCSADRAIN, eski_ayar)


def posix_tus_oku(
    bayt_oku: Callable[[], bytes],
    hazir_mi: Callable[[float], bool] | None = None,
    esc_bekleme: float = 0.03,
) -> str | None:
    """Ham POSIX bayt akışından tek bir standart tuş olayı çözer (saf ve test edilebilir).

    Dönüş olayları:
    - "UP", "DOWN", "LEFT", "RIGHT", "TAB", "ENTER", "BACKSPACE", "DELETE",
      "ESC", "CTRL_C", "CTRL_D"
    - "CHAR:<karakter>" (ASCII ve çok baytlı UTF-8 karakterler)
    - "" (yok sayılan bilinmeyen kontrol/escape dizisi)
    - None (EOF)
    """
    b = bayt_oku()
    if not b:
        return None

    ilk = b[0]
    if ilk == 0x03:
        return "CTRL_C"
    if ilk == 0x04:
        return "CTRL_D"
    if ilk == 0x09:
        return "TAB"
    if ilk in (0x0D, 0x0A):
        return "ENTER"
    if ilk in (0x7F, 0x08):
        return "BACKSPACE"

    if ilk == 0x1B:
        if hazir_mi is None or not hazir_mi(esc_bekleme):
            return "ESC"
        b2 = bayt_oku()
        if not b2:
            return "ESC"
        if b2 == b"[":
            sekans = ""
            for _ in range(8):
                bx = bayt_oku()
                if not bx:
                    break
                ch = bx.decode("latin1")
                sekans += ch
                if 0x40 <= bx[0] <= 0x7E:
                    break
            return _CSI_HARITA.get(sekans, "")
        if b2 == b"O":
            b3 = bayt_oku()
            if not b3:
                return ""
            return _SS3_HARITA.get(b3.decode("latin1"), "")
        return ""

    if 0x20 <= ilk <= 0x7E:
        return f"CHAR:{b.decode('ascii')}"

    if ilk >= 0x80:
        cozucu = codecs.getincrementaldecoder("utf-8")(errors="strict")
        try:
            metin = cozucu.decode(b, final=False)
            if metin:
                return f"CHAR:{metin}"
            for _ in range(3):
                sonraki = bayt_oku()
                if not sonraki:
                    break
                metin = cozucu.decode(sonraki, final=False)
                if metin:
                    return f"CHAR:{metin}"
        except UnicodeDecodeError:
            return ""
        return ""

    return ""


def posix_bayt_dizisi_coz(veri: bytes) -> list[str]:
    """Bir bayt dizisindeki tüm POSIX tuş olaylarını sırayla çözer (yardımcı/test fonksiyonu)."""
    akis = io.BytesIO(veri)
    olaylar: list[str] = []

    def _oku() -> bytes:
        return akis.read(1)

    def _hazir(_bekleme: float) -> bool:
        return akis.tell() < len(veri)

    while akis.tell() < len(veri):
        olay = posix_tus_oku(_oku, hazir_mi=_hazir)
        if olay is None:
            break
        if olay:
            olaylar.append(olay)
    return olaylar
