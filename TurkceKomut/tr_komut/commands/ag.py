# -*- coding: utf-8 -*-
"""Ağ bağlantısı, ping yoklama, port/bağdaştırıcı bilgisi ve dosya indirme komutları."""

import csv
import os
import re
import shutil
import socket
import sys
import time
import urllib.parse
import urllib.request

from tr_komut.platform.process import VARSAYILAN_INDIRME_ZAMAN_ASIMI, sis_calistir

_GECERLI_ADRES_DESEN = re.compile(r"^[A-Za-z0-9._:\-]+$")
AG_KONTROL_ZAMAN_ASIMI = 3.0
VARSAYILAN_AG_HEDEFLERI = (("one.one.one.one", 443), ("dns.google", 443))


def komut_baglan(args: list[str]) -> bool:
    if not args:
        print("Kullanım: baglan <kullanici@sunucu> [port]")
        return False
    hedef = args[0].strip()
    if not hedef or hedef.startswith("-") or any(ch.isspace() or ord(ch) < 32 for ch in hedef):
        print(f"Hata: Geçersiz SSH hedefi: '{args[0]}'")
        return False
    port = args[1].strip() if len(args) > 1 else "22"
    if not (port.isascii() and port.isdigit()) or not (1 <= int(port) <= 65535):
        print(f"Hata: Geçersiz port numarası: '{port}' (1-65535 arası olmalı).")
        return False
    kod, _, err = sis_calistir(["ssh", "-p", port, "--", hedef], etkilesimli=True)
    if kod != 0 and err:
        print(f"Hata: {err}")
    return kod == 0


def komut_yokla(args: list[str]) -> bool:
    if not args:
        print("Kullanım: yokla <adres>")
        return False
    adres = args[0].strip()
    if (
        not adres
        or adres.startswith(("-", "/"))
        or not _GECERLI_ADRES_DESEN.fullmatch(adres)
    ):
        print(f"Hata: Geçersiz adres: '{args[0]}'")
        return False
    if os.name == "nt":
        kod, out, err = sis_calistir(["ping", "-n", "4", adres], zaman_asimi=20)
    else:
        kod, out, err = sis_calistir(["ping", "-c", "4", adres], zaman_asimi=20)
    print((out or err).strip())
    return kod == 0


def komut_ag_bilgi(args: list[str] | None = None) -> bool:
    del args
    komut = ["ipconfig"] if os.name == "nt" else ["ip", "a"]
    kod, out, err = sis_calistir(komut)
    print((out or err).strip())
    return kod == 0


def komut_portlar(args: list[str] | None = None) -> bool:
    del args
    komut = ["netstat", "-ano"] if os.name == "nt" else ["ss", "-tuln"]
    kod, out, err = sis_calistir(komut)
    print((out or err).strip())
    return kod == 0


def _guvenli_indir_dosya_adi(url_yolu: str) -> str:
    ham_ad = os.path.basename(urllib.parse.unquote(url_yolu).rstrip("/"))
    temiz = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", ham_ad).strip(" .")
    return temiz or "indirilen_dosya"


def komut_indir(args: list[str]) -> bool:
    if not args:
        print("Kullanım: indir <url> [cikti_dosyasi]")
        return False
    url = args[0].strip()
    parca = urllib.parse.urlparse(url)
    if parca.scheme.lower() not in ("http", "https") or not parca.netloc:
        print("Hata: Yalnızca geçerli http:// veya https:// adresleri indirilebilir.")
        return False

    cikti = args[1] if len(args) > 1 else _guvenli_indir_dosya_adi(parca.path)
    istek = urllib.request.Request(url, headers={"User-Agent": "TurkceKomut/2.0"})
    try:
        with urllib.request.urlopen(istek, timeout=VARSAYILAN_INDIRME_ZAMAN_ASIMI) as yanit:
            son_sema = urllib.parse.urlparse(yanit.geturl()).scheme.lower()
            if son_sema not in ("http", "https"):
                print("Hata: Güvenli olmayan yönlendirme engellendi.")
                return False
            with open(cikti, "wb") as hedef_dosya:
                shutil.copyfileobj(yanit, hedef_dosya)
        print(f"İndirildi: {cikti}")
        return True
    except Exception as exc:
        print(f"Hata: İndirme başarısız ({exc})")
        return False


def _yerel_ip_bul() -> str:
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "belirlenemedi"


