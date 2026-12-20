from scoring import celiski as c


def uclu(duzey="A", iddia="ptt", url="https://ptt-kargo.xyz/a", url_kaynak="mesaj", sayfa_markasi="ptt",
         istenen=("kart", "cvv"), sinyaller=("odeme_talebi",), canli=True):
    return {
        "match_level": duzey, "synthetic": False,
        "message": {"claimed_brand": iddia},
        "url": {"value": url, "kaynak": url_kaynak},
        "page": {"is_live": canli, "page_brand": sayfa_markasi, "istenen_veriler": list(istenen), "html": None},
        "analiz": {"metin": {"sinyaller": {s: ["x"] for s in sinyaller}}},
    }


def durum(sonuc, ad):
    return next(i.durum for i in sonuc.iliskiler if i.ad == ad)


BILGI_AYNI = {"hedef_url": "https://ptt-kargo.xyz/a", "yonlendirme_zinciri": ["https://ptt-kargo.xyz/a"]}


def test_a_duzeyi_oltalama_alan_adi_ve_sayfa_celisir():
    s = c.skorla(uclu(), BILGI_AYNI)
    assert durum(s, "mesaj_url") == c.CELISIR
    assert durum(s, "url_sayfa") == c.CELISIR
    assert durum(s, "mesaj_sayfa") == c.DESTEKLER          # kit kendi içinde tutarlı
    assert durum(s, "niyet_veri") == c.DESTEKLER           # ödeme mesajı, kart isteyen sayfa
    assert durum(s, "yonlendirme") == c.DESTEKLER
    assert s.karar == "celiski_var" and s.skor == 2 and s.degerlendirilen == 5


def test_meshru_resmi_alan_ve_resmi_sayfa_celiski_yok():
    s = c.skorla(uclu(url="https://www.ptt.gov.tr/", istenen=(), sinyaller=()),
                 {"hedef_url": "https://www.ptt.gov.tr/", "yonlendirme_zinciri": ["https://www.ptt.gov.tr/"]})
    assert durum(s, "mesaj_url") == c.DESTEKLER
    assert durum(s, "url_sayfa") == c.DESTEKLER
    assert durum(s, "niyet_veri") == c.BILINMIYOR
    assert s.karar == "celiski_yok" and s.skor == 0


def test_c_duzeyinde_eslestirme_geregi_iliskiler_bilinmiyor():
    s = c.skorla(uclu(duzey="C", url_kaynak="sayfa_kaydi"), BILGI_AYNI)
    assert durum(s, "mesaj_url") == c.BILINMIYOR
    assert durum(s, "mesaj_sayfa") == c.BILINMIYOR
    assert durum(s, "url_sayfa") == c.CELISIR


def test_sayfa_yoksa_bilinmiyor_celiski_degil_ve_yetersiz_kanit():
    s = c.skorla(uclu(canli=False, sayfa_markasi=None, istenen=()), None)
    for ad in ("mesaj_sayfa", "url_sayfa", "niyet_veri", "yonlendirme"):
        assert durum(s, ad) == c.BILINMIYOR
    assert s.degerlendirilen == 1 and s.karar == "yetersiz_kanit"


def test_mesaj_ve_sayfa_farkli_marka():
    s = c.skorla(uclu(sayfa_markasi="ziraat"), BILGI_AYNI)
    assert durum(s, "mesaj_sayfa") == c.CELISIR


def test_niyet_kargo_mesaji_kart_isteyen_sayfa_odeme_sozu_yok():
    s = c.skorla(uclu(sinyaller=("aciliyet",)), BILGI_AYNI)
    assert durum(s, "niyet_veri") == c.CELISIR


def test_niyet_yalniz_giris_istenirse_celiski_vermez():
    s = c.skorla(uclu(istenen=("sifre", "tckn"), sinyaller=()), BILGI_AYNI)
    assert durum(s, "niyet_veri") == c.BILINMIYOR
    s = c.skorla(uclu(istenen=("sifre",), sinyaller=("bilgi_talebi",)), BILGI_AYNI)
    assert durum(s, "niyet_veri") == c.DESTEKLER


