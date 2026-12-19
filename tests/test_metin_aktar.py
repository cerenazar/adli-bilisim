import json

from messages import ekle as me
from messages import metin_aktar as ma


def test_donem():
    assert ma.donem("2026-05") == "ana"
    assert ma.donem("2024") == "ana"
    assert ma.donem("2023-11") == "eski"
    assert ma.donem(None) == "bilinmiyor"


def _aday(tarih):
    return {"url": "https://ornek.test/s1", "kaynak_turu": "sikayetvar", "platform": "sikayetvar", "tarih": tarih,
            "sms": "Sayın Ahmet Yılmaz, HGS borcunuz var. <URL>", "alinti": "kismi", "link_var": True, "not": "n"}


def test_aktarim_kaydi(tmp_path):
    kaynak = tmp_path / "aday.jsonl"
    kaynak.write_text(json.dumps(_aday("2026-05"), ensure_ascii=False) + "\n" +
                      json.dumps(_aday("2026") | {"sms": "PTT: adres eksik <URL>"}, ensure_ascii=False) + "\n")
    hedef = tmp_path / "m.jsonl"
    ma.main(kaynak, tmp_path / "yok.sqlite", hedef)
    k1, k2 = me.kayitlari_oku(hedef)
    assert k1["sinif"] == "oltalama" and k1["kanal"] == "sms" and k1["toplama_ayi"] == "2026-05"
    assert "Ahmet" not in k1["metin"] and k1["alinti"] == "kismi" and k1["donem"] == "ana"
    assert k1["kaynak_url"] == "https://ornek.test/s1" and k1["toplama_yontemi"] == "arama_motoru_dizini"
    # yalnızca yılı bilinen tarih ay alanına "2026" olarak yazılmaz
    assert len(k2["toplama_ayi"]) == 7 and k2["gorulme_tarihi"] == "2026" and k2["donem"] == "ana"


def _sgb_db(yol):
    import sqlite3
    con = sqlite3.connect(yol)
    con.execute("CREATE TABLE sgb_kayit (id INTEGER PRIMARY KEY, url TEXT, type TEXT, desc TEXT, date TEXT)")
    con.executemany("INSERT INTO sgb_kayit VALUES (?,?,?,?,?)", [
        (1, "btlym.xyz", "domain", "BP", "2025-08-06 10:00:00"),
        (2, "kgm.izsmy.xyz", "domain", "PH", "2026-08-17 10:00:00"),
        (3, "is.gd", "domain", "PH", "2026-01-01 00:00:00"),
        (4, "baska-btlym.xyz", "domain", "PH", "2026-01-01 00:00:00")])
    con.commit()
    con.close()


def test_sgb_kanit_eslesme(tmp_path):
    db = tmp_path / "s.sqlite"
    _sgb_db(db)
    k = ma.sgb_kanit(["https://btlym.xyz/VMOY"], db)
    assert [x["sgb_id"] for x in k] == [1] and k[0]["desc"] == "BP" and k[0]["tarih"] == "2025-08-06"
    # SGB'deki alt alan adı, mesajdaki kök alan adıyla eşleşir; tersi de
    assert [x["sgb_id"] for x in ma.sgb_kanit(["izsmy.xyz"], db)] == [2]
    assert [x["sgb_id"] for x in ma.sgb_kanit(["a.kgm.izsmy.xyz"], db)] == [2]
    # kısaltıcılar ve yalnızca sonu benzeyen alan adları eşleşmez
    assert ma.sgb_kanit(["https://is.gd/abc"], db) == []
    assert ma.sgb_kanit(["tlym.xyz"], db) == []


def test_yeniden_calistirma_yerinde_gunceller(tmp_path):
    db = tmp_path / "s.sqlite"
    _sgb_db(db)
    hedef = tmp_path / "m.jsonl"
    kaynak = tmp_path / "aday.jsonl"
    aday = _aday(None) | {"sms": "HGS borcunuz var https://btlym.xyz/VMOY"}
    kaynak.write_text(json.dumps(aday, ensure_ascii=False) + "\n")
    ma.main(kaynak, db, hedef)
    (k,) = me.kayitlari_oku(hedef)
    assert k["donem"] == "bilinmiyor" and k["sgb_kanit"][0]["sgb_id"] == 1
    kaynak.write_text(json.dumps(aday | {"tarih": "2025-08", "not": "tarih bulundu"}, ensure_ascii=False) + "\n")
    ma.main(kaynak, db, hedef)
    (k2,) = me.kayitlari_oku(hedef)
    assert k2["mesaj_id"] == k["mesaj_id"] and k2["donem"] == "ana" and k2["toplama_ayi"] == "2025-08"
    assert k2["kaynak_notu"] == "tarih bulundu"


