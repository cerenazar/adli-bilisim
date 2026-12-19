import json
import urllib.parse

from collector.sgb import db_ac
from collector.sgb_ara import SEMA_ARAMA, arama_url, terim_ara


def _kayit(i, url):
    return {"id": i, "url": url, "type": "domain", "desc": "BP", "source": "x", "date": "2026-05-01 10:00:00",
            "criticality_level": 1, "connectiontype": "x"}


def test_arama_url_q_parametresi():
    q = urllib.parse.parse_qs(urllib.parse.urlparse(arama_url("ngpmit.cc", 2, 500)).query)
    assert q == {"q": ["ngpmit.cc"], "per-page": ["500"], "page": ["2"]}


def test_terim_ara_sayfalar_ve_kayit(tmp_path):
    con = db_ac(tmp_path / "t.sqlite")
    con.executescript(SEMA_ARAMA)
    cid = con.execute("INSERT INTO calisma (baslangic_utc) VALUES ('x')").lastrowid
    sayfalar = {1: [_kayit(1, "a.kgm.cc"), _kayit(2, "b.kgm.cc")], 2: [_kayit(3, "c.kgm.cc")]}
    istekler = []

    def getter(url):
        istekler.append(url)
        s = int(urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["page"][0])
        return 200, json.dumps({"totalCount": 3, "models": sayfalar[s]}).encode()

    s = terim_ara(con, tmp_path / "ham", cid, "kgm", sayfa_boyutu=2, getter=getter, uyku=lambda _: None)
    assert (s["toplam"], s["cekilen"], s["yeni"]) == (3, 3, 3)
    assert len(istekler) == 2
    assert con.execute("SELECT COUNT(*) FROM sgb_arama WHERE terim='kgm'").fetchone()[0] == 2
    assert con.execute("SELECT COUNT(*) FROM ham_yanit").fetchone()[0] == 2
    # tekrar aramada yeni kayıt eklenmez
    s2 = terim_ara(con, tmp_path / "ham", cid, "kgm", sayfa_boyutu=2, getter=getter, uyku=lambda _: None)
    assert s2["yeni"] == 0


def test_en_fazla_sayfa_siniri(tmp_path):
    con = db_ac(tmp_path / "t.sqlite")
    con.executescript(SEMA_ARAMA)
    cid = con.execute("INSERT INTO calisma (baslangic_utc) VALUES ('x')").lastrowid
    n = iter(range(1, 100))

    def getter(url):
        return 200, json.dumps({"totalCount": 50, "models": [_kayit(next(n), "x.com")]}).encode()

    s = terim_ara(con, tmp_path / "ham", cid, "x", sayfa_boyutu=1, en_fazla_sayfa=2, getter=getter,
                  uyku=lambda _: None)
    assert s["cekilen"] == 2 and s["toplam"] == 50
