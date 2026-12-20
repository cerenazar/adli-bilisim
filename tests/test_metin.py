from analyzers import metin


def test_turkce_buyuk_harf_ve_katlama():
    assert metin.normallestir("PTT GÖNDERİNİZ İÇİN ÜCRET") == "ptt gonderiniz icin ucret"
    assert metin.normallestir("e-Devlet") == "e devlet"


def test_gonderen_kalibi_marka_iddiasi():
    a = metin.analiz_et("PTT: Gonderiniz adres eksikligi nedeniyle bekletilmektedir. https://ptt-kargo.xyz/a")
    assert a.iddia_edilen_marka == "ptt"
    assert a.marka_adaylari[0].kanitlar[0].konum == "baslik"
    assert a.tema == "kargo"
    assert a.urller == ["https://ptt-kargo.xyz/a"]


def test_url_icindeki_marka_metin_iddiasi_sayilmaz():
    a = metin.analiz_et("Gonderiniz bekletilmektedir: https://ptt-kargo-takip.xyz/adres")
    assert a.iddia_edilen_marka is None
    a = metin.analiz_et("Odeme icin ziraat-odeme.com adresine girin")
    assert a.iddia_edilen_marka is None


def test_kisa_sozcuk_baska_sozcugun_icinde_eslesmez():
    assert metin.analiz_et("Tebrikler! Cekilisi kazandiniz.").iddia_edilen_marka is None
    assert metin.analiz_et("TEB'den mesajiniz var").iddia_edilen_marka == "teb"


def test_zayif_sozcuk_tek_basina_iddia_olusturmaz():
    a = metin.analiz_et("Urunumuz 2 yil garantili, hemen siparis verin.")
    assert a.iddia_edilen_marka is None
    assert a.marka_adaylari and a.marka_adaylari[0].marka == "garanti"
    assert metin.analiz_et("Garanti BBVA: kartiniz bloke edildi").iddia_edilen_marka == "garanti"


def test_ekli_uzun_sozcuk_eslesir():
    assert metin.analiz_et("Siparisiniz icin Trendyoldan iade aliniz").iddia_edilen_marka == "trendyol"


def test_homoglif_ve_aralikli_yazim_cozulur_ve_raporlanir():
    a = metin.analiz_et("[ B i n a n c e ] Bugune ozel Hediyе ! Katil > <URL>")  # sondaki е Kiril
    assert a.iddia_edilen_marka == "binance"
    assert a.gizleme["aralikli_yazim"]
    assert "Hediyе" in a.gizleme["homoglif_sozcukler"]
    assert "<URL>" in a.sinyaller["tiklama_cagrisi"]


def test_sinyaller():
    a = metin.analiz_et("HGS: 24 saat icinde 145 TL gecis ucretini odemezseniz ceza uygulanacak.")
    assert a.iddia_edilen_marka == "hgs"
    assert "24 saat" in a.sinyaller["aciliyet"] and "tl" in a.sinyaller["odeme_talebi"]
    assert a.tema == "hgs"


def test_bozuk_yazilmis_marka_bulunur_ve_gizleme_olarak_raporlanir():
    a = metin.analiz_et("Vodafoe uygulamasina giris icin tek kullanimlik sifreniz: 516692.")
    assert a.iddia_edilen_marka == "vodafone"
    assert a.gizleme["bozuk_marka_yazimi"] == ["vodafone ~ vodafoe"]
    assert metin.analiz_et("Turk Tlekom Puan: puanlarinizin suresi doluyor").iddia_edilen_marka == "turktelekom"
    assert metin.analiz_et("Zirat Bankasi Mobil'e giris yapabilirsiniz").iddia_edilen_marka == "ziraat"


def test_tek_harf_farki():
    assert metin.tek_harf_farki("vodafoe", "vodafone")
    assert metin.tek_harf_farki("garnati", "garanti")  # yer değiştirme
    assert not metin.tek_harf_farki("ziyaret", "ziraat")
    assert not metin.tek_harf_farki("vodafone", "vodafone")


def test_bulanik_eslesme_ilk_harfi_korur():
    assert metin.analiz_et("DEVLET 3000 TL PANDEMI ODEMESI VERIYOR").iddia_edilen_marka is None


# --- 02.12.2026 stres testinde bulunan hatalar (her biri bir gerileme testi) ---
import time

import pytest

YANLIS_ALARM_OLMAMALI = [
    "Ticari elektronik ileti ve pazarlama izniniz icin tesekkurler",
    "Bir market alisverisinizde 50 TL indirim",
    "Emeklilere ek devlet destegi verilecek",
    "Para kartiniz ile odeme yapabilirsiniz",
    "Basvuru yap, kredi limitini ogren",
    "Hafta arasi kargo ucretsiz",
    "Aracin sahibinde ruhsat bulunmali",
    "Microsoft hesabiniz askiya alindi",
    "Indirimlerin hepsi burada!",
    "Ziraat Muhendisleri Odasi genel kurulu yarin",
    "Karayollarinda yogun trafik bekleniyor",
    "Daire A 101 icin aidat odemesi",
    "Izmir'e devlet destegi: basvurular basladi",
    "T C K N bilginizi kimseyle paylasmayin",
]