def _hedef_ve_port_ayir(hedef_str: str) -> tuple[str, int] | None:
    temiz = hedef_str.strip()
    if not temiz or any(ch.isspace() or ord(ch) < 32 for ch in temiz):
        return None
    if temiz.startswith("["):
        m = re.fullmatch(r"\[([0-9A-Fa-f:]+)\](?::(\d+))?", temiz)
        if not m:
            return None
        sunucu = m.group(1)
        port_str = m.group(2) or "443"
    elif temiz.count(":") == 1:
        sunucu, port_str = temiz.split(":", 1)
    else:
        sunucu, port_str = temiz, "443"

    if not sunucu or not (port_str.isascii() and port_str.isdigit()):
        return None
    port = int(port_str)
    if not (1 <= port <= 65535):
        return None
    return sunucu, port


def _tek_hedef_kontrol(sunucu: str, port: int, zaman_asimi: float) -> tuple[bool, str]:
    try:
        sonuclar = socket.getaddrinfo(sunucu, port, type=socket.SOCK_STREAM)
        ip = sonuclar[0][4][0] if sonuclar else sunucu
    except socket.gaierror as exc:
        return False, f"DNS çözümlenemedi ({sunucu}): {exc}"
    except OSError as exc:
        return False, f"DNS hatası ({sunucu}): {exc}"

    baslangic = time.perf_counter()
    try:
        with socket.create_connection((sunucu, port), timeout=zaman_asimi):
            gecikme_ms = (time.perf_counter() - baslangic) * 1000.0
        return True, f"DNS: {sunucu} -> {ip} | TCP:{port} Erişilebilir ({gecikme_ms:.1f} ms)"
    except TimeoutError:
        return False, f"DNS: {sunucu} -> {ip} | TCP:{port} Zaman aşımı ({zaman_asimi:.0f} sn)"
    except OSError as exc:
        return False, f"DNS: {sunucu} -> {ip} | TCP:{port} Erişilemedi ({exc})"


def komut_ag_kontrol(args: list[str]) -> bool:
    try:
        makine_adi = socket.gethostname()
    except OSError:
        makine_adi = "bilinmiyor"
    print(f"Yerel makine: {makine_adi} | Yerel IP: {_yerel_ip_bul()}")

    if args:
        ayrik = _hedef_ve_port_ayir(args[0])
        if ayrik is None:
            print(f"Hata: Geçersiz hedef biçimi: '{args[0]}' (ör. example.com veya example.com:443).")
            return False
        sunucu, port = ayrik
        ok, mesaj = _tek_hedef_kontrol(sunucu, port, AG_KONTROL_ZAMAN_ASIMI)
        print(mesaj)
        return ok

    son_mesaj = ""
    for sunucu, port in VARSAYILAN_AG_HEDEFLERI:
        ok, mesaj = _tek_hedef_kontrol(sunucu, port, AG_KONTROL_ZAMAN_ASIMI)
        if ok:
            print(mesaj)
            return True
        son_mesaj = mesaj

    print(son_mesaj or "Hata: Ağ erişimi doğrulanamadı.")
    return False


def _adres_port_bol(uc_nokta: str) -> tuple[str, str]:
    temiz = uc_nokta.strip()
    if ":" not in temiz:
        return temiz, ""
    adres, port = temiz.rsplit(":", 1)
    return adres, port


def tasklist_csv_coz(metin: str) -> dict[str, str]:
    """Windows `tasklist /FO CSV /NH` çıktısından PID -> süreç adı haritası çıkarır."""
    harita: dict[str, str] = {}
    for satir in csv.reader(metin.splitlines()):
        if len(satir) >= 2:
            ad = satir[0].strip()
            pid = satir[1].strip()
            if pid.isdigit():
                harita[pid] = ad
    return harita


def netstat_windows_coz(
    metin: str,
    pid_haritasi: dict[str, str] | None = None,
) -> list[dict[str, str]]:
    """Windows `netstat -ano` çıktısındaki LISTENING kayıtlarını ayrıştırır."""
    kayitlar: list[dict[str, str]] = []
    harita = pid_haritasi or {}
    for satir in metin.splitlines():
        parcalar = satir.split()
        if len(parcalar) < 5:
            continue
        proto, yerel, _, durum, pid = parcalar[0], parcalar[1], parcalar[2], parcalar[3], parcalar[4]
        if durum.upper() != "LISTENING":
            continue
        adres, port = _adres_port_bol(yerel)
        if not port.isdigit():
            continue
        kayitlar.append({
            "protokol": proto.upper(),
            "adres": adres,
            "port": port,
            "pid": pid,
            "surec": harita.get(pid, "-"),
        })
    return kayitlar


