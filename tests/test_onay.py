import json

import pytest

from dataset import olustur as o
from dataset import onay


def _uclu(mid, yid, marka, kaynak="sayfa_modulu", duzey="C", phishing=True, iddia="ptt"):
    return {"match_level": duzey, "synthetic": False,
            "message": {"mesaj_id": mid, "text": "PTT: adres eksik", "claimed_brand": iddia,
                        "claimed_brand_kaynagi": "metin_modulu", "theme": "kargo", "source_type": "sikayetvar"},
            "url": {"value": "x.sbs", "kaynak": "sayfa_kaydi", "host": "x.sbs"},
            "page": {"yakalama_id": yid, "is_live": True, "screenshot": f"data/pages/{yid}/shot.png",
                     "page_brand": marka, "page_brand_kaynagi": kaynak, "istenen_veriler": ["sifre"], "baslik": "B"},
            "analiz": {"sayfa": {"sayfa_markasi": marka}},
            "labels": {"is_phishing": phishing}}


@pytest.fixture
def dosyalar(tmp_path):
    u = tmp_path / "u.jsonl"
    # iki mesaj aynı sayfayı paylaşıyor: sayfa kuyrukta bir kez görünmeli
    u.write_text("".join(json.dumps(x) + "\n" for x in
                         [_uclu("M1", "PG-1", "ptt"), _uclu("M2", "PG-1", "ptt"), _uclu("M3", "PG-2", None)]))
    return {"uclu_dosyalari": [u], "taslak": tmp_path / "t.jsonl", "sayfa_karar": tmp_path / "s.jsonl",
            "mesaj_karar": tmp_path / "m.jsonl", "mesaj_dosyasi": tmp_path / "yok.jsonl",
            "ajan_dosyasi": tmp_path / "a.jsonl"}


def test_kuyruk_tekil_parcalar_ve_oneri(dosyalar):
    q = onay.kuyruk(**dosyalar)
    assert [s["id"] for s in q["sayfalar"]] == ["PG-1", "PG-2"]
    assert [m["id"] for m in q["mesajlar"]] == ["M1", "M2", "M3"]
    assert q["sayfalar"][1]["oneri"]["page_brand"] == "yok"          # markasız sayfa
    assert q["mesajlar"][0]["oneri"] == {"sinif": "oltalama", "iddia_edilen_marka": "ptt",
                                         "kaynak": "metin_modulu", "tema": "kargo"}


def test_ajan_incelemesi_ipucu_olarak_eklenir_itirazlar_once_gelir_insan_sayilmaz(dosyalar):
    satirlar = [{"mesaj_id": "M1", "durum": "katiliyor", "degisiklik": {}, "guven": None, "etiketleyen": "ajan_inceleme"},
                {"mesaj_id": "M3", "durum": "itiraz", "degisiklik": {"tema": "hgs"}, "guven": "yuksek",
                 "etiketleyen": "ajan_inceleme"},
                {"mesaj_id": "M2", "durum": "emin_degilim", "degisiklik": {}, "guven": "dusuk",
                 "etiketleyen": "ajan_inceleme"}]
    dosyalar["ajan_dosyasi"].write_text("".join(json.dumps(s) + "\n" for s in satirlar))
    q = onay.kuyruk(**dosyalar)
    assert [m["id"] for m in q["mesajlar"]] == ["M2", "M3", "M1"]   # emin değil > itiraz > katılıyor
    m3 = next(m for m in q["mesajlar"] if m["id"] == "M3")
    assert m3["ajan"]["degisiklik"] == {"tema": "hgs"}
    assert m3["karar"] is None and m3["oneri"]["tema"] == "kargo"   # ajan önerisi kararı ve öneriyi değiştirmez
    assert onay.ozet(q)["mesaj"]["onaylanan"] == 0


