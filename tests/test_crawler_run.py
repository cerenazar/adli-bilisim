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


def yakalama_klasoru(cikti, yid, html=b"<html>PTT</html>", bozuk=False):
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
    cikti = tmp_path / "pages" / "c2"
    (cikti / "PG-3").mkdir(parents=True)
    islenen, canli = run.sonuclari_isle(con, cikti, [{"yakalama_id": "PG-3", "sgb_id": 2, "url": "u", "deneme_no": 1}])
    assert (islenen, canli) == (0, 0)
    assert con.execute("SELECT COUNT(*) FROM sayfa_yakalama").fetchone()[0] == 0
