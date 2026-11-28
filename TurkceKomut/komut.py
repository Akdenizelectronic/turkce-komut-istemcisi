import base64
import ctypes
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import urllib.request
import zipfile


def parcala_girdi(satir: str) -> list[str]:
    # Windows dosya yollarındaki ters eğik çizgilerin kaçış sanılmaması için
    # tırnaklı/boşluklu ifadeleri güvenli biçimde parçalara ayırır.
    satir = satir.strip()
    if not satir:
        return []
    try:
        lexer = shlex.shlex(satir, posix=False)
        lexer.whitespace_split = True
        lexer.commenters = ""
        parcalar = []
        for token in lexer:
            if len(token) >= 2 and token[0] == '"' and token[-1] == '"':
                token = token[1:-1]
            parcalar.append(token)
        return parcalar
    except ValueError:
        return satir.split()


def sis_calistir(komut_listesi: list[str], etkilesimli: bool = False) -> tuple[int, str, str]:
    if etkilesimli:
        kod = subprocess.call(komut_listesi)
        return kod, "", ""
    try:
        sonuc = subprocess.run(
            komut_listesi,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return sonuc.returncode, sonuc.stdout, sonuc.stderr
    except FileNotFoundError:
        return 1, "", f"Sistem komutu bulunamadı: {komut_listesi[0]}"
    except Exception as exc:
        return 1, "", str(exc)


def komut_liste(args: list[str]) -> None:
    gizli = "gizli" in [a.lower() for a in args]
    hedefler = [a for a in args if a.lower() != "gizli"]
    dizin = hedefler[0] if hedefler else "."

    if not os.path.exists(dizin):
        print(f"Hata: '{dizin}' bulunamadı.")
        return

    try:
        ogeler = sorted(os.listdir(dizin), key=lambda x: x.lower())
        if not gizli:
            ogeler = [o for o in ogeler if not o.startswith(".")]
        for oge in ogeler:
            tam_yol = os.path.join(dizin, oge)
            tur = "<KLASÖR>" if os.path.isdir(tam_yol) else "<DOSYA> "
            print(f"{tur} {oge}")
    except PermissionError:
        print(f"Hata: '{dizin}' içeriğini listelemek için erişim izni yok.")


def komut_git(args: list[str]) -> None:
    if not args:
        ev_dizini = os.path.expanduser("~")
        os.chdir(ev_dizini)
        print(os.getcwd())
        return

    hedef = args[0]
    if hedef.lower() == "geri":
        hedef = ".."

    try:
        os.chdir(hedef)
        print(os.getcwd())
    except FileNotFoundError:
        print(f"Hata: '{hedef}' adlı klasör bulunamadı.")
    except NotADirectoryError:
        print(f"Hata: '{hedef}' bir klasör değil.")
    except PermissionError:
        print(f"Hata: '{hedef}' klasörüne geçiş izni yok.")


def komut_ac(args: list[str]) -> None:
    if not args:
        print("Kullanım: ac <dosya_veya_klasor>")
        return
    hedef = args[0]
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return
    if os.name == "nt":
        os.startfile(hedef)
    elif sys.platform == "darwin":
        sis_calistir(["open", hedef], etkilesimli=True)
    else:
        sis_calistir(["xdg-open", hedef], etkilesimli=True)


def komut_olustur_klasor(args: list[str]) -> None:
    if not args:
        print("Kullanım: olustur_klasor <klasor_adi>")
        return
    try:
        os.makedirs(args[0], exist_ok=True)
        print(f"Klasör hazır: {args[0]}")
    except Exception as exc:
        print(f"Hata: Klasör oluşturulamadı ({exc})")


def komut_olustur_dosya(args: list[str]) -> None:
    if not args:
        print("Kullanım: olustur_dosya <dosya_adi>")
        return
    try:
        with open(args[0], "a", encoding="utf-8"):
            pass
        print(f"Dosya hazır: {args[0]}")
    except Exception as exc:
        print(f"Hata: Dosya oluşturulamadı ({exc})")


def komut_kopyala(args: list[str]) -> None:
    if len(args) < 2:
        print("Kullanım: kopyala <kaynak> <hedef>")
        return
    kaynak, hedef = args[0], args[1]
    if not os.path.exists(kaynak):
        print(f"Hata: '{kaynak}' bulunamadı.")
        return
    try:
        if os.path.isdir(kaynak):
            hedef_klasor = os.path.join(hedef, os.path.basename(os.path.normpath(kaynak))) if os.path.exists(hedef) else hedef
            shutil.copytree(kaynak, hedef_klasor, dirs_exist_ok=True)
        else:
            shutil.copy2(kaynak, hedef)
        print(f"Kopyalandı: {kaynak} -> {hedef}")
    except Exception as exc:
        print(f"Hata: Kopyalama başarısız ({exc})")


def komut_tasi(args: list[str]) -> None:
    if len(args) < 2:
        print("Kullanım: tasi <kaynak> <hedef>")
        return
    kaynak, hedef = args[0], args[1]
    if not os.path.exists(kaynak):
        print(f"Hata: '{kaynak}' bulunamadı.")
        return
    try:
        shutil.move(kaynak, hedef)
        print(f"Taşındı: {kaynak} -> {hedef}")
    except Exception as exc:
        print(f"Hata: Taşıma başarısız ({exc})")


def komut_sil(args: list[str]) -> None:
    zorla = "zorla" in [a.lower() for a in args]
    hedefler = [a for a in args if a.lower() != "zorla"]
    if not hedefler:
        print("Kullanım: sil [zorla] <dosya_veya_klasor>")
        return

    for hedef in hedefler:
        if not os.path.exists(hedef):
            print(f"Hata: '{hedef}' bulunamadı.")
            continue
        try:
            if os.path.isdir(hedef):
                if zorla:
                    shutil.rmtree(hedef)
                    print(f"Klasör silindi: {hedef}")
                else:
                    os.rmdir(hedef)
                    print(f"Boş klasör silindi: {hedef}")
            else:
                os.remove(hedef)
                print(f"Dosya silindi: {hedef}")
        except OSError as exc:
            print(f"Hata: '{hedef}' silinemedi ({exc}). Klasör doluysa 'sil zorla <klasor>' deneyin.")


def komut_oku(args: list[str]) -> None:
    if not args:
        print("Kullanım: oku <dosya_adi>")
        return
    try:
        with open(args[0], "r", encoding="utf-8", errors="replace") as f:
            print(f.read(), end="")
        print()
    except FileNotFoundError:
        print(f"Hata: '{args[0]}' bulunamadı.")


def komut_basi_sonu(args: list[str], mod: str) -> None:
    adet = 10
    kalan = list(args)
    if kalan and kalan[0].isdigit():
        adet = int(kalan[0])
        kalan = kalan[1:]
    if not kalan:
        print(f"Kullanım: {mod} [satir_sayisi] <dosya_adi>")
        return
    try:
        with open(kalan[0], "r", encoding="utf-8", errors="replace") as f:
            satirlar = f.readlines()
        secilen = satirlar[:adet] if mod == "basi" else satirlar[-adet:]
        print("".join(secilen), end="")
        if secilen and not secilen[-1].endswith("\n"):
            print()
    except FileNotFoundError:
        print(f"Hata: '{kalan[0]}' bulunamadı.")


def komut_bul_dosya(args: list[str]) -> None:
    if not args:
        print('Kullanım: bul_dosya [isim] "<desen>" [klasor]')
        return
    kalan = list(args)
    if kalan[0].lower() == "isim":
        kalan = kalan[1:]
    if not kalan:
        print('Kullanım: bul_dosya isim "<desen>"')
        return
    desen = kalan[0]
    kok = kalan[1] if len(kalan) > 1 else "."
    regex_desen = re.compile("^" + re.escape(desen).replace(r"\*", ".*").replace(r"\?", ".") + "$", re.IGNORECASE)
    for r_kok, _, dosyalar in os.walk(kok):
        for d in dosyalar:
            if regex_desen.match(d):
                print(os.path.join(r_kok, d))


def komut_icinde_ara(args: list[str]) -> None:
    if len(args) < 2:
        print('Kullanım: icinde_ara "<ifade>" <dosya_veya_klasor>')
        return
    ifade, hedef = args[0], args[1]
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return

    dosyalar = []
    if os.path.isdir(hedef):
        for r_kok, _, d_listesi in os.walk(hedef):
            for d in d_listesi:
                dosyalar.append(os.path.join(r_kok, d))
    else:
        dosyalar.append(hedef)

    for dosya in dosyalar:
        try:
            with open(dosya, "r", encoding="utf-8", errors="replace") as f:
                for no, satir in enumerate(f, 1):
                    if ifade in satir:
                        print(f"{dosya}:{no}: {satir.rstrip()}")
        except Exception:
            pass


def komut_sirala(args: list[str]) -> None:
    if not args:
        print("Kullanım: sirala <dosya_adi>")
        return
    try:
        with open(args[0], "r", encoding="utf-8", errors="replace") as f:
            satirlar = [s.rstrip("\r\n") for s in f.readlines()]
        for s in sorted(satirlar):
            print(s)
    except FileNotFoundError:
        print(f"Hata: '{args[0]}' bulunamadı.")


def komut_benzersiz(args: list[str]) -> None:
    if not args:
        print("Kullanım: benzersiz <dosya_adi>")
        return
    try:
        with open(args[0], "r", encoding="utf-8", errors="replace") as f:
            satirlar = [s.rstrip("\r\n") for s in f.readlines()]
        gorulen = set()
        for s in satirlar:
            if s not in gorulen:
                gorulen.add(s)
                print(s)
    except FileNotFoundError:
        print(f"Hata: '{args[0]}' bulunamadı.")


def komut_say(args: list[str]) -> None:
    if not args:
        print("Kullanım: say <dosya_adi>")
        return
    try:
        with open(args[0], "r", encoding="utf-8", errors="replace") as f:
            icerik = f.read()
        satir_sayisi = len(icerik.splitlines())
        kelime_sayisi = len(icerik.split())
        karakter_sayisi = len(icerik)
        print(f"Satır: {satir_sayisi} | Kelime: {kelime_sayisi} | Karakter: {karakter_sayisi}")
    except FileNotFoundError:
        print(f"Hata: '{args[0]}' bulunamadı.")


def komut_dosya_turu(args: list[str]) -> None:
    if not args:
        print("Kullanım: dosya_turu <dosya_adi>")
        return
    hedef = args[0]
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return
    if os.path.isdir(hedef):
        print("Klasör (dizin)")
        return
    if os.name != "nt":
        _, out, err = sis_calistir(["file", hedef])
        print((out or err).strip())
        return
    try:
        with open(hedef, "rb") as f:
            bas = f.read(16)
        if bas.startswith(b"MZ"):
            tanim = "Windows çalıştırılabilir dosyası (.exe / .dll)"
        elif bas.startswith(b"PK\x03\x04"):
            tanim = "ZIP / sıkıştırılmış arşiv veya ofis belgesi"
        elif bas.startswith(b"%PDF"):
            tanim = "PDF belgesi"
        else:
            try:
                bas.decode("utf-8")
                tanim = "Metin tabanlı dosya (UTF-8 / ASCII)"
            except UnicodeDecodeError:
                tanim = f"İkili (binary) dosya (ilk baytlar: {bas[:8].hex(' ')})"
        uzanti = os.path.splitext(hedef)[1] or "(uzantısız)"
        print(f"{hedef} -> {tanim} | Uzantı: {uzanti}")
    except Exception as exc:
        print(f"Hata: {exc}")


def komut_coz_base64(args: list[str]) -> None:
    if not args:
        print("Kullanım: coz_base64 <dosya_veya_metin>")
        return
    hedef = args[0]
    try:
        if os.path.exists(hedef):
            with open(hedef, "r", encoding="utf-8", errors="replace") as f:
                ham = "".join(f.read().split())
        else:
            ham = "".join(hedef.split())
        cozulen = base64.b64decode(ham, validate=False)
        print(cozulen.decode("utf-8", errors="replace"))
    except Exception as exc:
        print(f"Hata: Base64 çözülemedi ({exc})")


def komut_gorevler() -> None:
    if os.name == "nt":
        _, out, err = sis_calistir(["tasklist"])
    else:
        _, out, err = sis_calistir(["ps", "aux"])
    print((out or err).strip())


def komut_durdur(args: list[str]) -> None:
    if not args:
        print("Kullanım: durdur <program_veya_pid>")
        return
    hedef = args[0]
    if os.name == "nt":
        if hedef.isdigit():
            _, out, err = sis_calistir(["taskkill", "/PID", hedef, "/F"])
        else:
            _, out, err = sis_calistir(["taskkill", "/IM", hedef, "/F"])
    else:
        _, out, err = sis_calistir(["kill", hedef])
    print((out or err).strip() or "İşlem gönderildi.")


def komut_sistem_bilgi() -> None:
    print(f"Sistem: {platform.system()} {platform.release()} ({platform.version()})")
    print(f"Mimari: {platform.machine()}")
    print(f"Bilgisayar Adı: {platform.node()}")
    if os.name == "nt":
        _, out, _ = sis_calistir(["systeminfo"])
        for satir in out.splitlines()[:12]:
            print(satir)


def komut_disk_durumu() -> None:
    if os.name == "nt":
        _, out, err = sis_calistir(["wmic", "logicaldisk", "get", "DeviceID,FreeSpace,Size"])
        if out.strip():
            print(out.strip())
            return
    _, out, err = sis_calistir(["df", "-h"])
    print((out or err).strip())


def komut_klasor_boyutu(args: list[str]) -> None:
    hedef = args[0] if args else "."
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return
    if os.name != "nt":
        _, out, err = sis_calistir(["du", "-sh", hedef])
        print((out or err).strip())
        return
    toplam = 0
    for r_kok, _, dosyalar in os.walk(hedef):
        for d in dosyalar:
            try:
                toplam += os.path.getsize(os.path.join(r_kok, d))
            except OSError:
                pass
    mb = toplam / (1024 * 1024)
    print(f"{hedef}: {mb:.2f} MB ({toplam} bayt)")


def komut_izin_ver(args: list[str]) -> None:
    if not args:
        print("Kullanım: izin_ver [calistir] <dosya_adi>")
        return
    kalan = [a for a in args if a.lower() != "calistir"]
    if not kalan:
        print("Kullanım: izin_ver [calistir] <dosya_adi>")
        return
    hedef = kalan[0]
    if not os.path.exists(hedef):
        print(f"Hata: '{hedef}' bulunamadı.")
        return
    if os.name != "nt":
        _, out, err = sis_calistir(["chmod", "+x", hedef])
        print((out or err).strip() or f"Çalıştırma izni verildi: {hedef}")
    else:
        kullanici = os.environ.get("USERNAME") or os.getlogin()
        _, out, err = sis_calistir(["icacls", hedef, "/grant", f"{kullanici}:F"])
        print((out or err).strip())


def komut_baglan(args: list[str]) -> None:
    if not args:
        print("Kullanım: baglan <kullanici@sunucu> [port]")
        return
    hedef = args[0]
    port = args[1] if len(args) > 1 else "22"
    sis_calistir(["ssh", hedef, "-p", port], etkilesimli=True)


def komut_yokla(args: list[str]) -> None:
    if not args:
        print("Kullanım: yokla <adres>")
        return
    adres = args[0]
    if os.name == "nt":
        _, out, err = sis_calistir(["ping", "-n", "4", adres])
    else:
        _, out, err = sis_calistir(["ping", "-c", "4", adres])
    print((out or err).strip())


def komut_ag_bilgi() -> None:
    komut = ["ipconfig"] if os.name == "nt" else ["ip", "a"]
    _, out, err = sis_calistir(komut)
    print((out or err).strip())


def komut_portlar() -> None:
    komut = ["netstat", "-ano"] if os.name == "nt" else ["ss", "-tuln"]
    _, out, err = sis_calistir(komut)
    print((out or err).strip())


def komut_indir(args: list[str]) -> None:
    if not args:
        print("Kullanım: indir <url> [cikti_dosyasi]")
        return
    url = args[0]
    cikti = args[1] if len(args) > 1 else (os.path.basename(url.split("?")[0]) or "indirilen_dosya")
    try:
        urllib.request.urlretrieve(url, cikti)
        print(f"İndirildi: {cikti}")
    except Exception as exc:
        print(f"Hata: İndirme başarısız ({exc})")


def komut_sikistir(args: list[str]) -> None:
    if len(args) < 2:
        print("Kullanım: sikistir <arsiv_adi.zip> <dosya_veya_klasor>")
        return
    arsiv_adi, kaynak = args[0], args[1]
    if not arsiv_adi.lower().endswith(".zip"):
        arsiv_adi += ".zip"
    if not os.path.exists(kaynak):
        print(f"Hata: '{kaynak}' bulunamadı.")
        return
    try:
        with zipfile.ZipFile(arsiv_adi, "w", zipfile.ZIP_DEFLATED) as zf:
            if os.path.isdir(kaynak):
                for r_kok, _, dosyalar in os.walk(kaynak):
                    for d in dosyalar:
                        tam = os.path.join(r_kok, d)
                        rel = os.path.relpath(tam, os.path.dirname(os.path.abspath(kaynak)))
                        zf.write(tam, rel)
            else:
                zf.write(kaynak, os.path.basename(kaynak))
        print(f"Arşiv oluşturuldu: {arsiv_adi}")
    except Exception as exc:
        print(f"Hata: Sıkıştırma başarısız ({exc})")


def komut_arsiv_ac(args: list[str]) -> None:
    if not args:
        print("Kullanım: arsiv_ac <arsiv_adi.zip> [hedef_klasor]")
        return
    arsiv_adi = args[0]
    hedef = args[1] if len(args) > 1 else "."
    if not os.path.exists(arsiv_adi):
        print(f"Hata: '{arsiv_adi}' bulunamadı.")
        return
    try:
        with zipfile.ZipFile(arsiv_adi, "r") as zf:
            zf.extractall(hedef)
        print(f"Arşiv açıldı: {arsiv_adi} -> {hedef}")
    except Exception as exc:
        print(f"Hata: Arşiv açılamadı ({exc})")


def yardim_yazdir() -> None:
    print("Temel komutlar: liste, git, neredeyim, ac, olustur_klasor, olustur_dosya, kopyala, tasi, sil")
    print("Metin/arama:    oku, basi, sonu, bul_dosya, icinde_ara, sirala, benzersiz, say, dosya_turu, coz_base64")
    print("Sistem/ağ/arşiv: gorevler, durdur, sistem_bilgi, disk_durumu, klasor_boyutu, izin_ver, kimim, baglan, yokla, ag_bilgi, portlar, indir, sikistir, arsiv_ac")
    print("Çıkış:           cik, cikis, çıkış")


def satiri_isle(satir: str) -> bool:
    parcalar = parcala_girdi(satir)
    if not parcalar:
        return True

    komut = parcalar[0].lower()
    args = parcalar[1:]

    if komut in ("cik", "cikis", "çıkış", "kapat", "exit", "quit"):
        return False
    if komut in ("yardim", "yardım", "help", "?"):
        yardim_yazdir()
        return True
    if komut == "liste":
        komut_liste(args)
    elif komut == "git":
        komut_git(args)
    elif komut == "neredeyim":
        print(os.getcwd())
    elif komut == "ac":
        komut_ac(args)
    elif komut == "olustur_klasor":
        komut_olustur_klasor(args)
    elif komut == "olustur_dosya":
        komut_olustur_dosya(args)
    elif komut == "kopyala":
        komut_kopyala(args)
    elif komut == "tasi":
        komut_tasi(args)
    elif komut == "sil":
        komut_sil(args)
    elif komut == "oku":
        komut_oku(args)
    elif komut in ("basi", "sonu"):
        komut_basi_sonu(args, komut)
    elif komut == "bul_dosya":
        komut_bul_dosya(args)
    elif komut == "icinde_ara":
        komut_icinde_ara(args)
    elif komut == "sirala":
        komut_sirala(args)
    elif komut == "benzersiz":
        komut_benzersiz(args)
    elif komut == "say":
        komut_say(args)
    elif komut == "dosya_turu":
        komut_dosya_turu(args)
    elif komut == "coz_base64":
        komut_coz_base64(args)
    elif komut == "gorevler":
        komut_gorevler()
    elif komut == "durdur":
        komut_durdur(args)
    elif komut == "sistem_bilgi":
        komut_sistem_bilgi()
    elif komut == "disk_durumu":
        komut_disk_durumu()
    elif komut == "klasor_boyutu":
        komut_klasor_boyutu(args)
    elif komut == "izin_ver":
        komut_izin_ver(args)
    elif komut == "kimim":
        print(os.environ.get("USERNAME") or os.environ.get("USER") or (os.getlogin() if hasattr(os, "getlogin") else ""))
    elif komut == "baglan":
        komut_baglan(args)
    elif komut == "yokla":
        komut_yokla(args)
    elif komut == "ag_bilgi":
        komut_ag_bilgi()
    elif komut == "portlar":
        komut_portlar()
    elif komut == "indir":
        komut_indir(args)
    elif komut == "sikistir":
        komut_sikistir(args)
    elif komut == "arsiv_ac":
        komut_arsiv_ac(args)
    else:
        print(f"Tanınmayan komut: '{parcalar[0]}'. Komutları görmek için 'yardim' yazabilirsiniz.")

    return True


def main() -> None:
    if os.name == "nt":
        try:
            ctypes.windll.kernel32.SetConsoleOutputCP(65001)
            ctypes.windll.kernel32.SetConsoleCP(65001)
        except Exception:
            pass

    print("Türkçe Komut İstemcisi hazır. Komutları görmek için 'yardim', çıkmak için 'cikis' yaz.")
    while True:
        try:
            girdi = input("tr-komut> ")
            if not satiri_isle(girdi):
                print("Oturum kapatıldı.")
                break
        except (EOFError, KeyboardInterrupt):
            print("\nOturum kapatıldı.")
            break


if __name__ == "__main__":
    main()