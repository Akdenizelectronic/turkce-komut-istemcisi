# -*- coding: utf-8 -*-
"""Windows'a özel tüm kernel32 / 64-bit ctypes / msvcrt ve sürücü API çağrıları."""

import ctypes
import os
import string

NORMAL_ATTR = 0x07
SELECTED_ATTR = 0x70

INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
msvcrt = None
wintypes = None
kernel32 = None

if os.name == "nt":
    try:
        import msvcrt as _msvcrt
        from ctypes import wintypes as _wintypes

        msvcrt = _msvcrt
        wintypes = _wintypes
    except ImportError:
        msvcrt = None
        wintypes = None

if os.name == "nt" and wintypes is not None:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    STD_OUTPUT_HANDLE = wintypes.DWORD(-11).value

    class COORD(ctypes.Structure):
        _fields_ = [("X", wintypes.SHORT), ("Y", wintypes.SHORT)]

    class SMALL_RECT(ctypes.Structure):
        _fields_ = [
            ("Left", wintypes.SHORT),
            ("Top", wintypes.SHORT),
            ("Right", wintypes.SHORT),
            ("Bottom", wintypes.SHORT),
        ]

    class CONSOLE_SCREEN_BUFFER_INFO(ctypes.Structure):
        _fields_ = [
            ("dwSize", COORD),
            ("dwCursorPosition", COORD),
            ("wAttributes", wintypes.WORD),
            ("srWindow", SMALL_RECT),
            ("dwMaximumWindowSize", COORD),
        ]

    class _CHAR_UNION(ctypes.Union):
        _fields_ = [("UnicodeChar", wintypes.WCHAR), ("AsciiChar", wintypes.CHAR)]

    class CHAR_INFO(ctypes.Structure):
        _fields_ = [("Char", _CHAR_UNION), ("Attributes", wintypes.WORD)]

    # 64-bit uyumlu açık argtypes / restype tanımları
    kernel32.GetStdHandle.argtypes = [wintypes.DWORD]
    kernel32.GetStdHandle.restype = wintypes.HANDLE

    kernel32.GetConsoleScreenBufferInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(CONSOLE_SCREEN_BUFFER_INFO),
    ]
    kernel32.GetConsoleScreenBufferInfo.restype = wintypes.BOOL

    kernel32.SetConsoleCursorPosition.argtypes = [wintypes.HANDLE, COORD]
    kernel32.SetConsoleCursorPosition.restype = wintypes.BOOL

    kernel32.SetConsoleTextAttribute.argtypes = [wintypes.HANDLE, wintypes.WORD]
    kernel32.SetConsoleTextAttribute.restype = wintypes.BOOL

    kernel32.WriteConsoleW.argtypes = [
        wintypes.HANDLE,
        wintypes.LPCWSTR,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
        wintypes.LPVOID,
    ]
    kernel32.WriteConsoleW.restype = wintypes.BOOL

    kernel32.ReadConsoleOutputW.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(CHAR_INFO),
        COORD,
        COORD,
        ctypes.POINTER(SMALL_RECT),
    ]
    kernel32.ReadConsoleOutputW.restype = wintypes.BOOL

    kernel32.WriteConsoleOutputW.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(CHAR_INFO),
        COORD,
        COORD,
        ctypes.POINTER(SMALL_RECT),
    ]
    kernel32.WriteConsoleOutputW.restype = wintypes.BOOL

    kernel32.SetConsoleOutputCP.argtypes = [wintypes.UINT]
    kernel32.SetConsoleOutputCP.restype = wintypes.BOOL

    kernel32.SetConsoleCP.argtypes = [wintypes.UINT]
    kernel32.SetConsoleCP.restype = wintypes.BOOL

    kernel32.GetOEMCP.argtypes = []
    kernel32.GetOEMCP.restype = wintypes.UINT

    kernel32.GetACP.argtypes = []
    kernel32.GetACP.restype = wintypes.UINT

    kernel32.GetLogicalDrives.argtypes = []
    kernel32.GetLogicalDrives.restype = wintypes.DWORD

    def get_stdout_handle():
        h = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
        if h is None or h == 0 or h == INVALID_HANDLE_VALUE:
            return None
        return h

    def get_console_screen_buffer_info():
        h = get_stdout_handle()
        if not h:
            return None
        csbi = CONSOLE_SCREEN_BUFFER_INFO()
        ok = kernel32.GetConsoleScreenBufferInfo(h, ctypes.byref(csbi))
        if not ok:
            return None
        return csbi

    def set_console_cursor_position(x: int, y: int) -> bool:
        h = get_stdout_handle()
        if not h:
            return False
        csbi = get_console_screen_buffer_info()
        if csbi:
            x = max(0, min(int(x), int(csbi.dwSize.X) - 1))
            y = max(0, min(int(y), int(csbi.dwSize.Y) - 1))
        return bool(kernel32.SetConsoleCursorPosition(h, COORD(int(x), int(y))))

    def set_console_text_attribute(attr: int) -> bool:
        h = get_stdout_handle()
        if not h:
            return False
        return bool(kernel32.SetConsoleTextAttribute(h, int(attr)))

    def write_console_w(text: str, x: int, y: int) -> bool:
        if not text:
            return True
        h = get_stdout_handle()
        if not h:
            return False
        csbi = get_console_screen_buffer_info()
        if csbi:
            if y < 0 or y >= csbi.dwSize.Y or x >= csbi.dwSize.X:
                return False
            if x < 0:
                text = text[-x:]
                x = 0
            max_len = csbi.dwSize.X - x
            if max_len <= 0:
                return False
            text = text[:max_len]

        if not set_console_cursor_position(x, y):
            return False

        written = wintypes.DWORD(0)
        buf = ctypes.create_unicode_buffer(text)
        ok = kernel32.WriteConsoleW(h, buf, len(text), ctypes.byref(written), None)
        return bool(ok) and written.value == len(text)

    def read_console_region(x: int, y: int, width: int, height: int):
        if width <= 0 or height <= 0:
            return None
        h = get_stdout_handle()
        if not h:
            return None
        csbi = get_console_screen_buffer_info()
        if not csbi:
            return None
        if x < 0 or y < 0 or x >= csbi.dwSize.X or y >= csbi.dwSize.Y:
            return None
        eff_w = min(width, int(csbi.dwSize.X) - x)
        eff_h = min(height, int(csbi.dwSize.Y) - y)
        if eff_w <= 0 or eff_h <= 0:
            return None

        buf = (CHAR_INFO * (eff_w * eff_h))()
        rect = SMALL_RECT(x, y, x + eff_w - 1, y + eff_h - 1)
        ok = kernel32.ReadConsoleOutputW(
            h,
            buf,
            COORD(eff_w, eff_h),
            COORD(0, 0),
            ctypes.byref(rect),
        )
        if not ok:
            return None
        return (x, y, eff_w, eff_h, buf)

    def write_console_region(x: int, y: int, width: int, height: int, buf) -> bool:
        if width <= 0 or height <= 0 or buf is None:
            return False
        h = get_stdout_handle()
        if not h:
            return False
        rect = SMALL_RECT(x, y, x + width - 1, y + height - 1)
        return bool(
            kernel32.WriteConsoleOutputW(
                h,
                buf,
                COORD(width, height),
                COORD(0, 0),
                ctypes.byref(rect),
            )
        )

    def konsol_kod_sayfasi_utf8_yap() -> None:
        try:
            kernel32.SetConsoleOutputCP(65001)
            kernel32.SetConsoleCP(65001)
        except Exception:
            pass

    def windows_kod_sayfalarini_al() -> list[str]:
        adaylar: list[str] = []
        try:
            oem_cp = kernel32.GetOEMCP()
            if oem_cp:
                adaylar.append(f"cp{oem_cp}")
        except Exception:
            pass
        try:
            ansi_cp = kernel32.GetACP()
            if ansi_cp:
                adaylar.append(f"cp{ansi_cp}")
        except Exception:
            pass
        return adaylar

    def disk_suruculerini_bul() -> list[str]:
        suruculer: list[str] = []
        try:
            maske = kernel32.GetLogicalDrives()
            for indeks, harf in enumerate(string.ascii_uppercase):
                if maske & (1 << indeks):
                    suruculer.append(f"{harf}:\\")
        except Exception:
            pass
        if not suruculer:
            for harf in string.ascii_uppercase:
                yol = f"{harf}:\\"
                if os.path.exists(yol):
                    suruculer.append(yol)
        return suruculer or [os.path.abspath(".")]
else:
    def get_stdout_handle():
        return None

    def get_console_screen_buffer_info():
        return None

    def set_console_cursor_position(x: int, y: int) -> bool:
        return False

    def set_console_text_attribute(attr: int) -> bool:
        return False

    def write_console_w(text: str, x: int, y: int) -> bool:
        return False

    def read_console_region(x: int, y: int, width: int, height: int):
        return None

    def write_console_region(x: int, y: int, width: int, height: int, buf) -> bool:
        return False

    def konsol_kod_sayfasi_utf8_yap() -> None:
        return None

    def windows_kod_sayfalarini_al() -> list[str]:
        return []

    def disk_suruculerini_bul() -> list[str]:
        return ["/"]
