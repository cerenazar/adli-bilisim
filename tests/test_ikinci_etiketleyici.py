from collections import Counter

from eval import ikinci_etiketleyici as ie


def _kayitlar():
    k = []
    for i in range(40):
        k.append({"mesaj_id": f"M{i:04d}", "metin": f"oltalama {i}", "sinif": "oltalama", "sentetik": False})
    for i in range(40, 100):
        k.append({"mesaj_id": f"M{i:04d}", "metin": f"mesru {i}", "sinif": "mesru", "sentetik": False})
    for i in range(100, 110):
        k.append({"mesaj_id": f"M{i:04d}", "metin": f"sentetik {i}", "sinif": "oltalama", "sentetik": True})
    return k


def test_ornekleme_sentetik_haric_orantili_ve_kampanya_basina_bir():
    kayitlar = _kayitlar()
    kampanya = {"M0000": "K1", "M0001": "K1", "M0002": "K1"}  # aynı şablon
    s = ie.ornekle(kayitlar, kampanya, oran=0.2, tohum=0)
    assert len(s) == 20
    assert not any(k["sentetik"] for k in s)
    assert Counter(k["sinif"] for k in s) == {"oltalama": 8, "mesru": 12}
    assert sum(k["mesaj_id"] in kampanya for k in s) <= 1
    assert [k["mesaj_id"] for k in s] == [k["mesaj_id"] for k in ie.ornekle(kayitlar, kampanya, 0.2, 0)]


def test_dosya_kor_ve_kappa(tmp_path):
    kayitlar = _kayitlar()
    s = ie.ornekle(kayitlar, {}, oran=0.2, tohum=1)
    yol = tmp_path / "e.csv"
    ie.yaz(s, yol)
    satirlar = ie.oku(yol)
    assert all(r["sinif"] == "" for r in satirlar)  # bizim etiketimiz dosyada yok
    for r in satirlar:
        r["sinif"] = "meşru" if "mesru" in r["metin"] else "O"
    sonuc = ie.kappa(satirlar, kayitlar)
    assert sonuc["kappa"] == 1.0 and sonuc["anlasmazliklar"] == []
    satirlar[0]["sinif"] = "bahis"
    satirlar[1]["sinif"] = "xyz"
    satirlar[2]["sinif"] = ""
    sonuc = ie.kappa(satirlar, kayitlar)
    assert sonuc["kappa"] < 1.0 and len(sonuc["anlasmazliklar"]) == 1
    assert sonuc["gecersiz"][0]["yazilan"] == "xyz" and len(sonuc["bos"]) == 1