def test_kurum_kanit_eslesme(tmp_path):
    teyit = tmp_path / "t.json"
    teyit.write_text(json.dumps([{"kurum": "kgm", "alan": "kgm.ngpmit.cc", "tarih": "2026-04-30",
                                  "kaynak_url": "https://www.kgm.gov.tr/duyuru"}]), encoding="utf-8")
    # mesajdaki kök alan adı, duyurudaki alt alan adıyla eşleşir; tersi de
    k = ma.kurum_kanit(["ngpmit.cc/Secure/gov-TR"], teyit)
    assert [x["kurum"] for x in k] == ["kgm"] and k[0]["eslesen_alan"] == "ngpmit.cc"
    assert ma.kurum_kanit(["https://x.kgm.ngpmit.cc/a"], teyit)[0]["alan"] == "kgm.ngpmit.cc"
    assert ma.kurum_kanit(["gpmit.cc", "https://is.gd/x"], teyit) == []
    assert ma.kurum_kanit(["ngpmit.cc"], tmp_path / "yok.json") == []


def test_mesru_aday_sinifi_ve_tutar_maskesi(tmp_path):
    hedef, kaynak = tmp_path / "m.jsonl", tmp_path / "aday.jsonl"
    aday = _aday("2026-03") | {"sms": "Yurtici Kargo: 250,00 TL tutarli gonderiniz teslim edilmistir.",
                               "sinif": "mesru", "link_var": False}
    kaynak.write_text(json.dumps(aday, ensure_ascii=False) + "\n")
    ma.main(kaynak, tmp_path / "yok.sqlite", hedef, tmp_path / "yok.json")
    (k,) = me.kayitlari_oku(hedef)
    assert k["sinif"] == "mesru" and "250,00" not in k["metin"]


def test_geri_arama_kaydi_ve_aramada_verilen_alan_adi(tmp_path):
    db = tmp_path / "s.sqlite"
    _sgb_db(db)
    hedef, kaynak = tmp_path / "m.jsonl", tmp_path / "aday.jsonl"
    aday = _aday("2026-08") | {"sms": "Sn. Ali Veli, uzlaştırma dosyanızın savcılığa iadesi için son gündür. "
                                      "Mağduriyet yaşamamak adına arayın: 0212 908 14 05",
                               "link_var": False, "yontem": "geri_arama", "aramada_alan_adlari": ["btlym.xyz"]}
    kaynak.write_text(json.dumps(aday, ensure_ascii=False) + "\n")
    ma.main(kaynak, db, hedef, tmp_path / "yok.json")
    (k,) = me.kayitlari_oku(hedef)
    assert k["sinif"] == "oltalama" and k["saldiri_yolu"] == "geri_arama"
    assert k["aramada_verilen_alan_adlari"] == ["btlym.xyz"] and k["sgb_kanit"][0]["sgb_id"] == 1
    assert "Ali" not in k["metin"] and "908 14 05" not in k["metin"] and set(k["maskeler"]) >= {"AD", "TEL"}


def test_geri_arama_yalnizca_oltalama_sinifinda(tmp_path):
    import pytest
    kaynak = tmp_path / "aday.jsonl"
    kaynak.write_text(json.dumps(_aday(None) | {"sinif": "mesru", "yontem": "geri_arama"}) + "\n")
    with pytest.raises(ValueError):
        ma.main(kaynak, tmp_path / "yok.sqlite", tmp_path / "m.jsonl", tmp_path / "yok.json")


def test_yeni_alan_eski_kayda_bos_eklenmez(tmp_path):
    hedef, kaynak = tmp_path / "m.jsonl", tmp_path / "aday.jsonl"
    kaynak.write_text(json.dumps(_aday("2026-05"), ensure_ascii=False) + "\n")
    ma.main(kaynak, tmp_path / "yok.sqlite", hedef, tmp_path / "yok.json")
    ma.main(kaynak, tmp_path / "yok.sqlite", hedef, tmp_path / "yok.json")
    (k,) = me.kayitlari_oku(hedef)
    assert "saldiri_yolu" not in k
