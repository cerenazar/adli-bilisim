import hashlib
import json

import pytest

from collector import sgb
from crawler import run


@pytest.fixture
def con(tmp_path):
    c = sgb.db_ac(tmp_path / "t.sqlite")
    run.tablo_hazirla(c)
    an = run.simdi().strftime("%Y-%m-%dT%H:%M:%S.000000Z")
    for i, url in [(1, "eski.xyz"), (2, "yeni.xyz"), (3, "hxxp-ornek.com")]:
        c.execute("INSERT INTO sgb_kayit (id,url,type,desc,ilk_gorulme_utc,son_gorulme_utc) VALUES (?,?,?,?,?,?)",
                  (i, url, "domain", "PH", an if i > 1 else "2020-01-01T00:00:00Z", an))
    c.commit()
    return c


def test_aday_secimi_eski_kayitlari_ve_canli_yakalananlari_atlar(con):
    con.execute("INSERT INTO sayfa_yakalama (yakalama_id,sgb_id,hedef_url,deneme_no,baslangic_utc,canli_mi,klasor,butunluk_ok)"
                " VALUES ('PG-x-3',3,'https://hxxp-ornek.com/',1,'2020-01-01T00:00:00',1,'x',1)")
    adaylar = run.adaylari_sec(con, saat=72, limit=10)
    assert [a["id"] for a in adaylar] == [2]


def test_hedef_url_alan_adini_https_ile_kurar():
    assert run.hedef_url({"url": "yeni.xyz", "type": "domain"}) == "https://yeni.xyz/"
    assert run.hedef_url({"url": "http://a.com/x", "type": "url"}) == "http://a.com/x"


def yakalama_klasoru(cikti, yid, html=b"<html>" + b"PTT " * 200 + b"</html>", bozuk=False):
    k = cikti / yid
    k.mkdir(parents=True)
    (k / "html.txt").write_bytes(html)
    (k / "shot.png").write_bytes(b"\x89PNG")
    ozet = {"html.txt": hashlib.sha256(html).hexdigest(),
            "shot.png": hashlib.sha256(b"\x89PNG").hexdigest(), "ilk_yanit.html": None}
    if bozuk:
        ozet["html.txt"] = "0" * 64
    (k / "info.json").write_text(json.dumps({"http_durum": 200, "hata": None, "sha256": ozet}))


def test_sonuc_isleme_butunlugu_dogrular(con, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "PROJE_KOKU", tmp_path)
    monkeypatch.setattr(run, "mesru_alanlar", lambda: set())
    cikti = tmp_path / "pages" / "c1"
    yakalama_klasoru(cikti, "PG-1")
    yakalama_klasoru(cikti, "PG-2", bozuk=True)  # dosya sonradan değişmiş gibi
    gorevler = [{"yakalama_id": "PG-1", "sgb_id": 2, "url": "https://yeni.xyz/", "deneme_no": 1},
                {"yakalama_id": "PG-2", "sgb_id": 3, "url": "https://hxxp-ornek.com/", "deneme_no": 1}]
    toplam, canli = run.sonuclari_isle(con, cikti, gorevler)
    assert (toplam, canli) == (2, 2)
    sonuc = dict(con.execute("SELECT yakalama_id, butunluk_ok FROM sayfa_yakalama").fetchall())
    assert sonuc == {"PG-1": 1, "PG-2": 0}


def test_info_json_yoksa_deneme_sayilmaz(con, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "PROJE_KOKU", tmp_path)
    monkeypatch.setattr(run, "mesru_alanlar", lambda: set())
    cikti = tmp_path / "pages" / "c2"
    (cikti / "PG-3").mkdir(parents=True)
    islenen, canli = run.sonuclari_isle(con, cikti, [{"yakalama_id": "PG-3", "sgb_id": 2, "url": "u", "deneme_no": 1}])
    assert (islenen, canli) == (0, 0)
    assert con.execute("SELECT COUNT(*) FROM sayfa_yakalama").fetchone()[0] == 0


def test_baska_siteye_yonlenen_sayfa_canli_sayilmaz(con, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "PROJE_KOKU", tmp_path)
    monkeypatch.setattr(run, "mesru_alanlar", lambda: {"google.com"})
    cikti = tmp_path / "pages" / "c3"
    yakalama_klasoru(cikti, "PG-4")
    info = cikti / "PG-4" / "info.json"
    bilgi = json.loads(info.read_text())
    bilgi["son_url"] = "https://www.google.com/"
    info.write_text(json.dumps(bilgi))
    _, canli = run.sonuclari_isle(con, cikti, [{"yakalama_id": "PG-4", "sgb_id": 2, "url": "https://yeni.xyz/", "deneme_no": 1}])
    assert canli == 0
    assert con.execute("SELECT canli_mi, site_disi FROM sayfa_yakalama").fetchone() == (0, 1)