def test_karar_dogrulama_ve_son_karar_gecerli(dosyalar):
    q = onay.kuyruk(**dosyalar)
    k = onay.karar_dogrula({"tur": "mesaj", "id": "M1", "sinif": "oltalama", "iddia_edilen_marka": "yurtici",
                            "tema": "kargo"}, q)
    assert k["etiketleyen"] == "insan" and k["degisti"] == {"sinif": False, "iddia_edilen_marka": True, "tema": False}
    onay.karar_yaz(k, dosyalar["mesaj_karar"])
    k2 = onay.karar_dogrula({"tur": "mesaj", "id": "M1", "sinif": "oltalama", "iddia_edilen_marka": "ptt",
                             "tema": "kargo"}, q)
    onay.karar_yaz(k2, dosyalar["mesaj_karar"])
    q = onay.kuyruk(**dosyalar)
    m1 = q["mesajlar"][0]
    assert m1["karar"]["iddia_edilen_marka"] == "ptt"                 # son karar
    assert onay.ozet(q)["mesaj"]["onaylanan"] == 1
    assert o.mesaj_onaylari(dosyalar["mesaj_karar"])["M1"]["iddia_edilen_marka"] == "ptt"


@pytest.mark.parametrize("karar", [
    {"tur": "mesaj", "id": "M9", "sinif": "oltalama", "iddia_edilen_marka": "ptt", "tema": "kargo"},   # bilinmeyen
    {"tur": "mesaj", "id": "M1", "sinif": "spam", "iddia_edilen_marka": "ptt", "tema": "kargo"},
    {"tur": "mesaj", "id": "M1", "sinif": "oltalama", "iddia_edilen_marka": "uydurma", "tema": "kargo"},
    {"tur": "mesaj", "id": "M1", "sinif": "oltalama", "iddia_edilen_marka": "ptt", "tema": "uzay"},
    {"tur": "sayfa", "id": "PG-1", "page_brand": "ptt", "istenen_veriler": ["ruh"]},
    {"tur": "sayfa", "id": "PG-1", "page_brand": "diger:", "istenen_veriler": []},
    {"tur": "dosya", "id": "../../etc/passwd"},
])
def test_gecersiz_karar_reddedilir(dosyalar, karar):
    with pytest.raises(onay.KararHatasi):
        onay.karar_dogrula(karar, onay.kuyruk(**dosyalar))


def test_sayfa_karari_ekran_goruntusuyle_saklanir_ve_ucluden_dusse_de_kuyrukta_kalir(dosyalar):
    q = onay.kuyruk(**dosyalar)
    k = onay.karar_dogrula({"tur": "sayfa", "id": "PG-2", "page_brand": "diger:papara",
                            "istenen_veriler": ["sifre", "telefon"]}, q)
    assert k["screenshot"].endswith("PG-2/shot.png") and k["degisti"]["page_brand"]
    onay.karar_yaz(k, dosyalar["sayfa_karar"])
    # PG-2 artık hiçbir üçlüde yok (ör. marka değişince eşleşme başka sayfaya kaydı)
    dosyalar["uclu_dosyalari"][0].write_text(json.dumps(_uclu("M1", "PG-1", "ptt")) + "\n")
    q = onay.kuyruk(**dosyalar)
    pg2 = next(s for s in q["sayfalar"] if s["id"] == "PG-2")
    assert pg2.get("uclude_yok") and pg2["karar"]["page_brand"] == "diger:papara"


def test_olustur_insan_etiketini_kullanir():
    m = {"mesaj_id": "M1", "metin": "Kargonuz bekliyor", "sinif": "oltalama", "oneri": {"tema": "kargo",
         "iddia_edilen_marka": "ptt"}}
    onayli = o.insan_etiketi_uygula([m], {"M1": {"mesaj_id": "M1", "sinif": "reklam", "iddia_edilen_marka": "yok",
                                                 "tema": "diger"}})[0]
    assert m["sinif"] == "oltalama"                                    # özgün kayıt değişmez
    assert onayli["sinif"] == "reklam"
    assert o.iddia_edilen_marka(onayli) == (None, "insan")
    assert o.mesaj_temasi(onayli) == ("diger", "insan")
    assert o.onay_alani(True) == {"etiketleyen": "insan", "insan_onayi": True}
    assert o.onay_alani(False)["insan_onayi"] is False
