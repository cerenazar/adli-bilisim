import json
import sqlite3

import pytest

from analyzers import alan_yasi
from dataset import olustur as o
from messages.ekle import kayit_olustur

PTT_HTML = ("<html><head><title>PTT Kargo Takip</title></head><body><img src='/ptt-logo.png' alt='PTT'>"
            "<p>Gönderiniz adres eksikliği nedeniyle bekletilmektedir.</p><input type='password' name='sifre'>"
            + "<p>PTT</p>" * 30 + "</body></html>")


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    """Bir canlı PTT sayfası yakalanmış sahte proje."""
    monkeypatch.setattr(o, "KOK", tmp_path)
    klasor = tmp_path / "data" / "pages" / "R1" / "PG-R1-11"
    klasor.mkdir(parents=True)
    (klasor / "info.json").write_text(json.dumps({"hedef_url": "https://ptt-kargo.xyz/", "son_url": "https://ptt-kargo.xyz/"}))
    (klasor / "html.txt").write_text(PTT_HTML, encoding="utf-8")
    db = sqlite3.connect(":memory:")
    db.executescript(alan_yasi.SEMA + """
        CREATE TABLE sgb_kayit (id INTEGER PRIMARY KEY, url TEXT, type TEXT, desc TEXT, date TEXT);
        CREATE TABLE sayfa_yakalama (yakalama_id TEXT, sgb_id INTEGER, canli_mi INTEGER, klasor TEXT,
            yakalama_utc TEXT, sha256_shot TEXT, sha256_html TEXT, sha256_info TEXT, butunluk_ok INTEGER);""")
    db.execute("INSERT INTO sgb_kayit VALUES (11, 'ptt-kargo.xyz', 'domain', 'PH', '2026-12-01')")
    db.execute("INSERT INTO sayfa_yakalama VALUES ('PG-R1-11', 11, 1, 'data/pages/R1/PG-R1-11', "
               "'2026-12-02T10:00:00Z', 'aa', 'bb', 'cc', 1)")
    alan_yasi.kaydet(db, {"alan": "ptt-kargo.xyz", "sorgu_utc": "2026-12-02T00:00:00Z", "durum": "tamam",
                          "kayit_tarihi": "2026-11-30"})
    return db


def test_a_duzeyi_mesajdaki_url_yakalanan_sayfa(ortam):
    m = {"mesaj_id": "M0001", **kayit_olustur("PTT: Adresiniz eksik, guncelleyin hxxps://ptt-kargo[.]xyz/a",
                                              "sikayetvar", "sms")}
    ucluler, sayac = o.olustur([m], ortam, {})
    u = ucluler[0]
    assert sayac["A_gercek"] == 1 and u["match_level"] == "A" and u["url"]["kaynak"] == "mesaj"
    assert u["page"]["sha256_html"] == "bb" and u["page"]["butunluk_ok"] is True     # özetler DB'den
    assert u["page"]["page_brand"] == "ptt" and u["page"]["has_login_form"]
    assert u["url"]["kayit_tarihi"] == "2026-11-30" and "yeni_alan" in u["analiz"]["url"]["bulgular"]
    # Mesaj PTT diyor, alan adı da PTT'yi çağrıştırıyor (aynı marka, o yüzden domain_brand_vs_claimed yok),
    # ama alan adı PTT'nin resmî alanı değil; sayfa PTT'yi taklit ediyor, alan adı PTT'nin değil.
    assert u["labels"]["contradictions"] == ["domain_vs_claimed_brand", "page_brand_vs_domain"]
    assert u["labels"]["etiketleyen"] == "otomatik_oneri" and u["labels"]["insan_onayi"] is False


def test_mesru_ve_bahis_mesaji_oltalama_sayfasiyla_eslesmez(ortam):
    # Aynı URL'yi taşısa bile meşru/bahis sınıfındaki mesaj oltalama üçlüsü olmaz
    for no, sinif in (("M0101", "mesru"), ("M0102", "bahis")):
        m = {"mesaj_id": no, **kayit_olustur("PTT: Adresiniz eksik hxxps://ptt-kargo[.]xyz/a", "bulwark", "sms",
                                             sinif=sinif)}
        ucluler, sayac = o.olustur([m], ortam, {})
        assert ucluler == [] and sayac[f"sinif_disi_{sinif}"] == 1


def test_c_duzeyi_ayni_marka_ve_tema(ortam):
    m = {"mesaj_id": "M0002", **kayit_olustur("PTT: Gonderiniz teslim edilemedi, adres bilgilerinizi guncelleyin <URL>",
                                              "forum", "sms")}
    ucluler, _ = o.olustur([m], ortam, {})
    u = ucluler[0]
    assert u["match_level"] == "C" and u["url"]["kaynak"] == "sayfa_kaydi"
    assert u["c_eslesme"]["tema_uyumu"] == "ayni" and u["c_eslesme"]["mesaj_temasi"] == "kargo"


def test_c_duzeyi_tema_farkliysa_eslesmez(ortam):
    m = {"mesaj_id": "M0003", **kayit_olustur("PTT: Bitcoin yatirimi ile gunluk 5000 TL kazanc, hemen katil",
                                              "forum", "sms")}
    ucluler, sayac = o.olustur([m], ortam, {})
    assert ucluler == [] and sayac["tema_farkli_eslesmedi"] == 1


def test_sosyal_platform_kanal_olarak_iddia_sayilmaz(ortam, monkeypatch):
    monkeypatch.setattr(o, "iddia_edilen_marka", lambda m: ("whatsapp", "metin_modulu"))
    m = {"mesaj_id": "M0004", **kayit_olustur("Is ilani: WhatsApp'tan yazin", "forum", "sms")}
    assert o.olustur([m], ortam, {})[0] == []