def test_supheli_alana_yonlendirme_canli_sayilir(con, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "PROJE_KOKU", tmp_path)
    (tmp_path / "brands").mkdir()
    (tmp_path / "brands" / "markalar.yaml").write_text("markalar: [{id: ptt, resmi_alan_adlari: [ptt.gov.tr]}]")
    cikti = tmp_path / "pages" / "c5"
    for yid, son in (("PG-5", "https://baska-kit.sbs/"), ("PG-6", "https://www.ptt.gov.tr/")):
        yakalama_klasoru(cikti, yid)
        info = cikti / yid / "info.json"
        b = json.loads(info.read_text()); b["son_url"] = son; info.write_text(json.dumps(b))
    run.sonuclari_isle(con, cikti, [{"yakalama_id": y, "sgb_id": 2, "url": "https://yeni.xyz/", "deneme_no": 1}
                                    for y in ("PG-5", "PG-6")])
    assert dict(con.execute("SELECT yakalama_id, canli_mi FROM sayfa_yakalama").fetchall()) == {"PG-5": 1, "PG-6": 0}


def test_site_disi_alt_alan_adini_ayni_site_sayar():
    assert not run.site_disi_mi("https://ptt-kargo.xyz/", "https://www.ptt-kargo.xyz/giris")
    assert not run.site_disi_mi("https://a.b.web.app/", "https://a.b.web.app/x")
    assert not run.site_disi_mi("https://ornek.xyz/", None)
    assert run.site_disi_mi("https://ornek.xyz/", "https://www.google.com/")


def test_riskli_url_acilmaz(con):
    assert run.riskli_url("https://kit.xyz/sonuclar/log.txt")
    assert run.riskli_url("http://kit.xyz/a.APK")
    assert not run.riskli_url("https://kit.xyz/giris.php")
    con.execute("INSERT INTO sgb_kayit (id,url,type,desc,ilk_gorulme_utc,son_gorulme_utc) VALUES (9,'http://kit.xyz/x/log.txt','url','PH',?,?)",
                (run.simdi().strftime("%Y-%m-%dT%H:%M:%S.000000Z"),) * 2)
    assert 9 not in [a["id"] for a in run.adaylari_sec(con, saat=72, limit=10)]


def _deneme_ekle(con, sgb_id, no, saat_once):
    zaman = (run.simdi() - run.timedelta(hours=saat_once)).strftime("%Y-%m-%dT%H:%M:%S.000000Z")
    con.execute("INSERT INTO sayfa_yakalama (yakalama_id,sgb_id,hedef_url,deneme_no,baslangic_utc,canli_mi,klasor,butunluk_ok)"
                " VALUES (?,?,?,?,?,0,'x',1)", (f"PG-{sgb_id}-{no}", sgb_id, "u", no, zaman))


def test_alti_saat_dolmadan_tekrar_denenmez(con):
    _deneme_ekle(con, 2, 1, saat_once=2)
    assert 2 not in [a["id"] for a in run.adaylari_sec(con, saat=72, limit=10)]
    con.execute("DELETE FROM sayfa_yakalama")
    _deneme_ekle(con, 2, 1, saat_once=7)
    assert 2 in [a["id"] for a in run.adaylari_sec(con, saat=72, limit=10)]


def test_uc_denemeden_sonra_birakilir(con):
    for no in (1, 2, 3):
        _deneme_ekle(con, 2, no, saat_once=7 * no)
    assert 2 not in [a["id"] for a in run.adaylari_sec(con, saat=72, limit=10)]


def test_icerik_durumu():
    assert run.icerik_durumu("Plesk Obsidian 18.0.82", 5000) == "park"
    assert run.icerik_durumu("Domain Default page", 5000) == "park"
    assert run.icerik_durumu("", 120) == "bos"
    assert run.icerik_durumu("Security Check Required", 5000) == "engel"
    assert run.icerik_durumu("MHRS Online Randevu Sistemi", 5000) is None
    assert run.icerik_durumu("Redirecting...", 5000) == "park"


def test_park_sayfasi_canli_sayilmaz(con, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "PROJE_KOKU", tmp_path)
    monkeypatch.setattr(run, "mesru_alanlar", lambda: set())
    cikti = tmp_path / "pages" / "c6"
    yakalama_klasoru(cikti, "PG-7", html=b"<html>" + b"x" * 1000 + b"</html>")
    info = cikti / "PG-7" / "info.json"
    b = json.loads(info.read_text()); b["sayfa_basligi"] = "Plesk Obsidian 18.0.82"; info.write_text(json.dumps(b))
    run.sonuclari_isle(con, cikti, [{"yakalama_id": "PG-7", "sgb_id": 2, "url": "https://yeni.xyz/", "deneme_no": 1}])
    assert con.execute("SELECT canli_mi, icerik_durumu FROM sayfa_yakalama").fetchone() == (0, "park")