@pytest.mark.parametrize("mesaj", YANLIS_ALARM_OLMAMALI)
def test_siradan_turkce_marka_iddiasi_uretmez(mesaj):
    a = metin.analiz_et(mesaj)
    assert a.iddia_edilen_marka is None, [(x.marka, [k.sozcuk for k in x.kanitlar]) for x in a.marka_adaylari]
    assert "bozuk_marka_yazimi" not in a.gizleme and "aralikli_yazim" not in a.gizleme


@pytest.mark.parametrize("mesaj,beklenen", [
    ("VakifBank Worldcard ile vergilerinizi 5 taksitle odeyin", "vakifbank"),
    ("Turk Telekom: Turkcell'den gecis yapan musterilere ozel", "turktelekom"),
    ("Tarim kredisi basvurunuz onaylandi. Ziraat Bankasi", "ziraat"),
    ("PTTden: Gonderiniz adreste teslim edilemedi", "ptt"),
    ("PTTye ait kargonuz bekliyor", "ptt"),
    ("P T T: Gonderiniz bekletiliyor", "ptt"),
    ("P.T.T: Gonderiniz bekletiliyor", "ptt"),
    ("H G S: Ihlalli gecisiniz var", "hgs"),
    ("B-I-N-A-N-C-E hesabiniz kisitlandi", "binance"),
    ("РТТ: Gonderiniz adres eksikligi nedeniyle bekletilmektedir", "ptt"),  # Р ve Т Kiril
    ("Garanti: kartiniz bloke edildi", "garanti"),
    ("Yurt ici Kargo: gonderiniz yolda", "yurtici"),
])
def test_dogru_marka(mesaj, beklenen):
    assert metin.analiz_et(mesaj).iddia_edilen_marka == beklenen


@pytest.mark.parametrize("mesaj", [
    "Gonderiniz bekliyor: ptt-kargotakip.lol/adres",
    "Iade icin trendyol-iade.hair/tr",
    "Odeme: hgs-ödeme.com",
    "Giris: EDEVLET-GİRİŞ.COM",
    "Adres: hxxps://ptt-kargo[.]xyz/a",
    "Adres: ptt-kargo[.]com",
])
def test_url_icindeki_marka_sizmaz(mesaj):
    a = metin.analiz_et(mesaj)
    assert a.iddia_edilen_marka is None and a.urller


def test_url_olmayan_metin():
    assert metin.analiz_et("Sn.Musterimiz 1.500 TL borcunuz var").urller == []


def test_tema_ve_sinyal_sozlugu_yanlis_alarmlari():
    assert metin.analiz_et("Dogrulama kodunuz gonderildi: 1234").tema != "kargo"
    assert metin.analiz_et("Hattiniza 10 GB internet paketi tanimlandi").tema == "operator"
    assert "aciliyet" not in metin.analiz_et("Yeni magazamiz acildi").sinyaller
    s = metin.analiz_et("Kargo ucretsiz! Siparisiniz 150TL").sinyaller
    assert "ucret" not in str(s.get("odeme_talebi")) and "150tl" in s["odeme_talebi"]


def test_url_kalibi_dogrusal_surede():
    # Mutlak süre makinenin yüküne bağlı (toplama hattı arka planda çalışıyor); geri izleme patlaması olsaydı
    # girdi iki katına çıkınca süre katlanarak artardı. Doğrusal büyümeyi ve gevşek bir üst sınırı denetle.
    def sure(n):
        bas = time.perf_counter()
        metin.analiz_et("a." * n)
        metin.analiz_et("a-" * n)
        return time.perf_counter() - bas
    kisa, uzun = sure(10000), sure(20000)
    assert uzun < 3 * kisa + 0.3 and uzun < 6


def test_kisa_marka_siradan_sozcugun_parcasi_olmaz():
    for mesaj in ("Ayy hadi istediginiz gibi sonuclansin", "Bence dahada artti gibi", "Tebe gel"):
        assert metin.analiz_et(mesaj).iddia_edilen_marka is None


def test_karayollari_gecis_borcu_kgm_iddiasidir():
    # Karar h (20.12.2026): "Karayolları" tek başına zayıf, "Karayolları geçiş" kurumu adıyla anan bir iddia.
    for m in ("Adınıza ait ödenmemiş Karayolları geçiş borcu bulunmaktadır. <URL>",
              "adınıza ait ihlal karayolları geçiş bulunmaktadır. Yasal işlem başlatılacaktır. <URL> b277",
              "Karayollarından geçiş borcunuz var"):
        assert metin.analiz_et(m).iddia_edilen_marka == "kgm", m
    assert metin.analiz_et("Karayollarında bakım çalışması nedeniyle yol kapalıdır").iddia_edilen_marka is None


def test_gecis_borcu_hgs_tema_kanitidir():
    for m in ("Adınıza ait ödenmemiş Karayolları geçiş borcu bulunmaktadır. İcra takibi başlatılmaması için <URL>",
              "adınıza ait ihlal karayolları geçiş bulunmaktadır. <URL>", "Karayollarından geçiş borcunuz var"):
        assert "hgs" in metin.analiz_et(m).tema_kanitlari, m