def test_kisaltici_bilinmiyor():
    s = c.skorla(uclu(url="https://bit.ly/abc"), None)
    assert durum(s, "mesaj_url") == c.BILINMIYOR


def test_yonlendirme_baska_alana_celisir_resmi_alana_destekler():
    s = c.skorla(uclu(), {"hedef_url": "https://ptt-kargo.xyz/a",
                          "yonlendirme_zinciri": ["https://ptt-kargo.xyz/a", "https://odeme-sayfasi.top/"]})
    assert durum(s, "yonlendirme") == c.CELISIR
    s = c.skorla(uclu(), {"hedef_url": "https://ptt-kargo.xyz/a",
                          "yonlendirme_zinciri": ["https://ptt-kargo.xyz/a", "https://www.ptt.gov.tr/"]})
    assert durum(s, "yonlendirme") == c.DESTEKLER


def test_her_iliskinin_gerekcesi_var():
    s = c.skorla(uclu(), BILGI_AYNI)
    assert [i.ad for i in s.iliskiler] == list(c.ILISKILER)
    assert all(i.gerekce for i in s.iliskiler)


def test_url_sayfa_yonlendirmeden_sonraki_alana_bakar():
    # Resmî kısaltıcı resmî siteye götürüyor: sayfa resmî alanda durduğu için url_sayfa destekler
    u = uclu(iddia=None, url="https://kisa-ptt.xyz/a", istenen=(), sinyaller=())
    bilgi = {"hedef_url": "https://kisa-ptt.xyz/a",
             "yonlendirme_zinciri": ["https://kisa-ptt.xyz/a", "https://www.ptt.gov.tr/"]}
    s = c.skorla(u, bilgi)
    assert durum(s, "url_sayfa") == c.DESTEKLER
    assert durum(s, "yonlendirme") == c.DESTEKLER        # sayfanın markasının resmî alanına gitti
    # Oltalama alanından başka bir oltalama alanına: ikisi de resmî değil
    bilgi2 = {"hedef_url": "https://ptt-kargo.xyz/a",
              "yonlendirme_zinciri": ["https://ptt-kargo.xyz/a", "https://ptt-odeme.top/"]}
    s2 = c.skorla(uclu(), bilgi2)
    assert durum(s2, "url_sayfa") == c.CELISIR and durum(s2, "yonlendirme") == c.CELISIR


def test_ilgi_eki_unlu_uyumu_kisaltma_ve_istisnalar():
    beklenen = {"Yurtiçi Kargo": "Yurtiçi Kargo'nun", "PTT": "PTT'nin", "Sosyal Güvenlik Kurumu": "Sosyal Güvenlik Kurumu'nun",
                "Garanti BBVA": "Garanti BBVA'nın", "Türk Telekom": "Türk Telekom'un", "HGS (Hızlı Geçiş Sistemi)": "HGS'nin",
                "Karayolları Genel Müdürlüğü": "Karayolları Genel Müdürlüğü'nün", "TÜVTÜRK": "TÜVTÜRK'ün",
                "UYAP (Adalet Bakanlığı)": "UYAP'ın", "A101": "A101'in", "sahibinden.com": "sahibinden.com'un",
                "Binance": "Binance'in", "e-Devlet Kapısı": "e-Devlet Kapısı'nın"}
    for ad, ek in beklenen.items():
        assert c.ilgi_eki(ad) == ek


def test_gerekcede_veri_adlari_okunur():
    assert c._liste({"son_kullanma", "cvv", "kart"}, c.VERI_ADI, c.HASSAS) == "kart numarası, CVV ve son kullanma tarihi"
    assert c._liste({"iban"}, c.VERI_ADI, c.HASSAS) == "IBAN"
