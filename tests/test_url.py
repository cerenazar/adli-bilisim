from datetime import date

import pytest

from analyzers import url


def kodlar(a):
    return [b.kod for b in a.bulgular]


@pytest.mark.parametrize("adres, marka, teknik", [
    ("https://ptt-kargo-takip.xyz/adres", "ptt", "birlesik"),
    ("https://pttkargo-sorgu.com", "ptt", "birlesik"),
    ("https://yapkiredi.com.tr/x", "yapikredi", "yazim_hatasi"),
    ("https://yapkredigiris.com", "yapikredi", "yazim_hatasi"),
    ("https://netfilx.com", "netflix", "yazim_hatasi"),
    ("https://suratkarg0.com/", "surat", "rakam_ikamesi"),
    ("https://instagrarn.net/", "instagram", "harf_benzetme"),
    ("https://xn--kbank-3ve.com", "akbank", "homoglif"),          # Kiril "а"
    ("https://xn--sbank-m4a.net", "isbank", "turkce_harf"),       # "ısbank"
    ("https://whatsapp-sorguqgc.vercel.app/tr", "whatsapp", "birlesik"),
    ("pazarama.ilekargotakibim.com", "pazarama", "alt_alan_adi"),
    ("https://turkishairlines.com.odeme-1jgv.top/", "thy", "resmi_alan_gorunumu"),
    ("https://akbank-com.onay-as0o.shop/", "akbank", "resmi_alan_gorunumu"),
    ("edevlet.gov.tr-dogrulama.sbs", "edevlet", "gov_tr_taklidi"),
    ("online-cebteteb.my-homeip.de", "teb", "yazim_hatasi"),
])
def test_alan_adinda_marka_ve_teknik(adres, marka, teknik):
    a = url.analiz_et(adres)
    assert a.alan_markasi == marka
    assert teknik in a.teknikler
    assert a.supheli
    assert a.resmi_marka is None


@pytest.mark.parametrize("adres, marka", [
    ("https://www.ziraatbank.com.tr/x", "ziraat"),
    ("hxxps://ptt[.]gov[.]tr", "ptt"),
    ("https://hgs.ptt.gov.tr/sorgu", "hgs"),
    ("http://url.parafcard.com.tr/0E", "halkbank"),   # ikincil resmî alan
    ("www.finansbank.com.tr'den", "qnb"),             # metne yapışık Türkçe ek
])
def test_resmi_alan_supheli_degil(adres, marka):
    a = url.analiz_et(adres)
    assert a.resmi_marka == marka
    assert a.alan_markasi is None and not a.supheli and a.puan == 0


def test_kisaltici_ve_mesajlasma_tek_basina_supheli_degil():
    for adres, kod in (("https://bit.ly/abc", "kisaltici"), ("t.me/vip_1", "mesajlasma")):
        a = url.analiz_et(adres)
        assert kod in kodlar(a) and not a.supheli and a.alan_markasi is None


def test_tire_otesinde_eslesme_yok():
    # "giris-cepteb" içinde İşbank'ın "iscep"i aranmamalı; "sahibinden-param" Enpara değil
    assert url.analiz_et("bireysel-giris-cepteb.my-homeip.de").alan_markasi == "teb"
    assert url.analiz_et("sahibinden-param-guvende.ilan-siparis-tr.online").alan_markasi == "sahibinden"


def test_kisa_marka_baska_sozcugun_icinde_eslesmez():
    assert url.analiz_et("uygunotokiralama.online").alan_markasi is None    # "toki"
    assert url.analiz_et("tebrikler-kazandiniz.com").alan_markasi is None  # "teb"


def test_zayif_sozcuk_orta_bulgu_verir():
    a = url.analiz_et("garantihizli.duckdns.org")
    assert a.alan_markasi == "garanti"
    assert "zayif_marka_sozcugu" in kodlar(a) and "paylasimli_alan" in kodlar(a)
    assert a.kayitli_alan == "garantihizli.duckdns.org"


def test_ek_paylasimli_hizmet_kayitli_alani():
    a = url.analiz_et("online-cebteteb.my-homeip.de")
    assert a.kayitli_alan == "online-cebteteb.my-homeip.de"
    assert "paylasimli_alan" in kodlar(a)


def test_punycode_tireleri_sayilmaz():
    assert "cok_tire" not in kodlar(url.analiz_et("https://xn--kbank-3ve.com"))


def test_ip_ve_kullanici_hilesi():
    assert "ip_adresi" in kodlar(url.analiz_et("http://192.168.1.1/a"))
    a = url.analiz_et("https://www.ziraatbank.com.tr@kotu.xyz/giris")
    assert a.host == "kotu.xyz" and "kullanici_hilesi" in kodlar(a) and a.supheli


def test_alan_yasi_bulgusu():
    a = url.analiz_et("ornek-site.com", kayit_tarihi=date(2026, 11, 28), referans_tarih=date(2026, 12, 2))
    assert "yeni_alan" in kodlar(a) and a.supheli
    a = url.analiz_et("ornek-site.com", kayit_tarihi=date(2020, 1, 1), referans_tarih=date(2026, 12, 2))
    assert "yeni_alan" not in kodlar(a) and "genc_alan" not in kodlar(a)


def test_markasiz_alan_markasi_yok():
    for adres in ("telefonmagazasi.com", "carfilovista.com.tr", "sozlesme.guvenilir-islemler.com"):
        assert url.analiz_et(adres).alan_markasi is None


def test_joker_ozel_uzanti_cokmez():
    # PSL'de "*.localto.net" özel uzantı: adresin tamamı uzantı sayılır, kayıtlı alan adı boş kalırdı
    a = url.analiz_et("edevlet.localto.net")
    assert a.kayitli_alan == "edevlet.localto.net"
    assert "paylasimli_alan" in [b.kod for b in a.bulgular]
    assert a.alan_markasi == "edevlet"
