# -*- coding: utf-8 -*-
"""Ortak platform arayüzü ve işletim sistemine göre sürücü seçimi."""

import os

if os.name == "nt":
    from tr_komut.platform import win32 as _backend
else:
    from tr_komut.platform import posix as _backend

NORMAL_ATTR = _backend.NORMAL_ATTR
SELECTED_ATTR = _backend.SELECTED_ATTR
INVALID_HANDLE_VALUE = _backend.INVALID_HANDLE_VALUE
msvcrt = _backend.msvcrt
wintypes = _backend.wintypes
kernel32 = _backend.kernel32

get_stdout_handle = _backend.get_stdout_handle
get_console_screen_buffer_info = _backend.get_console_screen_buffer_info
set_console_cursor_position = _backend.set_console_cursor_position
set_console_text_attribute = _backend.set_console_text_attribute
write_console_w = _backend.write_console_w
read_console_region = _backend.read_console_region
write_console_region = _backend.write_console_region
konsol_kod_sayfasi_utf8_yap = _backend.konsol_kod_sayfasi_utf8_yap
windows_kod_sayfalarini_al = _backend.windows_kod_sayfalarini_al
disk_suruculerini_bul = _backend.disk_suruculerini_bul

from tr_komut.platform.posix import (  # noqa: E402
    posix_bayt_dizisi_coz,
    posix_bayt_oku_fd,
    posix_canli_destekli_mi,
    posix_ham_terminal,
    posix_hazir_mi_fd,
    posix_terminal_genisligi,
    posix_tus_oku,
)
