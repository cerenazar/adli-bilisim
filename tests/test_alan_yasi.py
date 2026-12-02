import json
import sqlite3
from datetime import date

from analyzers import alan_yasi

RDAP_YANIT = {
    "events": [{"eventAction": "registration", "eventDate": "2026-11-30T10:00:00Z"},
               {"eventAction": "expiration", "eventDate": "2027-11-30T10:00:00Z"}],
    "entities": [{"roles": ["registrar"], "vcardArray": ["vcard", [["version", {}, "text", "4.0"],
                                                                   ["fn", {}, "text", "Ornek Registrar"]]]}],
}


def test_sorgu_alani_paylasimli_ve_icann():
    assert alan_yasi.sorgu_alani("garantihizli.duckdns.org") == (None, "paylasimli")
    assert alan_yasi.sorgu_alani("online-x.my-homeip.de") == (None, "paylasimli")
    assert alan_yasi.sorgu_alani("https://a.b.ptt-kargo.xyz/x") == ("ptt-kargo.xyz", None)
    assert alan_yasi.sorgu_alani("hxxps://kotu[.]com[.]tr/a") == ("kotu.com.tr", None)


def test_sorgula_kayit_tarihi_ve_delil(tmp_path, monkeypatch):
    monkeypatch.setattr(alan_yasi, "KLASOR", tmp_path / "rdap")
    monkeypatch.setattr(alan_yasi, "KOK", tmp_path)
    istenen = []

    def getter(url):
        istenen.append(url)
        return 200, json.dumps(RDAP_YANIT).encode()

    k = alan_yasi.sorgula("ptt-kargo.xyz", {"xyz": "https://rdap.ornek/"}, getter)
    assert istenen == ["https://rdap.ornek/domain/ptt-kargo.xyz"]   # yalnızca alan adı gönderilir
    assert k["durum"] == "tamam" and k["kayit_tarihi"] == "2026-11-30"
    assert k["kayit_kurulusu"] == "Ornek Registrar" and len(k["ham_sha256"]) == 64
    assert (tmp_path / "rdap" / "ptt-kargo.xyz.json").exists()


def test_sorgula_rdap_yok_ve_bulunamadi(tmp_path, monkeypatch):
    monkeypatch.setattr(alan_yasi, "KLASOR", tmp_path / "rdap")
    monkeypatch.setattr(alan_yasi, "KOK", tmp_path)
    assert alan_yasi.sorgula("kotu.com.tr", {"xyz": "https://r/"}, lambda u: 1 / 0)["durum"] == "rdap_yok"
    assert alan_yasi.sorgula("yok.xyz", {"xyz": "https://r/"}, lambda u: (404, b"{}"))["durum"] == "bulunamadi"


def test_kayit_tarihi_veritabanindan():
    db = sqlite3.connect(":memory:")
    db.executescript(alan_yasi.SEMA)
    alan_yasi.kaydet(db, {"alan": "ptt-kargo.xyz", "sorgu_utc": "2026-12-02T00:00:00Z", "durum": "tamam",
                          "kayit_tarihi": "2026-11-30"})
    assert alan_yasi.kayit_tarihi(db, "https://ptt-kargo.xyz/a") == date(2026, 11, 30)
    assert alan_yasi.kayit_tarihi(db, "baska.xyz") is None
