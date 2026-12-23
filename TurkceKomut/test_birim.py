# -*- coding: utf-8 -*-
import ast
import base64
import builtins
import contextlib
import ctypes
import importlib.util
import io
import os
import re
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock
import zipfile

import komut
import tr_komut
from tr_komut.commands import ag as cmd_ag
from tr_komut.commands import arsiv as cmd_arsiv
from tr_komut.commands import metin as cmd_metin
from tr_komut.commands import sistem as cmd_sistem
from tr_komut.core import engine as core_engine
from tr_komut.platform import posix as platform_posix
from tr_komut.platform import process as platform_process
from tr_komut.platform import win32 as platform_win32
from tr_komut.ui import console as ui_console
from tr_komut.ui import repl as ui_repl


class TestParcalaVeZincir(unittest.TestCase):
    def test_tirnakli_arguman_uyarisiz_ve_bos_token_olmadan_ayrisir(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            parcalar = komut.parcala_girdi('icinde_ara "gizli_anahtar" notlar.txt')
        self.assertEqual(parcalar, ["icinde_ara", "gizli_anahtar", "notlar.txt"])
        self.assertEqual(buf.getvalue(), "")

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            parcalar = komut.parcala_girdi('bul_dosya isim "*.txt" DenemeKlasoru')
        self.assertEqual(parcalar, ["bul_dosya", "isim", "*.txt", "DenemeKlasoru"])
        self.assertEqual(buf.getvalue(), "")

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            parcalar = komut.parcala_girdi("oku 'bosluklu dosya adi.txt'")
        self.assertEqual(parcalar, ["oku", "bosluklu dosya adi.txt"])
        self.assertEqual(buf.getvalue(), "")

    def test_bos_tirnakli_arguman(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            parcalar = komut.parcala_girdi('icinde_ara "" notlar.txt')
        self.assertEqual(parcalar, ["icinde_ara", "", "notlar.txt"])
        self.assertEqual(buf.getvalue(), "")

    def test_ic_ice_farkli_tirnaklar_bozulmaz(self):
        self.assertEqual(
            komut.parcala_girdi('icinde_ara "don\'t" notlar.txt'),
            ["icinde_ara", "don't", "notlar.txt"],
        )
        self.assertEqual(
            komut.parcala_girdi("icinde_ara '\"' notlar.txt"),
            ["icinde_ara", '"', "notlar.txt"],
        )

    def test_kapanmamis_tirnak_otomatik_kapanir(self):
        self.assertEqual(
            komut.parcala_girdi('icinde_ara "merhaba dunya'),
            ["icinde_ara", "merhaba dunya"],
        )

    def test_tirnak_sonrasi_bitisik_metin_ayrilir(self):
        parcalar = komut.parcala_girdi('oku "not.txt"ek')
        self.assertEqual(parcalar, ["oku", "not.txt", "ek"])

    def test_utf8_bom_ile_baslayan_girdi_temizlenir(self):
        self.assertEqual(komut.parcala_girdi("\ufeffneredeyim"), ["neredeyim"])
        self.assertEqual(komut.zincir_bol("\ufeffneredeyim && liste"), [("neredeyim", "&&"), ("liste", None)])

    def test_zincir_bol_windows_ters_egik_cizgili_yol(self):
        sonuc = komut.zincir_bol('git "C:\\Deneme\\" && liste ; neredeyim')
        self.assertEqual(
            sonuc,
            [
                ('git "C:\\Deneme\\"', "&&"),
                ("liste", ";"),
                ("neredeyim", None),
            ],
        )


class TestBitisikKomutAyir(unittest.TestCase):
    def test_komut_olmayan_kelimeler_bolunmez(self):
        for kelime in ("silah", "github", "sayfa", "aciklama", "okuma", "sil_dosya", "git2", "?abc"):
            with self.subTest(kelime=kelime):
                self.assertEqual(komut.bitisik_komutu_ayir(kelime), kelime)

    def test_silah_yazilinca_ah_dosyasi_silinmez(self):
        eski = os.getcwd()
        gecici = tempfile.mkdtemp(prefix="tr_komut_guvenli_")
        try:
            os.chdir(gecici)
            with open("ah", "w", encoding="utf-8") as f:
                f.write("korunmali")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                devam = komut.satiri_isle("silah")
            self.assertTrue(devam)
            self.assertTrue(os.path.exists("ah"))
            self.assertIn("Tanınmayan komut: 'silah'", buf.getvalue())
        finally:
            os.chdir(eski)
            shutil.rmtree(gecici, ignore_errors=True)

    def test_gecerli_bitisik_kullanimlar_ayrilir(self):
        self.assertEqual(komut.bitisik_komutu_ayir("git(Proje)"), "git Proje")
        self.assertEqual(komut.bitisik_komutu_ayir('liste("Deneme Klasoru")'), 'liste "Deneme Klasoru"')
        self.assertEqual(komut.bitisik_komutu_ayir('oku"notlar.txt"'), 'oku "notlar.txt"')
        self.assertEqual(komut.bitisik_komutu_ayir("oku'notlar.txt'"), "oku 'notlar.txt'")
        self.assertEqual(komut.bitisik_komutu_ayir("git.."), "git ..")
        self.assertEqual(komut.bitisik_komutu_ayir("liste./alt"), "liste ./alt")
        self.assertEqual(komut.bitisik_komutu_ayir("GİT(Proje)"), "git Proje")
        self.assertEqual(
            komut.bitisik_komutu_ayir('İÇİNDE_ARA("test" notlar.txt)'),
            'icinde_ara "test" notlar.txt',
        )

    def test_eslesmeyen_ara_parantezler_kirpilmaz(self):
        self.assertEqual(komut.bitisik_komutu_ayir("git(a) (b)"), "git (a) (b)")


class TestTurkceDilVeTakmaAdlar(unittest.TestCase):
    def test_tr_lower_kurallari(self):
        self.assertEqual(komut.tr_lower("İSTANBUL"), "istanbul")
        self.assertEqual(komut.tr_lower("ISPARTA"), "ısparta")
        self.assertEqual(komut.tr_lower("ÇĞİIÖŞÜ"), "çğiıöşü")
        self.assertEqual(komut.tr_lower("I\u0307NDİR"), "indir")

    def test_komut_normallestir(self):
        ornekler = {
            "ÇIKIŞ": "cikis",
            "CIKIS": "cikis",
            "ÇIK": "cik",
            "AÇ": "ac",
            "TAŞI": "tasi",
            "SİL": "sil",
            "GİT": "git",
            "İÇİNDE_ARA": "icinde_ara",
            "SIRALA": "sirala",
            "OLUŞTUR_KLASÖR": "olustur_klasor",
            "OLUŞTUR_DOSYA": "olustur_dosya",
            "SIKIŞTIR": "sikistir",
            "ARŞİV_AÇ": "arsiv_ac",
            "ÇÖZ_BASE64": "coz_base64",
            "DOSYA_TÜRÜ": "dosya_turu",
            "KLASÖR_BOYUTU": "klasor_boyutu",
            "AĞ_BİLGİ": "ag_bilgi",
            "GÖREVLER": "gorevler",
            "BAŞI": "basi",
            "BAĞLAN": "baglan",
            "GİZLİ": "gizli",
            "ÇALIŞTIR": "calistir",
        }
        for girdi, beklenen in ornekler.items():
            with self.subTest(girdi=girdi):
                self.assertEqual(komut.komut_normallestir(girdi), beklenen)

    def test_komutlar_ara_turkce_ve_buyuk_harf(self):
        self.assertIn("sil", [k for k, _ in komut.komutlar_ara("SİL")])
        self.assertIn("indir", [k for k, _ in komut.komutlar_ara("İND")])
        self.assertIn("sıkıştır", [k for k, _ in komut.komutlar_ara("sık")])
        self.assertIn("aç", [k for k, _ in komut.komutlar_ara("AÇ")])
        self.assertIn("taşı", [k for k, _ in komut.komutlar_ara("TAŞ")])
        self.assertIn("arşiv_aç", [k for k, _ in komut.komutlar_ara("arşiv")])
        self.assertIn("içinde_ara", [k for k, _ in komut.komutlar_ara("İÇİN")])
        self.assertIn("liste", [k for k, _ in komut.komutlar_ara("LISTE")])
        cik_adaylari = [k for k, _ in komut.komutlar_ara("ÇIK")]
        self.assertIn("çık", cik_adaylari)
        self.assertIn("çıkış", cik_adaylari)

    def test_turkce_komutlar_ucdan_uca_calisir(self):
        eski = os.getcwd()
        gecici = tempfile.mkdtemp(prefix="tr_komut_ucdan_uca_")
        try:
            os.chdir(gecici)

            with open("notlar.txt", "w", encoding="utf-8") as f:
                f.write("armut\nelma\ngizli_anahtar=42\n")
            with open("b64.txt", "w", encoding="utf-8") as f:
                f.write(base64.b64encode("Türkçe Merhaba!".encode("utf-8")).decode("ascii"))
            with open("İstanbul.txt", "w", encoding="utf-8") as f:
                f.write("i harfi")
            with open("ırmak.txt", "w", encoding="utf-8") as f:
                f.write("ı harfi")

            # Çıkış komutları
            for cikis_cmd in ("çık", "ÇIK", "ÇIKIŞ", "CIKIS"):
                devam, basarili = komut.tek_komutu_calistir([cikis_cmd])
                self.assertFalse(devam)
                self.assertTrue(basarili)

            # Yardım
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                devam, basarili = komut.tek_komutu_calistir(["YARDIM"])
            self.assertTrue(devam and basarili)
            self.assertIn("Temel komutlar:", buf.getvalue())

            # oluştur_klasör, git, oluştur_dosya, taşı, git geri, sil zorla
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("oluştur_klasör YeniKlasor"))[1])
                self.assertTrue(os.path.isdir("YeniKlasor"))
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("GİT YeniKlasor"))[1])
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("OLUŞTUR_DOSYA deneme.txt"))[1])
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("taşı deneme.txt tasinan.txt"))[1])
                self.assertTrue(os.path.isfile("tasinan.txt"))
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("GİT GERİ"))[1])
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("SİL ZORLA YeniKlasor"))[1])
                self.assertFalse(os.path.exists("YeniKlasor"))

            # içinde_ara tırnaklı argümanla çalışmalı
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                devam, basarili = komut.tek_komutu_calistir(
                    komut.parcala_girdi('İÇİNDE_ARA "gizli_anahtar" notlar.txt')
                )
            self.assertTrue(devam and basarili)
            self.assertIn("gizli_anahtar=42", buf.getvalue())

            # bul_dosya İ/I ayrımı ve tırnaklı desen
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                devam, basarili = komut.tek_komutu_calistir(
                    komut.parcala_girdi('BUL_DOSYA İSİM "İ*"')
                )
            self.assertTrue(devam and basarili)
            self.assertIn("İstanbul.txt", buf.getvalue())
            self.assertNotIn("ırmak.txt", buf.getvalue())

            # başı, sırala, dosya_türü, çöz_base64, sıkıştır, arşiv_aç
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("başı 1 notlar.txt"))[1])
            self.assertEqual(buf.getvalue().strip(), "armut")

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("sırala notlar.txt"))[1])
            self.assertEqual(buf.getvalue().splitlines(), ["armut", "elma", "gizli_anahtar=42"])

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("çöz_base64 b64.txt"))[1])
            self.assertEqual(buf.getvalue().strip(), "Türkçe Merhaba!")

            with contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("sıkıştır paket.zip notlar.txt"))[1])
                self.assertTrue(zipfile.is_zipfile("paket.zip"))
                self.assertTrue(komut.tek_komutu_calistir(komut.parcala_girdi("arşiv_aç paket.zip acilan"))[1])
                self.assertTrue(os.path.isfile(os.path.join("acilan", "notlar.txt")))
        finally:
            os.chdir(eski)
            shutil.rmtree(gecici, ignore_errors=True)


