from eval import kaynak_kestirmesi as kk


def _v(sinif, kaynak, ay="bilinmiyor"):
    return {"sinif": sinif, "kaynak": kaynak, "ay": ay, "toplama_ayi": ay}


def test_kaynak_sinifi_ele_veriyorsa_bire_yakin():
    veri = [_v("oltalama", "sikayetvar") for _ in range(20)] + [_v("mesru", "bulwark") for _ in range(20)]
    assert kk.dengeli_dogruluk(veri, ["kaynak"]) == 1.0


def test_kaynak_karisiksa_sansa_yakin():
    veri = [_v(s, k) for s in ("oltalama", "mesru") for k in ("a", "b") for _ in range(10)]
    assert kk.dengeli_dogruluk(veri, ["kaynak"]) <= 0.6


def test_mesaj_ayi_ve_sentetik():
    kayitlar = [{"kaynak_turu": "bulwark", "toplama_ayi": "2025-03", "sinif": "mesru"},
                {"kaynak_turu": "imc25", "toplama_ayi": "2026-12"},
                {"kaynak_turu": "sikayetvar", "gorulme_tarihi": "2025-08-06", "toplama_ayi": "2025-08"},
                {"kaynak_turu": "sentetik", "sentetik": True}]
    s = kk.satirlar(kayitlar)
    assert [v["ay"] for v in s] == ["2025-03", "bilinmiyor", "2025-08"]
    assert s[1]["sinif"] == "oltalama" and len(s) == 3


def test_bicim_ozellikleri():
    from eval.kaynak_kestirmesi import link_var, uzunluk_kovasi
    assert uzunluk_kovasi("a" * 59) == "<60" and uzunluk_kovasi("a" * 200) == ">=200"
    assert link_var({"urller": ["https://x.y"]}) == "evet"
    assert link_var({"urller": [], "link_var": True}) == "evet"
    assert link_var({"urller": []}) == "hayir"
