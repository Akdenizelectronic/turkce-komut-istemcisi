# -*- coding: utf-8 -*-
"""Türkçe (tr) komut tanımları, takma adlar ve yardım metinleri."""

DIL_KODU = "tr"

# Yardım ekranındaki kategori sırası ve başlıkları
YARDIM_KATEGORILERI: list[tuple[str, str]] = [
    ("temel",  "Temel komutlar:"),
    ("metin",  "Metin/arama:   "),
    ("sistem", "Sistem/ağ/arşiv:"),
]

YARDIM_EK_SATIRLAR: list[str] = [
    "Zincirleme:     komut1 && komut2  |  komut1 || komut2  |  komut1 ; komut2",
    "Ham kabuk:      !<sistem_komutu>  veya  ham_kabuk (kabuk) -> çıkış: turkce",
    "Çıkış:           cik, cikis, çıkış",
]

# Kanonik komut -> (açıklama, kategori, ek_komut_adlari, turkce_takma_adlar)
# kategori None ise yalnızca özel/yardım/çıkış grubundadır.
KOMUT_KATALOGU: dict[str, dict[str, object]] = {
    "cik": {
        "aciklama": "Oturumu kapatır ve çıkar",
        "kategori": "cikis",
        "ek_adlar": ("cikis", "çıkış", "kapat", "exit", "quit"),
        "turkce_takma": ("çık", "çıkış"),
        "oturumu_kapatir": True,
    },
    "yardim": {
        "aciklama": "'yardım' komut listesini gösterir",
        "kategori": "yardim",
        "ek_adlar": ("yardım", "help", "?"),
        "turkce_takma": ("yardım",),
    },
    "liste": {
        "aciklama": "Klasördeki dosya ve klasörleri listeler",
        "kategori": "temel",
    },
    "git": {
        "aciklama": "Çalışma dizinini değiştirir",
        "kategori": "temel",
    },
    "neredeyim": {
        "aciklama": "Geçerli dizini gösterir",
        "kategori": "temel",
    },
    "ac": {
        "aciklama": "Dosya, klasör veya uygulamayı varsayılan programla açar",
        "kategori": "temel",
        "turkce_takma": ("aç",),
    },
    "olustur_klasor": {
        "aciklama": "Yeni klasör oluşturur",
        "kategori": "temel",
        "turkce_takma": ("oluştur_klasör",),
    },
    "olustur_dosya": {
        "aciklama": "Yeni dosya oluşturur",
        "kategori": "temel",
        "turkce_takma": ("oluştur_dosya",),
    },
    "kopyala": {
        "aciklama": "Dosya veya klasörü kopyalar",
        "kategori": "temel",
    },
    "tasi": {
        "aciklama": "Dosya veya klasörü taşır veya yeniden adlandırır",
        "kategori": "temel",
        "turkce_takma": ("taşı",),
    },
    "sil": {
        "aciklama": "Dosya veya klasörü siler",
        "kategori": "temel",
    },
    "yedekle": {
        "aciklama": "Dosya veya klasörün tarih-saat damgalı zip yedeğini oluşturur",
        "kategori": "temel",
    },
    "buyukler": {
        "aciklama": "Klasördeki en büyük dosyaları sıralar",
        "kategori": "temel",
        "turkce_takma": ("büyükler",),
    },
    "oku": {
        "aciklama": "Dosya içeriğini ekrana yazdırır",
        "kategori": "metin",
    },
    "basi": {
        "aciklama": "Dosyanın başındaki belirli satırları gösterir",
        "kategori": "metin",
        "turkce_takma": ("başı",),
    },
    "sonu": {
        "aciklama": "Dosyanın sonundaki belirli satırları gösterir",
        "kategori": "metin",
    },
    "bul_dosya": {
        "aciklama": "Dosya adına göre dosya arar",
        "kategori": "metin",
    },
    "icinde_ara": {
        "aciklama": "Dosya içinde ifade arar",
        "kategori": "metin",
        "turkce_takma": ("içinde_ara",),
    },
    "sirala": {
        "aciklama": "Dosyayı satır satır sıralar",
        "kategori": "metin",
        "turkce_takma": ("sırala",),
    },
    "benzersiz": {
        "aciklama": "Tekil satırları gösterir",
        "kategori": "metin",
    },
    "say": {
        "aciklama": "Dosyadaki satır, kelime ve karakter sayısını gösterir",
        "kategori": "metin",
    },
    "dosya_turu": {
        "aciklama": "Dosyanın türünü ve uzantısını gösterir",
        "kategori": "metin",
        "turkce_takma": ("dosya_türü",),
    },
    "coz_base64": {
        "aciklama": "Base64 çözücü",
        "kategori": "metin",
        "turkce_takma": ("çöz_base64",),
    },
    "degistir": {
        "aciklama": "Metin dosyasında ifade arayıp değiştirir (--onizle destekli)",
        "kategori": "metin",
        "turkce_takma": ("değiştir",),
    },
    "ozet": {
        "aciklama": "Dosya veya klasörün istatistik özetini gösterir",
        "kategori": "metin",
        "turkce_takma": ("özet",),
    },
    "gorevler": {
        "aciklama": "Çalışan işlemleri listeler",
        "kategori": "sistem",
        "turkce_takma": ("görevler",),
    },
    "durdur": {
        "aciklama": "İşlemi (program/PID) sonlandırır",
        "kategori": "sistem",
    },
    "sistem_bilgi": {
        "aciklama": "Sistem bilgilerini listeler",
        "kategori": "sistem",
    },
    "disk_durumu": {
        "aciklama": "Disk alan durumunu gösterir",
        "kategori": "sistem",
    },
    "klasor_boyutu": {
        "aciklama": "Klasör boyutunu gösterir",
        "kategori": "sistem",
        "turkce_takma": ("klasör_boyutu",),
    },
    "izin_ver": {
        "aciklama": "Dosyaya erişim veya çalışma izni verir",
        "kategori": "sistem",
    },
    "kimim": {
        "aciklama": "Geçerli kullanıcı adını gösterir",
        "kategori": "sistem",
    },
    "baglan": {
        "aciklama": "Uzak sunucuya SSH ile bağlanır",
        "kategori": "sistem",
        "turkce_takma": ("bağlan",),
    },
    "yokla": {
        "aciklama": "Ping ile hedef erişimini test eder",
        "kategori": "sistem",
    },
    "ag_bilgi": {
        "aciklama": "Ağ bağdaştırıcı bilgilerini gösterir",
        "kategori": "sistem",
        "turkce_takma": ("ağ_bilgi",),
    },
    "portlar": {
        "aciklama": "Ağ bağlantı ve portları listeler",
        "kategori": "sistem",
    },
    "ag_kontrol": {
        "aciklama": "DNS ve TCP bağlantı erişimini kontrol eder",
        "kategori": "sistem",
        "turkce_takma": ("ağ_kontrol",),
    },
    "kim_dinliyor": {
        "aciklama": "Dinleme durumundaki portları ve süreçleri listeler",
        "kategori": "sistem",
    },
    "indir": {
        "aciklama": "Dosya indirir",
        "kategori": "sistem",
    },
    "sikistir": {
        "aciklama": "Dosyayı veya klasörü zip arşivine sıkıştırır",
        "kategori": "sistem",
        "turkce_takma": ("sıkıştır",),
    },
    "arsiv_ac": {
        "aciklama": "Zip arşivini açar",
        "kategori": "sistem",
        "turkce_takma": ("arşiv_aç",),
    },
    "ham_kabuk": {
        "aciklama": "Kalıcı ham sistem kabuğu moduna geçer",
        "kategori": "sistem",
        "ek_adlar": ("kabuk",),
    },
    "gecmis": {
        "aciklama": "Oturum komut geçmişini listeler veya temizler",
        "kategori": "sistem",
        "turkce_takma": ("geçmiş",),
    },
    "tekrar": {
        "aciklama": "Geçmişteki son veya numaralı komutu tekrar çalıştırır",
        "kategori": "sistem",
    },
}

# Geriye dönük uyumluluk ve tek kaynak türetilmiş sözlükler
TURKCE_TAKMA_ADLAR: dict[str, str] = {}
BILINEN_KOMUTLAR: dict[str, str] = {}

for _kanonik, _meta in KOMUT_KATALOGU.items():
    _aciklama = str(_meta["aciklama"])
    BILINEN_KOMUTLAR[_kanonik] = _aciklama
    for _ek in _meta.get("ek_adlar", ()):  # type: ignore[union-attr]
        BILINEN_KOMUTLAR[str(_ek)] = _aciklama
    for _takma in _meta.get("turkce_takma", ()):  # type: ignore[union-attr]
        _hedef = "cikis" if _takma == "çıkış" else _kanonik
        TURKCE_TAKMA_ADLAR[str(_takma)] = _hedef