class TestEncodingVeAltSurec(unittest.TestCase):
    def test_alt_surec_metin_coz_utf8_cp857_cp1254(self):
        ornek = "Türkçe karakter testi: çğıİöşü ÇĞÖŞÜ"
        self.assertEqual(komut.alt_surec_metin_coz(ornek.encode("utf-8")), ornek)
        self.assertEqual(komut.alt_surec_metin_coz(b"\xef\xbb\xbf" + ornek.encode("utf-8")), ornek)
        self.assertEqual(komut.alt_surec_metin_coz(ornek.encode("utf-16")), ornek)
        self.assertEqual(komut.alt_surec_metin_coz(ornek.encode("cp857")), ornek)
        self.assertEqual(komut.alt_surec_metin_coz(ornek.encode("cp1254")), ornek)

        # Ayrıştırıcı özel baytların olmadığı kısa metinlerde de doğru kodlamayı seçmeli
        kisa_cp857 = "çöşğ çalışma"
        kisa_cp1254 = "ışık ğüöş güneş"
        self.assertEqual(komut.alt_surec_metin_coz(kisa_cp857.encode("cp857")), kisa_cp857)
        self.assertEqual(komut.alt_surec_metin_coz(kisa_cp1254.encode("cp1254")), kisa_cp1254)
        self.assertEqual(komut.alt_surec_metin_coz(b"satir1\r\nsatir2\r\n"), "satir1\nsatir2\n")

    def test_sis_calistir_farkli_kodlamalari_dogru_cozer(self):
        metin = "Ağ bağlantısı: Şehir içi ışık ölçümü"
        for kodlama in ("utf-8", "cp857", "cp1254"):
            with self.subTest(kodlama=kodlama):
                kod, out, err = komut.sis_calistir([
                    sys.executable,
                    "-c",
                    f"import sys; sys.stdout.buffer.write({metin!r}.encode({kodlama!r}))",
                ])
                self.assertEqual(kod, 0)
                self.assertEqual(out, metin)
                self.assertEqual(err, "")

    def test_konsol_utf8_ayarla_guvenli_calisir(self):
        komut.konsol_utf8_ayarla()
        if hasattr(sys.stdout, "encoding") and sys.stdout.encoding:
            self.assertEqual(sys.stdout.encoding.lower().replace("_", "-"), "utf-8")