def ss_linux_coz(metin: str) -> list[dict[str, str]]:
    """Linux `ss -tulnp` çıktısındaki LISTEN kayıtlarını ayrıştırır."""
    kayitlar: list[dict[str, str]] = []
    for satir in metin.splitlines():
        parcalar = satir.split()
        if len(parcalar) < 5:
            continue
        proto, durum = parcalar[0], parcalar[1]
        if durum.upper() != "LISTEN":
            continue
        yerel = parcalar[4]
        adres, port = _adres_port_bol(yerel)
        if not port.isdigit():
            continue
        kalan = " ".join(parcalar[6:]) if len(parcalar) > 6 else ""
        pid_m = re.search(r"pid=(\d+)", kalan)
        ad_m = re.search(r'\("([^"]+)"', kalan)
        kayitlar.append({
            "protokol": proto.upper(),
            "adres": adres,
            "port": port,
            "pid": pid_m.group(1) if pid_m else "-",
            "surec": ad_m.group(1) if ad_m else "-",
        })
    return kayitlar


def netstat_linux_coz(metin: str) -> list[dict[str, str]]:
    """Linux `netstat -tulnp` çıktısındaki LISTEN kayıtlarını ayrıştırır."""
    kayitlar: list[dict[str, str]] = []
    for satir in metin.splitlines():
        parcalar = satir.split()
        if len(parcalar) < 7:
            continue
        proto, yerel, durum, pid_surec = parcalar[0], parcalar[3], parcalar[5], parcalar[6]
        if durum.upper() != "LISTEN":
            continue
        adres, port = _adres_port_bol(yerel)
        if not port.isdigit():
            continue
        if "/" in pid_surec:
            pid, surec = pid_surec.split("/", 1)
        else:
            pid, surec = pid_surec, "-"
        kayitlar.append({
            "protokol": proto.upper(),
            "adres": adres,
            "port": port,
            "pid": pid,
            "surec": surec,
        })
    return kayitlar


def lsof_macos_coz(metin: str) -> list[dict[str, str]]:
    """macOS `lsof -nP -iTCP -sTCP:LISTEN` çıktısındaki LISTEN kayıtlarını ayrıştırır."""
    kayitlar: list[dict[str, str]] = []
    for satir in metin.splitlines():
        parcalar = satir.split()
        if len(parcalar) < 9 or parcalar[0].upper() == "COMMAND":
            continue
        surec, pid = parcalar[0], parcalar[1]
        if not pid.isdigit():
            continue
        proto = parcalar[7].upper()
        if parcalar[-1] == "(LISTEN)":
            uc_nokta = parcalar[-2]
        else:
            uc_nokta = parcalar[-1]
        adres, port = _adres_port_bol(uc_nokta)
        if not port.isdigit():
            continue
        kayitlar.append({
            "protokol": proto,
            "adres": adres,
            "port": port,
            "pid": pid,
            "surec": surec,
        })
    return kayitlar


def komut_kim_dinliyor(args: list[str]) -> bool:
    port_filtre: str | None = None
    if args:
        aday = args[0].strip()
        if not (aday.isascii() and aday.isdigit()) or not (1 <= int(aday) <= 65535):
            print(f"Hata: Geçersiz port numarası: '{args[0]}' (1-65535 arası olmalı).")
            return False
        port_filtre = str(int(aday))

    if os.name == "nt":
        kod, out, err = sis_calistir(["netstat", "-ano"])
        if kod != 0 and not out.strip():
            print(f"Hata: Dinlenen portlar alınamadı ({err.strip()})")
            return False
        t_kod, t_out, _ = sis_calistir(["tasklist", "/FO", "CSV", "/NH"])
        pid_haritasi = tasklist_csv_coz(t_out) if t_kod == 0 else {}
        kayitlar = netstat_windows_coz(out, pid_haritasi)
    elif sys.platform == "darwin":
        kod, out, err = sis_calistir(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"])
        if kod != 0 and not out.strip():
            print(f"Hata: Dinlenen portlar alınamadı ({err.strip()})")
            return False
        kayitlar = lsof_macos_coz(out)
    else:
        kod, out, err = sis_calistir(["ss", "-tulnp"])
        if kod == 0 and out.strip():
            kayitlar = ss_linux_coz(out)
        else:
            kod, out, err = sis_calistir(["netstat", "-tulnp"])
            if kod != 0 and not out.strip():
                print(f"Hata: Dinlenen portlar alınamadı ({err.strip()})")
                return False
            kayitlar = netstat_linux_coz(out)

    if port_filtre is not None:
        kayitlar = [k for k in kayitlar if k["port"] == port_filtre]

    if not kayitlar:
        if port_filtre:
            print(f"Port {port_filtre} üzerinde dinleme yapan süreç bulunamadı.")
        else:
            print("Dinleme durumunda port bulunamadı.")
        return True

    kayitlar.sort(key=lambda k: (int(k["port"]), k["protokol"], k["adres"]))
    print(f"{'Protokol':<8} {'Port':<6} {'PID':<8} {'Süreç':<22} {'Adres'}")
    for k in kayitlar:
        print(f"{k['protokol']:<8} {k['port']:<6} {k['pid']:<8} {k['surec']:<22} {k['adres']}")
    return True
