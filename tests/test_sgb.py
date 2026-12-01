import hashlib
import json
import urllib.parse

import pytest

from collector import sgb


def kayit(i, desc="PH", tur="domain", date="2026-12-01 10:00:00"):
    return {"id": i, "url": f"ornek{i}.xyz", "type": tur, "desc": desc, "source": "IH",
            "date": date, "criticality_level": 4, "connectiontype": "PH"}


class SahteSunucu:
    """desc/type'a göre kayıt listesi tutar, API gibi sayfalayarak döner."""

    def __init__(self, veri, hatalar=None):
        self.veri = veri               # {(desc, type): [kayıtlar]}
        self.hatalar = list(hatalar or [])  # sırayla döndürülecek hata kodları
        self.istekler = []

    def __call__(self, url):
        self.istekler.append(url)
        if self.hatalar:
            return self.hatalar.pop(0), b"rate limited"
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        kayitlar = self.veri.get((q["desc"], q["type"]), [])
        boyut, sayfa = int(q["per-page"]), int(q["page"])
        dilim = kayitlar[(sayfa - 1) * boyut: sayfa * boyut]
        sayfa_sayisi = max(1, -(-len(kayitlar) // boyut))
        govde = {"totalCount": len(kayitlar), "count": len(dilim), "models": dilim,
                 "page": sayfa - 1, "pageCount": sayfa_sayisi}
        return 200, json.dumps(govde).encode()


@pytest.fixture
def con(tmp_path):
    return sgb.db_ac(tmp_path / "t.sqlite")


def test_tum_sayfalari_ceker_ve_kayitlari_yazar(con, tmp_path):
    sunucu = SahteSunucu({("PH", "domain"): [kayit(i) for i in range(25, 0, -1)]})
    uykular = []
    yeni = sgb.topla(con, tmp_path / "ham", sayfa_boyutu=10, getter=sunucu, uyku=uykular.append)
    assert yeni == 25
    assert con.execute("SELECT COUNT(*) FROM sgb_kayit").fetchone()[0] == 25
    ph_istekleri = [u for u in sunucu.istekler if "desc=PH" in u and "type=domain" in u]
    assert [dict(urllib.parse.parse_qsl(urllib.parse.urlparse(u).query))["page"] for u in ph_istekleri] == ["1", "2", "3"]
    assert all(s > 0 for s in uykular)  # istekler arasında her zaman bekleniyor


def test_tekrar_eden_kayitlar_id_ile_tekillesir(con, tmp_path):
    # Sayfa kayması: aynı kayıt iki sayfada birden geliyor
    kayitlar = [kayit(5), kayit(4), kayit(3), kayit(3), kayit(2)]
    sunucu = SahteSunucu({("PH", "domain"): kayitlar})
    yeni = sgb.topla(con, tmp_path / "ham", sayfa_boyutu=2, getter=sunucu, uyku=lambda s: None)
    assert yeni == 4
    # İkinci çalıştırmada hiçbir şey yeni değil
    yeni2 = sgb.topla(con, tmp_path / "ham", sayfa_boyutu=2, getter=sunucu, uyku=lambda s: None)
    assert yeni2 == 0


def test_429_gelince_geri_cekilip_yeniden_dener(con, tmp_path):
    sunucu = SahteSunucu({("PH", "domain"): [kayit(1)]}, hatalar=[429, 503])
    uykular = []
    yeni = sgb.topla(con, tmp_path / "ham", getter=sunucu, uyku=uykular.append)
    assert yeni == 1
    assert uykular[:2] == [10.0, 20.0]  # üstel geri çekilme


def test_ham_yanit_sha256_ile_kaydedilir(con, tmp_path, monkeypatch):
    monkeypatch.setattr(sgb, "PROJE_KOKU", tmp_path)
    sunucu = SahteSunucu({("BP", "url"): [kayit(7, desc="BP", tur="url")]})
    sgb.topla(con, tmp_path / "ham", getter=sunucu, uyku=lambda s: None)
    satirlar = con.execute("SELECT dosya_yolu, sha256, kayit_sayisi FROM ham_yanit").fetchall()
    assert len(satirlar) == 4  # 2 kategori x 2 tür
    for yol, ozet, _ in satirlar:
        assert hashlib.sha256((tmp_path / yol).read_bytes()).hexdigest() == ozet
    bp = con.execute("SELECT ham_yanit_id FROM sgb_kayit WHERE id = 7").fetchone()
    assert bp is not None


def test_sema_degisirse_hata_verir_ve_calisma_hata_olarak_isaretlenir(con, tmp_path):
    def bozuk(url):
        return 200, b'{"items": []}'
    with pytest.raises(RuntimeError, match="şeması değişmiş"):
        sgb.topla(con, tmp_path / "ham", getter=bozuk, uyku=lambda s: None)
    assert con.execute("SELECT durum FROM calisma").fetchone()[0] == "hata"


def test_baslangic_tarihi_son_kayittan_bir_gun_once(con, tmp_path):
    sunucu = SahteSunucu({("PH", "domain"): [kayit(1, date="2026-11-30 23:10:00")]})
    sgb.topla(con, tmp_path / "ham", getter=sunucu, uyku=lambda s: None)
    assert sgb.baslangic_tarihi(con, "PH", "domain", 3) == "2026-11-29"


def test_json_olmayan_yanit_delil_olarak_saklanir(con, tmp_path):
    waf = b"<html>Request blocked</html>"
    with pytest.raises(RuntimeError, match="JSON değil"):
        sgb.topla(con, tmp_path / "ham", getter=lambda url: (200, waf), uyku=lambda s: None)
    sha, = con.execute("SELECT sha256 FROM ham_yanit").fetchone()
    assert sha == hashlib.sha256(waf).hexdigest()


def test_son_denemeden_sonra_beklemez():
    bekleyisler = []
    with pytest.raises(RuntimeError, match="3 denemede"):
        sgb.saygili_get("u", getter=lambda url: (503, b""), uyku=bekleyisler.append, deneme=3)
    assert bekleyisler == [10.0, 20.0]