class TestGuvenlikKorumalari(unittest.TestCase):
    def test_arsiv_ac_zip_slip_ve_mutlak_yol_engellenir(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_zipslip_")
        try:
            hedef = os.path.join(gecici, "hedef")
            os.makedirs(hedef, exist_ok=True)

            # 1) ../ ile üst dizine kaçış
            zip_ust = os.path.join(gecici, "kotu_ust.zip")
            with zipfile.ZipFile(zip_ust, "w") as zf:
                zf.writestr("normal.txt", "ok")
                zf.writestr("../kacak.txt", "tehlikeli")

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                sonuc = komut.komut_arsiv_ac([zip_ust, hedef])
            self.assertFalse(sonuc)
            self.assertIn("Güvenlik engeli", buf.getvalue())
            self.assertFalse(os.path.exists(os.path.join(gecici, "kacak.txt")))
            # Atomik ret: normal.txt bile çıkarılmamalı
            self.assertFalse(os.path.exists(os.path.join(hedef, "normal.txt")))

            # 2) Benzer önekli kardeş klasöre kaçış (../hedef_baska/evil.txt)
            zip_kardes = os.path.join(gecici, "kotu_kardes.zip")
            with zipfile.ZipFile(zip_kardes, "w") as zf:
                zf.writestr("../hedef_baska/evil.txt", "tehlikeli")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(komut.komut_arsiv_ac([zip_kardes, hedef]))
            self.assertFalse(os.path.exists(os.path.join(gecici, "hedef_baska", "evil.txt")))

            # 3) Mutlak yollar
            for mutlak in ("/etc/passwd", "C:/Windows/kotu.txt"):
                zip_mutlak = os.path.join(gecici, "kotu_mutlak.zip")
                with zipfile.ZipFile(zip_mutlak, "w") as zf:
                    zf.writestr(mutlak, "tehlikeli")
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertFalse(komut.komut_arsiv_ac([zip_mutlak, hedef]))
        finally:
            shutil.rmtree(gecici, ignore_errors=True)

    def test_baglan_ssh_enjeksiyon_ve_port_dogrulama(self):
        with mock.patch.object(cmd_ag, "sis_calistir") as sahte_sis:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(komut.komut_baglan(["-oProxyCommand=calc"]))
                self.assertFalse(komut.komut_baglan(["user@host", "abc"]))
                self.assertFalse(komut.komut_baglan(["user@host", "0"]))
                self.assertFalse(komut.komut_baglan(["user@host", "70000"]))
                self.assertFalse(komut.komut_baglan(["user host", "22"]))
            sahte_sis.assert_not_called()

            sahte_sis.return_value = (0, "", "")
            self.assertTrue(komut.komut_baglan(["user@example.com", "2222"]))
            sahte_sis.assert_called_once_with(
                ["ssh", "-p", "2222", "--", "user@example.com"],
                etkilesimli=True,
            )

    def test_yokla_gecersiz_bayrak_ve_adres_reddedilir(self):
        with mock.patch.object(cmd_ag, "sis_calistir") as sahte_sis:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(komut.komut_yokla(["-t"]))
                self.assertFalse(komut.komut_yokla(["/t"]))
                self.assertFalse(komut.komut_yokla(["127.0.0.1 && calc"]))
            sahte_sis.assert_not_called()

    def test_indir_sema_kontrolu_ve_guvenli_akimli_indirme(self):
        eski = os.getcwd()
        gecici = tempfile.mkdtemp(prefix="tr_komut_indir_")
        try:
            os.chdir(gecici)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(komut.komut_indir(["file:///C:/Windows/win.ini", "sizan.txt"]))
                self.assertFalse(komut.komut_indir(["ftp://example.com/dosya.txt"]))
                self.assertFalse(komut.komut_indir(["http://"]))
            self.assertFalse(os.path.exists("sizan.txt"))

            class SahteYanit(io.BytesIO):
                def __init__(self, veri: bytes, son_url: str):
                    super().__init__(veri)
                    self._son_url = son_url

                def geturl(self) -> str:
                    return self._son_url

                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    self.close()

            with mock.patch.object(
                cmd_ag.urllib.request,
                "urlopen",
                return_value=SahteYanit(b"merhaba icerik", "https://example.com/rapor.txt"),
            ) as sahte_ac:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertTrue(komut.komut_indir(["https://example.com/rapor.txt?v=1"]))
                self.assertEqual(sahte_ac.call_args.kwargs.get("timeout"), komut.VARSAYILAN_INDIRME_ZAMAN_ASIMI)
                with open("rapor.txt", "rb") as f:
                    self.assertEqual(f.read(), b"merhaba icerik")

            # Yönlendirme ile file:// şemasına geçiş engellenmeli
            with mock.patch.object(
                cmd_ag.urllib.request,
                "urlopen",
                return_value=SahteYanit(b"gizli", "file:///etc/passwd"),
            ):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertFalse(komut.komut_indir(["https://example.com/yonlendir", "yonlenen.txt"]))
                self.assertFalse(os.path.exists("yonlenen.txt"))
        finally:
            os.chdir(eski)
            shutil.rmtree(gecici, ignore_errors=True)

    def test_izin_ver_windows_rx_yetkisi_kullanir(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_izin_")
        try:
            dosya = os.path.join(gecici, "ornek.bat")
            with open(dosya, "w", encoding="utf-8") as f:
                f.write("@echo off\n")

            with mock.patch.object(cmd_sistem, "sis_calistir", return_value=(0, "OK", "")) as sahte_sis:
                with mock.patch.object(cmd_sistem, "aktif_kullanici_adi", return_value="TestKullanici"):
                    with contextlib.redirect_stdout(io.StringIO()):
                        sonuc = komut.komut_izin_ver(["calistir", dosya])
                self.assertTrue(sonuc)
                if os.name == "nt":
                    sahte_sis.assert_called_once_with(
                        ["icacls", dosya, "/grant", "TestKullanici:RX"]
                    )
                else:
                    sahte_sis.assert_called_once_with(["chmod", "+x", dosya])
        finally:
            shutil.rmtree(gecici, ignore_errors=True)


class TestCokmeVeUcDurumKorumalari(unittest.TestCase):
    def test_sis_calistir_timeout_ve_etkilesimli_filenotfound(self):
        kod, _, err = komut.sis_calistir(
            [sys.executable, "-c", "import time; time.sleep(5)"],
            zaman_asimi=0.2,
        )
        self.assertNotEqual(kod, 0)
        self.assertIn("zaman aşımına uğradı", err)

        kod2, _, err2 = komut.sis_calistir(["olmayan_sistem_komutu_xyz_999"], etkilesimli=True)
        self.assertEqual(kod2, 1)
        self.assertIn("Sistem komutu bulunamadı", err2)

    def test_main_beklenmeyen_hatada_cokmez(self):
        girdiler = iter(["patlat", "cikis"])

        def sahte_girdi(_self):
            return next(girdiler)

        def sahte_isle(satir: str) -> bool:
            if satir == "patlat":
                raise RuntimeError("deneme istisnasi")
            return False

        buf = io.StringIO()
        with (
            mock.patch.object(ui_repl.AramaUI, "girdi_isle", sahte_girdi),
            mock.patch.object(ui_repl, "satiri_isle", sahte_isle),
            contextlib.redirect_stdout(buf),
        ):
            komut.main()
        cikti = buf.getvalue()
        self.assertIn("Beklenmeyen hata: deneme istisnasi", cikti)
        self.assertIn("Oturum kapatıldı.", cikti)

    def test_sil_aktif_dizin_korumasi_buyuk_kucuk_harf(self):
        eski = os.getcwd()
        gecici = tempfile.mkdtemp(prefix="tr_komut_sil_")
        try:
            alt = os.path.join(gecici, "AltKlasor")
            os.makedirs(alt, exist_ok=True)
            os.chdir(alt)
            with contextlib.redirect_stdout(io.StringIO()):
                if os.name == "nt":
                    self.assertFalse(komut.komut_sil(["zorla", gecici.lower()]))
                    self.assertFalse(komut.komut_sil(["zorla", gecici.upper()]))
                self.assertFalse(komut.komut_sil(["zorla", gecici]))
            self.assertTrue(os.path.isdir(alt))
        finally:
            os.chdir(eski)
            shutil.rmtree(gecici, ignore_errors=True)

    def test_kopyala_kendi_icine_ve_dosya_uzerine_engellenir(self):
        eski = os.getcwd()
        gecici = tempfile.mkdtemp(prefix="tr_komut_kopyala_")
        try:
            os.chdir(gecici)
            os.makedirs("Proje", exist_ok=True)
            with open("Proje/a.txt", "w", encoding="utf-8") as f:
                f.write("veri")
            with open("hedef_dosya.txt", "w", encoding="utf-8") as f:
                f.write("dosya")

            with contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(komut.komut_kopyala(["Proje", os.path.join("Proje", "alt")]))
                self.assertFalse(komut.komut_kopyala(["Proje", "Proje"]))
                self.assertFalse(komut.komut_kopyala(["Proje", "hedef_dosya.txt"]))
        finally:
            os.chdir(eski)
            shutil.rmtree(gecici, ignore_errors=True)

    def test_sikistir_kendi_arsivini_dahil_etmez_ve_bos_klasoru_korur(self):
        eski = os.getcwd()
        gecici = tempfile.mkdtemp(prefix="tr_komut_sikistir_")
        try:
            os.chdir(gecici)
            with open("veri.txt", "w", encoding="utf-8") as f:
                f.write("icerik")
            os.makedirs("bos_klasor", exist_ok=True)

            with contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(komut.komut_sikistir(["yedek.zip", "."]))

            with zipfile.ZipFile("yedek.zip", "r") as zf:
                isimler = [ad.replace("\\", "/") for ad in zf.namelist()]

            self.assertFalse(any(ad.endswith("yedek.zip") for ad in isimler))
            self.assertTrue(any(ad.endswith("veri.txt") for ad in isimler))
            self.assertTrue(any(ad.endswith("bos_klasor/") for ad in isimler))
        finally:
            os.chdir(eski)
            shutil.rmtree(gecici, ignore_errors=True)

    def test_sonu_ve_basi_sifir_satir_bos_cikti_verir(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_sonu_")
        try:
            dosya = os.path.join(gecici, "not.txt")
            with open(dosya, "w", encoding="utf-8") as f:
                f.write("satir1\nsatir2\nsatir3\n")

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertTrue(komut.komut_basi_sonu(["0", dosya], "sonu"))
            self.assertEqual(buf.getvalue(), "")

            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                self.assertTrue(komut.komut_basi_sonu(["0", dosya], "basi"))
            self.assertEqual(buf2.getvalue(), "")
        finally:
            shutil.rmtree(gecici, ignore_errors=True)

    def test_liste_dosya_verildiginde_cokmez(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_liste_")
        try:
            dosya = os.path.join(gecici, "tek.txt")
            with open(dosya, "w", encoding="utf-8") as f:
                f.write("x")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertFalse(komut.komut_liste([dosya]))
            self.assertIn("bir klasör değil", buf.getvalue())
        finally:
            shutil.rmtree(gecici, ignore_errors=True)

    def test_kimim_getlogin_hatasinda_cokmez(self):
        temiz_env = {k: v for k, v in os.environ.items() if k not in ("USERNAME", "USER")}
        with (
            mock.patch.dict(os.environ, temiz_env, clear=True),
            mock.patch.object(platform_process.getpass, "getuser", side_effect=OSError("yok")),
            mock.patch.object(os, "getlogin", side_effect=OSError("yok")),
        ):
            self.assertEqual(komut.aktif_kullanici_adi(), "")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                devam, basarili = komut.tek_komutu_calistir(["kimim"])
            self.assertTrue(devam and basarili)
            self.assertIn("bilinmiyor", buf.getvalue())

    def test_disk_durumu_shutil_disk_usage_kullanir(self):
        with mock.patch.object(cmd_sistem, "sis_calistir") as sahte_sis:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                sonuc = komut.komut_disk_durumu()
            self.assertTrue(sonuc)
            sahte_sis.assert_not_called()
            cikti = buf.getvalue()
            self.assertIn("Sürücü", cikti)
            self.assertIn("GB", cikti)
            self.assertIn("%", cikti)


class TestKonsolUIVeTasinabilirlik(unittest.TestCase):
    def test_windows_disi_ortamda_import_ve_input_fallback(self):
        gercek_import = builtins.__import__

        def sahte_import(ad, *args, **kwargs):
            if ad == "msvcrt":
                raise ModuleNotFoundError("No module named 'msvcrt'")
            return gercek_import(ad, *args, **kwargs)

        win32_spec = importlib.util.spec_from_file_location("win32_posix_test", platform_win32.__file__)
        win32_mod = importlib.util.module_from_spec(win32_spec)
        platform_init = os.path.join(os.path.dirname(platform_win32.__file__), "__init__.py")
        plat_spec = importlib.util.spec_from_file_location("platform_posix_test", platform_init)
        plat_mod = importlib.util.module_from_spec(plat_spec)

        with (
            mock.patch.object(os, "name", "posix"),
            mock.patch.object(builtins, "__import__", side_effect=sahte_import),
        ):
            win32_spec.loader.exec_module(win32_mod)
            plat_spec.loader.exec_module(plat_mod)

            self.assertIsNone(win32_mod.msvcrt)
            self.assertIsNone(win32_mod.kernel32)
            self.assertIsNone(plat_mod.msvcrt)
            self.assertIsNone(plat_mod.kernel32)
            self.assertIsNone(plat_mod.get_stdout_handle())
            self.assertIsNone(plat_mod.get_console_screen_buffer_info())

            ui = ui_console.AramaUI()
            with (
                mock.patch.object(builtins, "input", return_value="neredeyim") as sahte_input,
                mock.patch.object(sys.stdin, "isatty", return_value=False),
            ):
                self.assertEqual(ui.girdi_isle(), "neredeyim")
                sahte_input.assert_called_once_with("tr-komut> ")

    def test_readline_tamamlayici_windows_disinda_calisir(self):
        sahte_readline = types.ModuleType("readline")
        kayitli = {}

        def sahte_set_completer(fn):
            kayitli["fn"] = fn

        def sahte_parse_and_bind(kural):
            kayitli["kural"] = kural

        sahte_readline.set_completer = sahte_set_completer
        sahte_readline.parse_and_bind = sahte_parse_and_bind

        with (
            mock.patch.object(os, "name", "posix"),
            mock.patch.dict(sys.modules, {"readline": sahte_readline}),
        ):
            self.assertTrue(ui_console._readline_hazirla())
            self.assertEqual(kayitli["kural"], "tab: complete")
            self.assertEqual(kayitli["fn"]("sık", 0), "sıkıştır")
            self.assertIsNone(kayitli["fn"]("sık", 1))

    @unittest.skipUnless(os.name == "nt", "Windows ctypes testi")
    def test_ctypes_64bit_argtypes_ve_invalid_handle(self):
        self.assertIsNotNone(platform_win32.kernel32)
        fonksiyonlar = (
            "GetStdHandle",
            "GetConsoleScreenBufferInfo",
            "SetConsoleCursorPosition",
            "SetConsoleTextAttribute",
            "WriteConsoleW",
            "ReadConsoleOutputW",
            "WriteConsoleOutputW",
            "SetConsoleOutputCP",
            "SetConsoleCP",
            "GetOEMCP",
            "GetACP",
            "GetLogicalDrives",
        )
        for ad in fonksiyonlar:
            with self.subTest(fonksiyon=ad):
                fn = getattr(platform_win32.kernel32, ad)
                self.assertIsNotNone(fn.argtypes)
                self.assertIsNotNone(fn.restype)

        self.assertEqual(platform_win32.kernel32.GetStdHandle.restype, platform_win32.wintypes.HANDLE)
        self.assertEqual(platform_win32.INVALID_HANDLE_VALUE, ctypes.c_void_p(-1).value)

        with mock.patch.object(
            platform_win32.kernel32,
            "GetStdHandle",
            return_value=platform_win32.INVALID_HANDLE_VALUE,
        ):
            self.assertIsNone(platform_win32.get_stdout_handle())
        with mock.patch.object(platform_win32.kernel32, "GetStdHandle", return_value=0):
            self.assertIsNone(platform_win32.get_stdout_handle())

    def test_ctrl_c_ve_eof_tus_isleme(self):
        ui = komut.AramaUI()
        with (
            mock.patch.object(ui, "_satir_duzelt"),
            mock.patch.object(ui, "guncelle_oneri"),
            mock.patch.object(ui, "temizle_kutu"),
        ):
            # Satır doluyken Ctrl+C satırı iptal edip boş döndürmeli
            ui.satir = "sil onemli.txt"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                bitti, sonuc = ui._tus_isle("\x03")
            self.assertTrue(bitti)
            self.assertEqual(sonuc, "")
            self.assertEqual(ui.satir, "")
            self.assertIn("^C", buf.getvalue())

            # Satır boşken Ctrl+C KeyboardInterrupt fırlatmalı
            with self.assertRaises(KeyboardInterrupt):
                ui._tus_isle("\x03")

            # Satır boşken Ctrl+Z EOFError fırlatmalı
            with self.assertRaises(EOFError):
                ui._tus_isle("\x1a")

    def test_del_ve_kontrol_karakterleri_tampona_eklenmez(self):
        self.assertTrue(ui_console._yazdirilabilir_karakter_mi("a"))
        self.assertTrue(ui_console._yazdirilabilir_karakter_mi("ş"))
        self.assertTrue(ui_console._yazdirilabilir_karakter_mi("İ"))
        self.assertTrue(ui_console._yazdirilabilir_karakter_mi(" "))
        for gecersiz in ("\x00", "\x01", "\x03", "\x1f", "\x7f", "\x80", "\x9f"):
            with self.subTest(karakter=repr(gecersiz)):
                self.assertFalse(ui_console._yazdirilabilir_karakter_mi(gecersiz))

        ui = komut.AramaUI()
        with (
            mock.patch.object(ui, "_satir_duzelt"),
            mock.patch.object(ui, "guncelle_oneri"),
        ):
            for ch in ("s", "\x7f", "\x01", "\x1f", "\x85", "i", "l"):
                ui._tus_isle(ch)
        self.assertEqual(ui.satir, "sil")

    def test_arguman_yazarken_oneri_kapanir_ve_tab_argumani_bozmaz(self):
        ui = komut.AramaUI()
        with (
            mock.patch.object(ui, "_satir_duzelt"),
            mock.patch.object(ui, "kutu_ciz", side_effect=lambda: setattr(ui, "is_open", True)),
            mock.patch.object(ui, "temizle_kutu", side_effect=lambda: setattr(ui, "is_open", False)),
        ):
            for ch in "sil":
                ui._tus_isle(ch)
            self.assertTrue(ui.is_open)
            self.assertIn("sil", [k for k, _ in ui.karsi_komut])

            # Boşluk yazıldığında argüman aşamasına geçilir -> öneri kapanmalı
            ui._tus_isle(" ")
            self.assertFalse(ui.is_open)
            self.assertEqual(ui.karsi_komut, [])

            for ch in "dosya.txt":
                ui._tus_isle(ch)
            self.assertFalse(ui.is_open)

            # Argüman yazarken Tab satırı bozmamalı
            ui._tus_isle("\t")
            self.assertEqual(ui.satir, "sil dosya.txt")

            # Zincirlenen ikinci komutta öneri tekrar açılıp yalnızca 2. komutu tamamlamalı
            for ch in " && li":
                ui._tus_isle(ch)
            self.assertTrue(ui.is_open)
            self.assertEqual(ui.karsi_komut[0][0], "liste")

            ui._tus_isle("\t")
            self.assertEqual(ui.satir, "sil dosya.txt && liste ")
            self.assertFalse(ui.is_open)

    def test_oneri_satiri_uc_tirnak_icermez(self):
        satir = ui_console._oneri_satiri_bicimle("sil", "Dosya veya klasörü siler", 10)
        self.assertNotIn('"""', satir)
        self.assertEqual(satir, " sil        - Dosya veya klasörü siler ")

    def test_ekran_altinda_oneri_kutusu_onceki_ciktiyi_yedekler_ve_geri_yukler(self):
        sahte_csbi = types.SimpleNamespace(
            dwSize=types.SimpleNamespace(X=80, Y=30),
            dwCursorPosition=types.SimpleNamespace(X=10, Y=19),
            srWindow=types.SimpleNamespace(Left=0, Top=0, Right=79, Bottom=20),
        )
        sahte_yedek = (0, 16, 40, 3, object())

        ui = komut.AramaUI()
        ui.prompt_y = 19
        ui.karsi_komut = [("sil", "Dosya veya klasörü siler")]

        with (
            mock.patch.object(os, "name", "nt"),
            mock.patch.object(ui_console, "get_console_screen_buffer_info", return_value=sahte_csbi),
            mock.patch.object(ui_console, "read_console_region", return_value=sahte_yedek) as sahte_oku,
            mock.patch.object(ui_console, "write_console_region", return_value=True) as sahte_geri_yaz,
            mock.patch.object(ui_console, "write_console_w", return_value=True) as sahte_yaz,
            mock.patch.object(ui_console, "set_console_cursor_position", return_value=True),
            mock.patch.object(ui_console, "set_console_text_attribute", return_value=True),
        ):
            ui.kutu_ciz()
            self.assertTrue(ui.is_open)
            self.assertLess(ui.kutup_satir, ui.prompt_y)
            sahte_oku.assert_called_once()

            sahte_yaz.reset_mock()
            ui.temizle_kutu()
            self.assertFalse(ui.is_open)
            sahte_geri_yaz.assert_called_once_with(*sahte_yedek)
            # Önceki satırların üzerine boşluk yazılmamalı
            sahte_yaz.assert_not_called()

        # Yedek alınamazsa prompt üstüne çizim yapıp önceki çıktıyı bozmamalı
        ui2 = komut.AramaUI()
        ui2.prompt_y = 19
        ui2.karsi_komut = [("sil", "Dosya veya klasörü siler")]
        with (
            mock.patch.object(os, "name", "nt"),
            mock.patch.object(ui_console, "get_console_screen_buffer_info", return_value=sahte_csbi),
            mock.patch.object(ui_console, "read_console_region", return_value=None),
            mock.patch.object(ui_console, "write_console_w", return_value=True) as sahte_yaz2,
        ):
            ui2.kutu_ciz()
            self.assertFalse(ui2.is_open)
            sahte_yaz2.assert_not_called()


class TestFaz1UcDurumVeMimari(unittest.TestCase):
    def test_dosya_turu_utf8_cok_baytli_sinir_ve_null_bayt(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_dosya_turu_")
        try:
            # 2 baytlık 'ş' (0xC5 0x9F) karakterini tam örnek sınırında bölen UTF-8 metin dosyası
            sinir = 16
            utf8_dosya = os.path.join(gecici, "turkce_sinir.txt")
            with open(utf8_dosya, "wb") as f:
                f.write((b"a" * (sinir - 1)) + "şeker".encode("utf-8"))

            with mock.patch.object(cmd_metin, "DOSYA_TURU_ORNEK_BOYUTU", sinir):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    sonuc = komut.komut_dosya_turu([utf8_dosya])
            self.assertTrue(sonuc)
            self.assertIn("Metin tabanlı dosya", buf.getvalue())

            # Null bayt içeren ikili dosya metin sanılmamalı
            bin_dosya = os.path.join(gecici, "ikili.bin")
            with open(bin_dosya, "wb") as f:
                f.write(b"ABC\x00DEF\xff")
            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                self.assertTrue(komut.komut_dosya_turu([bin_dosya]))
            self.assertIn("İkili (binary)", buf2.getvalue())
        finally:
            shutil.rmtree(gecici, ignore_errors=True)

    def test_arsiv_ac_zip_bomb_boyut_limiti_engellenir(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_zipbomb_")
        try:
            arsiv = os.path.join(gecici, "buyuk.zip")
            hedef = os.path.join(gecici, "acilan")
            with zipfile.ZipFile(arsiv, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("sisik.txt", "A" * 4096)

            # 1) Beyan edilen toplam boyut sınırı aşarsa atomik ret
            with mock.patch.object(cmd_arsiv, "ARSIV_AZAMI_TOPLAM_BOYUT", 1024):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    sonuc = komut.komut_arsiv_ac([arsiv, hedef])
            self.assertFalse(sonuc)
            self.assertIn("Güvenlik engeli", buf.getvalue())
            self.assertFalse(os.path.exists(os.path.join(hedef, "sisik.txt")))

            # 2) Başlıktaki file_size küçük olsa bile akım sayacı gerçek açılmış baytları yakalamalı
            kucuk_arsiv = os.path.join(gecici, "sahte_baslik.zip")
            with zipfile.ZipFile(kucuk_arsiv, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("sisik.txt", "kucuk")

            with (
                mock.patch.object(cmd_arsiv, "ARSIV_AZAMI_TOPLAM_BOYUT", 1024),
                mock.patch.object(zipfile.ZipFile, "open", return_value=io.BytesIO(b"A" * 4096)),
            ):
                buf2 = io.StringIO()
                with contextlib.redirect_stdout(buf2):
                    sonuc2 = komut.komut_arsiv_ac([kucuk_arsiv, hedef])
            self.assertFalse(sonuc2)
            self.assertIn("Güvenlik engeli", buf2.getvalue())
            self.assertFalse(os.path.exists(os.path.join(hedef, "sisik.txt")))
        finally:
            shutil.rmtree(gecici, ignore_errors=True)

    def test_coz_base64_gecersiz_girdi_ve_klasor_reddedilir(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_b64_")
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertFalse(komut.komut_coz_base64(["merhaba!!!"]))
            self.assertIn("Geçersiz Base64", buf.getvalue())

            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                self.assertFalse(komut.komut_coz_base64(["   "]))
            self.assertIn("Geçersiz Base64", buf2.getvalue())

            buf3 = io.StringIO()
            with contextlib.redirect_stdout(buf3):
                self.assertFalse(komut.komut_coz_base64([gecici]))
            self.assertIn("bir klasör", buf3.getvalue())
        finally:
            shutil.rmtree(gecici, ignore_errors=True)

    def test_icinde_ara_tek_okunamayan_dosyada_hata_bildirir(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_ara_")
        try:
            dosya = os.path.join(gecici, "gizli.txt")
            with open(dosya, "w", encoding="utf-8") as f:
                f.write("veri")
            with mock.patch.object(builtins, "open", side_effect=PermissionError("erisim yok")):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    sonuc = komut.komut_icinde_ara(["veri", dosya])
            self.assertFalse(sonuc)
            self.assertIn("okunamadı", buf.getvalue())
        finally:
            shutil.rmtree(gecici, ignore_errors=True)

    def test_core_ve_parser_platforma_ozel_modul_import_etmez(self):
        kok = os.path.dirname(os.path.abspath(komut.__file__))
        yasak = {"msvcrt", "ctypes", "termios", "tr_komut.ui"}
        for alt in (os.path.join("tr_komut", "core"), os.path.join("tr_komut", "parser")):
            klasor = os.path.join(kok, alt)
            for dosya in os.listdir(klasor):
                if not dosya.endswith(".py"):
                    continue
                tam = os.path.join(klasor, dosya)
                with open(tam, "r", encoding="utf-8") as f:
                    agac = ast.parse(f.read(), filename=tam)
                for dugum in ast.walk(agac):
                    if isinstance(dugum, ast.Import):
                        for alias in dugum.names:
                            for y in yasak:
                                self.assertFalse(
                                    alias.name == y or alias.name.startswith(y + "."),
                                    f"{tam} yasaklı import içeriyor: {alias.name}",
                                )
                    elif isinstance(dugum, ast.ImportFrom) and dugum.module:
                        for y in yasak:
                            self.assertFalse(
                                dugum.module == y or dugum.module.startswith(y + "."),
                                f"{tam} yasaklı from-import içeriyor: {dugum.module}",
                            )


class TestFaz2HamKabukVeZincirleme(unittest.TestCase):
    def setUp(self):
        core_engine.ham_kabuk_modu_ayarla(False)

    def tearDown(self):
        core_engine.ham_kabuk_modu_ayarla(False)

    def test_zincir_bol_ve_veya_noktali_virgul_ve_tek_boru_ayrimi(self):
        self.assertEqual(
            komut.zincir_bol("neredeyim && !echo tamam || !echo hata ; kimim"),
            [
                ("neredeyim", "&&"),
                ("!echo tamam", "||"),
                ("!echo hata", ";"),
                ("kimim", None),
            ],
        )
        # Tırnak içindeki operatörler bölünmemeli
        self.assertEqual(
            komut.zincir_bol('!echo "a || b && c ; d" && neredeyim'),
            [('!echo "a || b && c ; d"', "&&"), ("neredeyim", None)],
        )
        # Tek '|' boru işareti ham komuta kalmalı, yalnızca '||' zincir bölmeli
        self.assertEqual(
            komut.zincir_bol("!dir | findstr py || !echo yok"),
            [("!dir | findstr py", "||"), ("!echo yok", None)],
        )

    def test_zincir_yurutme_ve_veya_noktali_virgul_ve_karisik_ham_komut(self):
        # &&: hata durumunda sonraki adımı atlar
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertTrue(komut.satiri_isle("olmayan_komut_abc && !echo GORUNMEMELI"))
        self.assertNotIn("GORUNMEMELI", buf.getvalue())

        # ||: hata durumunda yedek ham komutu çalıştırır
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertTrue(komut.satiri_isle("olmayan_komut_abc || !echo YEDEK_CALISTI"))
        self.assertIn("YEDEK_CALISTI", buf.getvalue())

        # ||: önceki başarılıysa yedek çalışmaz
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertTrue(komut.satiri_isle("neredeyim || !echo YEDEK_CALISMAMALI"))
        self.assertNotIn("YEDEK_CALISMAMALI", buf.getvalue())

        # Karışık iç komut && !ham_komut
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertTrue(komut.satiri_isle("neredeyim && !echo TAMAM_123"))
        self.assertIn("TAMAM_123", buf.getvalue())

        # ; her koşulda devam eder
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertTrue(komut.satiri_isle("olmayan_komut_abc ; !echo HER_ZAMAN"))
        self.assertIn("HER_ZAMAN", buf.getvalue())

        # Sol-sağ kısa devre: hata && atla || yedek -> yedek çalışmalı
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertTrue(komut.satiri_isle("olmayan_komut_abc && !echo HAYIR || !echo EVET_KISA_DEVRE"))
        self.assertNotIn("HAYIR", buf.getvalue())
        self.assertIn("EVET_KISA_DEVRE", buf.getvalue())

        # Yalnızca '!' yazıldığında kullanım ipucu vermeli ve başarısız sayılmalı
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertTrue(komut.satiri_isle("! || !echo BOS_UNLEM_YEDEK"))
        self.assertIn("Kullanım:", buf.getvalue())
        self.assertIn("BOS_UNLEM_YEDEK", buf.getvalue())

    def test_sis_calistir_shell_false_guvenligi_ve_ham_kabuk_calistir(self):
        # sis_calistir shell=True kullanmamalı
        with mock.patch.object(platform_process.subprocess, "run") as sahte_run:
            sahte_run.return_value = types.SimpleNamespace(returncode=0, stdout=b"ok", stderr=b"")
            kod, out, _ = komut.sis_calistir(["echo", "test"])
            self.assertEqual(kod, 0)
            self.assertEqual(out, "ok")
            self.assertFalse(sahte_run.call_args.kwargs.get("shell", False))

        # Boş ham komut güvenli hata ve != 0 çıkış kodu döndürmeli
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertNotEqual(komut.ham_kabuk_calistir("   "), 0)
        self.assertIn("Kullanım:", buf.getvalue())

        # Başarılı ve hatalı ham komut çıkış kodları
        buf_ok = io.StringIO()
        with contextlib.redirect_stdout(buf_ok):
            self.assertEqual(komut.ham_kabuk_calistir("echo HAM_TEST_OK"), 0)
        self.assertIn("HAM_TEST_OK", buf_ok.getvalue())

        buf_err = io.StringIO()
        with contextlib.redirect_stdout(buf_err), contextlib.redirect_stderr(buf_err):
            self.assertEqual(komut.ham_kabuk_calistir("exit 7"), 7)

        # Ctrl+C (KeyboardInterrupt) ana REPL'i çökertmeden 130 döndürmeli
        sahte_surec = mock.MagicMock()
        sahte_surec.communicate.side_effect = KeyboardInterrupt()
        sahte_surec.poll.return_value = None
        with mock.patch.object(platform_process.subprocess, "Popen", return_value=sahte_surec):
            buf_ctrl = io.StringIO()
            with contextlib.redirect_stdout(buf_ctrl):
                self.assertEqual(komut.ham_kabuk_calistir("ping 127.0.0.1"), 130)
            sahte_surec.terminate.assert_called_once()
            self.assertIn("Ham komut durduruldu", buf_ctrl.getvalue())

    def test_kalici_ham_kabuk_modu_gecis_cikis_ve_cd_senkronizasyonu(self):
        eski = os.getcwd()
        gecici = tempfile.mkdtemp(prefix="tr_komut_ham_cd_")
        try:
            alt = os.path.join(gecici, "Alt Klasor")
            os.makedirs(alt, exist_ok=True)
            os.chdir(gecici)

            # ham_kabuk ile kalıcı moda geç
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertTrue(komut.satiri_isle("ham_kabuk"))
            self.assertTrue(komut.ham_kabuk_modu_aktif_mi())
            self.assertIn("Ham kabuk moduna geçildi", buf.getvalue())

            # cd ile ana süreç dizini değişmeli
            buf_cd = io.StringIO()
            with contextlib.redirect_stdout(buf_cd):
                self.assertTrue(komut.satiri_isle('cd "Alt Klasor"'))
            self.assertEqual(os.path.realpath(os.getcwd()), os.path.realpath(alt))

            # Geçersiz cd temiz Türkçe hata vermeli
            buf_cd_hata = io.StringIO()
            with contextlib.redirect_stdout(buf_cd_hata):
                self.assertTrue(komut.satiri_isle("cd olmayan_klasor_999"))
            self.assertIn("bulunamadı", buf_cd_hata.getvalue())

            # Ham kabuk modunda ham komut doğrudan çalışmalı
            buf_echo = io.StringIO()
            with contextlib.redirect_stdout(buf_echo):
                self.assertTrue(komut.satiri_isle("echo KALICI_HAM_OK"))
            self.assertIn("KALICI_HAM_OK", buf_echo.getvalue())

            # turkce ile Türkçe moda dön
            buf_don = io.StringIO()
            with contextlib.redirect_stdout(buf_don):
                self.assertTrue(komut.satiri_isle("turkce"))
            self.assertFalse(komut.ham_kabuk_modu_aktif_mi())
            self.assertIn("Türkçe komut moduna dönüldü", buf_don.getvalue())

            # kabuk takma adı + cikis ile oturum kapanışı tutarlı olmalı
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertTrue(komut.satiri_isle("kabuk"))
                self.assertTrue(komut.ham_kabuk_modu_aktif_mi())
                self.assertFalse(komut.satiri_isle("cikis"))
            self.assertFalse(komut.ham_kabuk_modu_aktif_mi())
        finally:
            os.chdir(eski)
            shutil.rmtree(gecici, ignore_errors=True)

    def test_ui_oneri_kutusu_unlem_ve_ham_modda_pasif_ve_yardim_senkron(self):
        # _aktif_komut_parcasi || operatörünü tanımalı, tek | işaretiyle bölmemeli
        self.assertEqual(ui_console._aktif_komut_parcasi("olmayan || li"), " li")
        self.assertEqual(ui_console._aktif_komut_parcasi("!dir | findstr py"), "!dir | findstr py")

        ui = komut.AramaUI()
        with (
            mock.patch.object(ui, "_satir_duzelt"),
            mock.patch.object(ui, "kutu_ciz", side_effect=lambda: setattr(ui, "is_open", True)),
            mock.patch.object(ui, "temizle_kutu", side_effect=lambda: setattr(ui, "is_open", False)),
        ):
            # '!' öneki ile öneri kutusu açılmamalı
            for ch in "!sil":
                ui._tus_isle(ch)
            self.assertFalse(ui.is_open)
            self.assertEqual(ui.karsi_komut, [])

            # || sonrasında Türkçe komut yazıldığında tekrar açılmalı
            for ch in " || li":
                ui._tus_isle(ch)
            self.assertTrue(ui.is_open)
            self.assertEqual(ui.karsi_komut[0][0], "liste")

            # Kalıcı [HAM] modunda (oneri_aktif=False) öneri kutusu kapalı kalmalı
            ui.satir = ""
            ui.oneri_aktif = False
            for ch in "sil":
                ui._tus_isle(ch)
            self.assertFalse(ui.is_open)
            self.assertEqual(ui.karsi_komut, [])

        # yardım çıktısında ham kabuk ve || bilgisi bulunmalı
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            komut.yardim_yazdir()
        yardim = buf.getvalue()
        self.assertIn("ham_kabuk", yardim)
        self.assertIn("||", yardim)
        self.assertIn("!<sistem_komutu>", yardim)


class TestFaz3OtomasyonKomutlari(unittest.TestCase):
    def setUp(self):
        core_engine.ham_kabuk_modu_ayarla(False)
        core_engine.gecmis_temizle()

    def tearDown(self):
        core_engine.ham_kabuk_modu_ayarla(False)
        core_engine.gecmis_temizle()

    def test_yedekle_dosya_klasor_ve_ic_ice_hedef_korumasi(self):
        eski = os.getcwd()
        gecici = tempfile.mkdtemp(prefix="tr_komut_yedekle_")
        try:
            os.chdir(gecici)
            with open("rapor.txt", "w", encoding="utf-8") as f:
                f.write("yedek metin")

            # Tek dosya yedeği (varsayılan hedef: kaynağın klasörü)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertTrue(komut.komut_yedekle(["rapor.txt"]))
            self.assertIn("Yedek oluşturuldu:", buf.getvalue())
            dosya_zipler = [d for d in os.listdir(gecici) if d.startswith("rapor.txt_") and d.endswith(".zip")]
            self.assertEqual(len(dosya_zipler), 1)
            with zipfile.ZipFile(dosya_zipler[0], "r") as zf:
                self.assertIn("rapor.txt", zf.namelist())

            # Klasör yedeği: hedef klasör kaynak klasörün İÇİNDE olsa bile sonsuz döngüye girmemeli
            os.makedirs(os.path.join("Proje", "alt"), exist_ok=True)
            with open(os.path.join("Proje", "a.txt"), "w", encoding="utf-8") as f:
                f.write("icerik")
            ic_hedef = os.path.join("Proje", "yedekler")

            buf2 = io.StringIO()
            with contextlib.redirect_stdout(buf2):
                self.assertTrue(komut.komut_yedekle(["Proje", ic_hedef]))
            self.assertTrue(os.path.isdir(ic_hedef))
            klasor_zipler = [d for d in os.listdir(ic_hedef) if d.startswith("Proje_") and d.endswith(".zip")]
            self.assertEqual(len(klasor_zipler), 1)
            with zipfile.ZipFile(os.path.join(ic_hedef, klasor_zipler[0]), "r") as zf:
                adlar = [ad.replace("\\", "/") for ad in zf.namelist()]
            self.assertTrue(any(ad.endswith("a.txt") for ad in adlar))
            self.assertFalse(any(ad.endswith(klasor_zipler[0]) for ad in adlar))
        finally:
            os.chdir(eski)
            shutil.rmtree(gecici, ignore_errors=True)

    def test_buyukler_siralama_adet_ve_erisim_hatasi_korumasi(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_buyukler_")
        try:
            os.makedirs(os.path.join(gecici, "alt"), exist_ok=True)
            with open(os.path.join(gecici, "kucuk.txt"), "wb") as f:
                f.write(b"a" * 100)
            with open(os.path.join(gecici, "orta.txt"), "wb") as f:
                f.write(b"b" * 2048)
            with open(os.path.join(gecici, "alt", "dev.bin"), "wb") as f:
                f.write(b"c" * 10000)

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertTrue(komut.komut_buyukler([gecici, "2"]))
            satirlar = buf.getvalue().splitlines()
            self.assertEqual(len(satirlar), 2)
            self.assertIn("dev.bin", satirlar[0])
            self.assertIn("orta.txt", satirlar[1])
            self.assertIn("KB", satirlar[0])

            # Negatif veya geçersiz adet reddedilmeli
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(komut.komut_buyukler([gecici, "-3"]))
                self.assertFalse(komut.komut_buyukler([gecici, "abc"]))

            # Erişim hatasında çökmeden atlanan öğe sayısını bildirmeli
            gercek_getsize = os.path.getsize

            def sahte_getsize(yol):
                if yol.endswith("kucuk.txt"):
                    raise PermissionError("yasak")
                return gercek_getsize(yol)

            with mock.patch.object(os.path, "getsize", side_effect=sahte_getsize):
                buf_err = io.StringIO()
                with contextlib.redirect_stdout(buf_err):
                    self.assertTrue(komut.komut_buyukler([gecici, "5"]))
                self.assertIn("1 öğe atlandı", buf_err.getvalue())
        finally:
            shutil.rmtree(gecici, ignore_errors=True)

    def test_degistir_onizle_degisim_bos_desen_ve_ikili_koruma(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_degistir_")
        try:
            metin_dosya = os.path.join(gecici, "belge.txt")
            with open(metin_dosya, "w", encoding="utf-8") as f:
                f.write("merhaba eski dünya\nikinci eski satır\nüçüncü satır\n")

            # --onizle (--önizle) dosyayı değiştirmemeli
            buf_onizle = io.StringIO()
            with contextlib.redirect_stdout(buf_onizle):
                self.assertTrue(komut.komut_degistir([metin_dosya, "eski", "yeni", "--önizle"]))
            self.assertIn("Önizleme:", buf_onizle.getvalue())
            self.assertIn("2 eşleşme", buf_onizle.getvalue())
            self.assertIn("1, 2", buf_onizle.getvalue())
            with open(metin_dosya, "r", encoding="utf-8") as f:
                self.assertIn("eski", f.read())

            # Gerçek atomik değiştirme
            buf_deg = io.StringIO()
            with contextlib.redirect_stdout(buf_deg):
                self.assertTrue(komut.komut_degistir([metin_dosya, "eski", "yeni"]))
            self.assertIn("2 eşleşme güncellendi", buf_deg.getvalue())
            with open(metin_dosya, "r", encoding="utf-8") as f:
                icerik = f.read()
            self.assertNotIn("eski", icerik)
            self.assertEqual(icerik.count("yeni"), 2)

            # Boş <eski> reddedilmeli
            buf_bos = io.StringIO()
            with contextlib.redirect_stdout(buf_bos):
                self.assertFalse(komut.komut_degistir([metin_dosya, "", "yeni"]))
            self.assertIn("boş olamaz", buf_bos.getvalue())

            # İkili dosya (NUL baytlı veya geçersiz UTF-8) reddedilmeli
            bin_dosya = os.path.join(gecici, "ikili.dat")
            ham_ikili = b"eski\x00eski\xff"
            with open(bin_dosya, "wb") as f:
                f.write(ham_ikili)
            buf_bin = io.StringIO()
            with contextlib.redirect_stdout(buf_bin):
                self.assertFalse(komut.komut_degistir([bin_dosya, "eski", "yeni"]))
            self.assertIn("ikili (binary)", buf_bin.getvalue())
            with open(bin_dosya, "rb") as f:
                self.assertEqual(f.read(), ham_ikili)
        finally:
            shutil.rmtree(gecici, ignore_errors=True)

    def test_ozet_dosya_ve_klasor_uzanti_dagilimi(self):
        gecici = tempfile.mkdtemp(prefix="tr_komut_ozet_")
        try:
            os.makedirs(os.path.join(gecici, "alt"), exist_ok=True)
            txt_dosya = os.path.join(gecici, "not.txt")
            with open(txt_dosya, "w", encoding="utf-8") as f:
                f.write("bir iki\nüç\n")
            with open(os.path.join(gecici, "a.py"), "w", encoding="utf-8") as f:
                f.write("x = 1\n")
            with open(os.path.join(gecici, "alt", "b.py"), "w", encoding="utf-8") as f:
                f.write("y = 2\n")
            bin_dosya = os.path.join(gecici, "ham.bin")
            with open(bin_dosya, "wb") as f:
                f.write(b"\x00\x01\x02\xff")

            # Metin dosyası özeti
            buf_txt = io.StringIO()
            with contextlib.redirect_stdout(buf_txt):
                self.assertTrue(komut.komut_ozet([txt_dosya]))
            self.assertIn("Metin (UTF-8)", buf_txt.getvalue())
            self.assertIn("Satır: 2 | Kelime: 3", buf_txt.getvalue())

            # İkili dosya özeti
            buf_bin = io.StringIO()
            with contextlib.redirect_stdout(buf_bin):
                self.assertTrue(komut.komut_ozet([bin_dosya]))
            self.assertIn("İkili (binary)", buf_bin.getvalue())
            self.assertNotIn("Satır:", buf_bin.getvalue())

            # Klasör özeti
            buf_dir = io.StringIO()
            with contextlib.redirect_stdout(buf_dir):
                self.assertTrue(komut.komut_ozet([gecici]))
            cikti = buf_dir.getvalue()
            self.assertIn("Dosya: 4 | Alt klasör: 1", cikti)
            self.assertIn(".py (2)", cikti)
        finally:
            shutil.rmtree(gecici, ignore_errors=True)

    def test_ag_kontrol_mock_socket_basari_dns_ve_zaman_asimi(self):
        class SahteSoket:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        # 1) Başarılı DNS + TCP erişimi
        with (
            mock.patch.object(cmd_ag.socket, "gethostname", return_value="test-pc"),
            mock.patch.object(cmd_ag.socket, "gethostbyname", return_value="192.168.1.10"),
            mock.patch.object(
                cmd_ag.socket,
                "getaddrinfo",
                return_value=[(2, 1, 6, "", ("93.184.216.34", 443))],
            ),
            mock.patch.object(cmd_ag.socket, "create_connection", return_value=SahteSoket()),
        ):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertTrue(komut.komut_ag_kontrol(["example.com:443"]))
            cikti = buf.getvalue()
            self.assertIn("test-pc", cikti)
            self.assertIn("93.184.216.34", cikti)
            self.assertIn("Erişilebilir", cikti)
            self.assertIn("ms", cikti)

        # 2) DNS hatası
        with (
            mock.patch.object(cmd_ag.socket, "gethostname", return_value="test-pc"),
            mock.patch.object(cmd_ag.socket, "gethostbyname", return_value="127.0.0.1"),
            mock.patch.object(cmd_ag.socket, "getaddrinfo", side_effect=cmd_ag.socket.gaierror("yok")),
        ):
            buf_dns = io.StringIO()
            with contextlib.redirect_stdout(buf_dns):
                self.assertFalse(komut.komut_ag_kontrol(["gecersiz.ornek"]))
            self.assertIn("DNS çözümlenemedi", buf_dns.getvalue())

        # 3) TCP zaman aşımı
        with (
            mock.patch.object(cmd_ag.socket, "gethostname", return_value="test-pc"),
            mock.patch.object(cmd_ag.socket, "gethostbyname", return_value="127.0.0.1"),
            mock.patch.object(
                cmd_ag.socket,
                "getaddrinfo",
                return_value=[(2, 1, 6, "", ("1.1.1.1", 80))],
            ),
            mock.patch.object(cmd_ag.socket, "create_connection", side_effect=TimeoutError("timed out")),
        ):
            buf_to = io.StringIO()
            with contextlib.redirect_stdout(buf_to):
                self.assertFalse(komut.komut_ag_kontrol(["1.1.1.1:80"]))
            self.assertIn("Zaman aşımı", buf_to.getvalue())

    def test_kim_dinliyor_uc_platform_ayristirici_ve_port_filtre(self):
        # Windows: netstat -ano + tasklist CSV
        win_tasklist = '"python.exe","4321","Console","1","25.000 K"\n"nginx.exe","888","Services","0","12.000 K"\n'
        win_netstat = (
            "Active Connections\n"
            "  Proto  Local Address          Foreign Address        State           PID\n"
            "  TCP    0.0.0.0:80             0.0.0.0:0              LISTENING       888\n"
            "  TCP    127.0.0.1:8000         0.0.0.0:0              LISTENING       4321\n"
            "  TCP    127.0.0.1:50000        1.1.1.1:443            ESTABLISHED     4321\n"
        )
        pid_map = cmd_ag.tasklist_csv_coz(win_tasklist)
        win_kayitlar = cmd_ag.netstat_windows_coz(win_netstat, pid_map)
        self.assertEqual(len(win_kayitlar), 2)
        self.assertEqual(win_kayitlar[0]["port"], "80")
        self.assertEqual(win_kayitlar[0]["surec"], "nginx.exe")
        self.assertEqual(win_kayitlar[1]["surec"], "python.exe")

        # Linux: ss -tulnp
        linux_ss = (
            "Netid State  Recv-Q Send-Q Local Address:Port Peer Address:Port Process\n"
            'tcp   LISTEN 0      128    0.0.0.0:22         0.0.0.0:*         users:(("sshd",pid=101,fd=3))\n'
            'tcp   LISTEN 0      511    [::]:8080          [::]:*            users:(("python3",pid=202,fd=4))\n'
        )
        linux_kayitlar = cmd_ag.ss_linux_coz(linux_ss)
        self.assertEqual(len(linux_kayitlar), 2)
        self.assertEqual(linux_kayitlar[0], {"protokol": "TCP", "adres": "0.0.0.0", "port": "22", "pid": "101", "surec": "sshd"})
        self.assertEqual(linux_kayitlar[1]["port"], "8080")
        self.assertEqual(linux_kayitlar[1]["surec"], "python3")

        # macOS: lsof -nP -iTCP -sTCP:LISTEN
        mac_lsof = (
            "COMMAND   PID USER   FD   TYPE DEVICE SIZE/OFF NODE NAME\n"
            "node     5555 user   22u  IPv6 0x1234      0t0  TCP *:3000 (LISTEN)\n"
            "postgres 6666 user   10u  IPv4 0x5678      0t0  TCP 127.0.0.1:5432 (LISTEN)\n"
        )
        mac_kayitlar = cmd_ag.lsof_macos_coz(mac_lsof)
        self.assertEqual(len(mac_kayitlar), 2)
        self.assertEqual(mac_kayitlar[0]["surec"], "node")
        self.assertEqual(mac_kayitlar[0]["port"], "3000")
        self.assertEqual(mac_kayitlar[1]["port"], "5432")

        # Port filtreleme ve geçersiz port kontrolü
        with mock.patch.object(cmd_ag, "sis_calistir", side_effect=[(0, win_netstat, ""), (0, win_tasklist, "")]):
            with mock.patch.object(os, "name", "nt"):
                buf_f = io.StringIO()
                with contextlib.redirect_stdout(buf_f):
                    self.assertTrue(komut.komut_kim_dinliyor(["8000"]))
                self.assertIn("python.exe", buf_f.getvalue())
                self.assertNotIn("nginx.exe", buf_f.getvalue())

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(komut.komut_kim_dinliyor(["99999"]))

    def test_gecmis_ve_tekrar_kayit_filtre_temizle_ve_ozyineleme_kilidi(self):
        oturum = core_engine.OturumDurumu()

        with contextlib.redirect_stdout(io.StringIO()):
            komut.satiri_isle("neredeyim", oturum=oturum)
            komut.satiri_isle("kimim", oturum=oturum)
            # gecmis ve tekrar kendi kendisini geçmişe eklememeli
            komut.satiri_isle("gecmis", oturum=oturum)
            komut.satiri_isle("tekrar 1", oturum=oturum)

        self.assertEqual(oturum.gecmis, ["neredeyim", "kimim"])

        # Son 1 komutu listele
        buf_g = io.StringIO()
        with contextlib.redirect_stdout(buf_g):
            self.assertTrue(komut.komut_gecmis(["1"], durum=oturum))
        self.assertIn("2  kimim", buf_g.getvalue())
        self.assertNotIn("neredeyim", buf_g.getvalue())

        # Numarayla tekrar çalıştırma
        buf_t = io.StringIO()
        with contextlib.redirect_stdout(buf_t):
            self.assertTrue(komut.komut_tekrar(["1"], durum=oturum))
        self.assertIn("Tekrar ediliyor: neredeyim", buf_t.getvalue())
        self.assertIn(os.getcwd(), buf_t.getvalue())

        # Geçersiz numara reddedilmeli
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(komut.komut_tekrar(["99"], durum=oturum))

        # Özyinelemeli 'tekrar' çağrısı (geçmişe zorla eklense bile) kesinlikle engellenmeli
        oturum.gecmis.append("tekrar 3")
        buf_rec = io.StringIO()
        with contextlib.redirect_stdout(buf_rec):
            sonuc_rec = komut.komut_tekrar(["3"], durum=oturum)
        self.assertFalse(sonuc_rec)
        self.assertIn("Özyinelemeli 'tekrar' çağrısı engellendi", buf_rec.getvalue())
        self.assertEqual(oturum.tekrar_derinligi, 0)

        # temizle + boş geçmişte tekrar hatası
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(komut.komut_gecmis(["temizle"], durum=oturum))
        self.assertEqual(oturum.gecmis, [])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(komut.komut_tekrar([], durum=oturum))

    def test_faz3_turkce_takma_adlar_ve_yardim_senkron(self):
        for takma, beklenen in (
            ("büyükler", "buyukler"),
            ("değiştir", "degistir"),
            ("özet", "ozet"),
            ("ağ_kontrol", "ag_kontrol"),
            ("geçmiş", "gecmis"),
        ):
            tanim = komut.KOMUT_KAYDI.bul(takma)
            self.assertIsNotNone(tanim)
            self.assertEqual(tanim.ad, beklenen)

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            komut.yardim_yazdir()
        yardim = buf.getvalue()
        for ad in ("yedekle", "buyukler", "degistir", "ozet", "ag_kontrol", "kim_dinliyor", "gecmis", "tekrar"):
            self.assertIn(ad, yardim)


class TestFaz4PosixCanliTavsiyeVeV2Kapanis(unittest.TestCase):
    def test_posix_tus_cozucu_escape_ve_turkce_utf8(self):
        # Ok tuşları (CSI ve SS3), Delete, Backspace, Tab, Enter, Ctrl+C, Ctrl+D
        ham = (
            b"\x1b[A\x1b[B\x1b[C\x1b[D"
            b"\x1bOA\x1bOB\x1bOC\x1bOD"
            b"\x1b[3~\x7f\x08\t\r\n\x03\x04"
        )
        olaylar = platform_posix.posix_bayt_dizisi_coz(ham)
        self.assertEqual(
            olaylar,
            [
                "UP", "DOWN", "RIGHT", "LEFT",
                "UP", "DOWN", "RIGHT", "LEFT",
                "DELETE", "BACKSPACE", "BACKSPACE", "TAB", "ENTER", "ENTER",
                "CTRL_C", "CTRL_D",
            ],
        )

        # Yalnız ESC tuşu (hazir_mi False döndüğünde ESC olarak ayrılmalı)
        esc_akis = io.BytesIO(b"\x1b")
        self.assertEqual(
            platform_posix.posix_tus_oku(lambda: esc_akis.read(1), hazir_mi=lambda _t: False),
            "ESC",
        )

        # Çok baytlı Türkçe UTF-8 karakterler kırılmadan tek karakter olarak çözülmeli
        turkce = "şİğüöçŞĞÜÖÇı"
        turkce_olaylar = platform_posix.posix_bayt_dizisi_coz(turkce.encode("utf-8"))
        self.assertEqual(turkce_olaylar, [f"CHAR:{ch}" for ch in turkce])

    def test_posix_canli_tavsiye_kutusu_ve_termios_restorasyonu(self):
        sahte_eski_ayar = [0, 0, 0, 0xFFFF, 0, 0, [0] * 16]
        sahte_termios = types.SimpleNamespace(
            ICANON=2,
            ECHO=8,
            ISIG=1,
            TCSADRAIN=1,
            tcgetattr=mock.MagicMock(return_value=list(sahte_eski_ayar)),
            tcsetattr=mock.MagicMock(),
        )
        sahte_tty = types.SimpleNamespace(setcbreak=mock.MagicMock())

        # "si" yaz -> DOWN ile 2. öneriyi seç -> TAB ile tamamla -> ENTER
        girdi_baytlari = b"si\x1b[B\t\r"
        akis = io.BytesIO(girdi_baytlari)

        def sahte_oku(_fd):
            return akis.read(1)

        def sahte_hazir(_fd, _t):
            return akis.tell() < len(girdi_baytlari)

        beklenen_ikinci = komut.komutlar_ara("si")[1][0]
        ekran = io.StringIO()
        with (
            mock.patch.object(os, "name", "posix"),
            mock.patch.object(platform_posix, "termios", sahte_termios),
            mock.patch.object(platform_posix, "tty", sahte_tty),
            mock.patch.object(ui_console, "posix_canli_destekli_mi", return_value=True),
            mock.patch.object(ui_console, "posix_terminal_genisligi", return_value=80),
            mock.patch.object(ui_console, "posix_bayt_oku_fd", side_effect=sahte_oku),
            mock.patch.object(ui_console, "posix_hazir_mi_fd", side_effect=sahte_hazir),
            mock.patch.object(sys.stdin, "fileno", return_value=0),
            contextlib.redirect_stdout(ekran),
        ):
            ui = ui_console.AramaUI()
            sonuc = ui.girdi_isle()

        self.assertEqual(sonuc, f"{beklenen_ikinci} ")
        self.assertFalse(ui.is_open)
        cikti = ekran.getvalue()
        self.assertIn("\x1b7", cikti)
        self.assertIn("\x1b8", cikti)
        self.assertIn("\x1b[J", cikti)
        # Terminal ayarları finally bloğunda mutlaka orijinal haline döndürülmeli
        son_cagri = sahte_termios.tcsetattr.call_args_list[-1]
        self.assertEqual(son_cagri.args, (0, sahte_termios.TCSADRAIN, sahte_eski_ayar))

        # İstisna (KeyboardInterrupt) durumunda da tcsetattr ile restorasyon garanti olmalı
        sahte_termios.tcsetattr.reset_mock()
        ctrl_c_akis = io.BytesIO(b"\x03")
        with (
            mock.patch.object(os, "name", "posix"),
            mock.patch.object(platform_posix, "termios", sahte_termios),
            mock.patch.object(platform_posix, "tty", sahte_tty),
            mock.patch.object(ui_console, "posix_canli_destekli_mi", return_value=True),
            mock.patch.object(ui_console, "posix_bayt_oku_fd", side_effect=lambda _fd: ctrl_c_akis.read(1)),
            mock.patch.object(ui_console, "posix_hazir_mi_fd", return_value=False),
            mock.patch.object(sys.stdin, "fileno", return_value=0),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            ui_ctrl = ui_console.AramaUI()
            with self.assertRaises(KeyboardInterrupt):
                ui_ctrl.girdi_isle()
        son_cagri2 = sahte_termios.tcsetattr.call_args_list[-1]
        self.assertEqual(son_cagri2.args, (0, sahte_termios.TCSADRAIN, sahte_eski_ayar))

        # POSIX'te '!' ve [HAM] (oneri_aktif=False) modunda öneri kutusu açılmamalı
        with (
            mock.patch.object(os, "name", "posix"),
            mock.patch.object(ui_console, "posix_terminal_genisligi", return_value=80),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            ui_ham = ui_console.AramaUI()
            for ch in "!sil":
                ui_ham._olay_isle(f"CHAR:{ch}")
            self.assertFalse(ui_ham.is_open)

            ui_ham.satir = ""
            ui_ham.oneri_aktif = False
            for ch in "sil":
                ui_ham._olay_isle(f"CHAR:{ch}")
            self.assertFalse(ui_ham.is_open)

    def test_posix_dar_terminalde_oneri_satirlari_kirpilir(self):
        ekran = io.StringIO()
        dar_genislik = 28
        with (
            mock.patch.object(os, "name", "posix"),
            mock.patch.object(ui_console, "posix_terminal_genisligi", return_value=dar_genislik),
            contextlib.redirect_stdout(ekran),
        ):
            ui = ui_console.AramaUI()
            ui.satir = "olustur"
            ui.karsi_komut = [
                ("olustur_klasor", "Çok uzun bir Türkçe açıklama metni burada kesilmelidir")
            ]
            ui.kutu_ciz()

        self.assertLessEqual(ui.kutu_genisligi + 2, dar_genislik)
        # ANSI escape dizilerini temizleyip her görünen kutu satırının genişlik <= 28 olduğunu doğrula
        ansi_temiz = re.sub(r"\x1b(?:\[[0-9;?]*[A-Za-z]|[78])", "", ekran.getvalue())
        kutu_satirlari = [s for s in ansi_temiz.splitlines() if s.startswith(("+", "|"))]
        self.assertGreaterEqual(len(kutu_satirlari), 3)
        for sat in kutu_satirlari:
            self.assertLessEqual(len(sat), dar_genislik)
        self.assertIn("...", ansi_temiz)

    def test_posix_non_tty_fallback_ham_moda_girmez(self):
        with (
            mock.patch.object(os, "name", "posix"),
            mock.patch.object(sys.stdin, "isatty", return_value=False),
            mock.patch.object(sys.stdout, "isatty", return_value=True),
            mock.patch.object(ui_console, "posix_ham_terminal") as sahte_ham,
            mock.patch.object(builtins, "input", return_value="neredeyim") as sahte_input,
        ):
            self.assertFalse(platform_posix.posix_canli_destekli_mi())
            ui = ui_console.AramaUI()
            self.assertEqual(ui.girdi_isle(), "neredeyim")
            sahte_ham.assert_not_called()
            sahte_input.assert_called_once_with("tr-komut> ")

    def test_v2_surum_bilgisi(self):
        self.assertEqual(tr_komut.__version__, "2.0.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