def test_insan_etiketi_sayfa_markasinin_onune_gecer(ortam):
    m = {"mesaj_id": "M0005", **kayit_olustur("Adres hatasi: https://ptt-kargo.xyz/b", "forum", "sms")}
    u = o.olustur([m], ortam, {"PG-R1-11": {"yakalama_id": "PG-R1-11", "page_brand": "yurtici",
                                            "etiketleyen": "insan"}})[0][0]
    assert u["page"]["page_brand"] == "yurtici" and u["page"]["page_brand_kaynagi"] == "insan"


def test_tema_uyumu():
    assert o.tema_uyumu("kargo", "kargo") == "ayni"
    assert o.tema_uyumu("kargo", "eticaret") == "ayni"
    assert o.tema_uyumu(None, "banka") == "bilinmiyor"
    assert o.tema_uyumu("diger_dolandiricilik", "eticaret") == "farkli"
    assert o.tema_uyumu("banka", "yatirim") == "ayni"  # karar f
    assert o.tema_uyumu("edevlet", "hgs", {"edevlet": 2, "hgs": 1}) == "kanitta_var"  # karar g
    assert o.tema_uyumu("edevlet", "hgs", {"edevlet": 2}) == "farkli"


def test_mesru_ucluler_resmi_sayfa_ve_sayfasiz(ortam, tmp_path):
    from crawler.resmi_yakala import SEMA
    ortam.executescript(SEMA)
    klasor = tmp_path / "data" / "pages_resmi" / "R" / "RS-R-001"
    klasor.mkdir(parents=True)
    (klasor / "info.json").write_text(json.dumps({"hedef_url": "https://www.ptt.gov.tr/"}))
    (klasor / "html.txt").write_text("<html><head><title>PTT</title></head><body>" + "<p>PTT</p>" * 30
                                     + "</body></html>", encoding="utf-8")
    ortam.execute("INSERT INTO resmi_yakalama (yakalama_id, host, hedef_url, mesaj_idleri, canli_mi, klasor, "
                  "butunluk_ok) VALUES ('RS-R-001', 'www.ptt.gov.tr', 'https://www.ptt.gov.tr/', '[]', 1, "
                  "'data/pages_resmi/R/RS-R-001', 1)")
    m1 = {"mesaj_id": "M0001", **kayit_olustur("PTT: Gonderiniz yola cikti https://www.ptt.gov.tr/takip",
                                               "bulwark", "sms", sinif="mesru")}
    m2 = {"mesaj_id": "M0002", **kayit_olustur("Kampanya detaylari https://bit.ly/abc", "bulwark", "sms",
                                               sinif="mesru")}
    m3 = {"mesaj_id": "M0003", **kayit_olustur("Toplantı yarın 10'da", "bulwark", "sms", sinif="mesru")}
    ucluler, sayac = o.mesru_ucluler([m1, m2, m3], ortam)
    assert [u["match_level"] for u in ucluler] == ["M", "M"]
    assert ucluler[0]["page"]["is_live"] and ucluler[0]["page"]["kapsam"] == "alan_adinin_ana_sayfasi"
    assert ucluler[0]["labels"]["is_phishing"] is False
    assert ucluler[1]["page"]["is_live"] is False
    assert sayac == {"sayfali": 1, "sayfasiz": 1, "baglantisiz": 1}


def test_c_tema_markasiz_bagli_mesaj_ayri_listeye(ortam):
    # Markasız ama kargo temalı, bağlantılı gerçek mesaj: C düzeyi olmaz, ayrı "C_tema" listesine girer.
    m = {"mesaj_id": "M0005", **kayit_olustur("Gonderiniz adres eksikligi nedeniyle teslim edilemedi, "
                                              "adresinizi guncelleyin <URL>", "sikayetvar", "sms")}
    tema: list = []
    ucluler, sayac = o.olustur([m], ortam, {}, tema_cikti=tema)
    assert ucluler == [] and sayac["C_tema_gercek"] == 1 and len(tema) == 1
    u = tema[0]
    assert u["match_level"] == "C_tema" and u["id"].startswith("tt-")
    assert u["c_eslesme"]["kural"] == "ayni_tema_markasiz" and u["c_eslesme"]["mesaj_temasi"] == "kargo"
    assert u["message"]["claimed_brand"] is None and u["page"]["page_brand"] == "ptt"
    # tema_cikti verilmezse eski davranış: eşleşmeyen sayılır
    assert o.olustur([m], ortam, {})[1]["eslesmeyen_gercek"] == 1


def test_c_tema_baglantisiz_ya_da_sentetik_mesaj_girmez(ortam):
    linksiz = {"mesaj_id": "M0006", **kayit_olustur("Gonderiniz adres eksikligi nedeniyle teslim edilemedi",
                                                    "sikayetvar", "sms")}
    tema: list = []
    _, sayac = o.olustur([linksiz], ortam, {}, tema_cikti=tema)
    assert tema == [] and sayac["eslesmeyen_gercek"] == 1


def test_elle_tema_kabulu(ortam, monkeypatch):
    monkeypatch.setitem(o.ELLE_TEMA_KABUL, "M0003", "deneme gerekçesi")
    m = {"mesaj_id": "M0003", **kayit_olustur("PTT: Bitcoin yatirimi ile gunluk 5000 TL kazanc, hemen katil",
                                              "forum", "sms")}
    ucluler, _ = o.olustur([m], ortam, {})
    assert ucluler[0]["match_level"] == "C"
    assert ucluler[0]["c_eslesme"]["tema_uyumu"] == "elle_kabul"
    assert ucluler[0]["c_eslesme"]["elle_kabul_gerekcesi"] == "deneme gerekçesi"
