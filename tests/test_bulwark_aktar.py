import json

from messages import bulwark_aktar as ba
from messages import ekle as me


def test_sinif_eslemesi():
    assert ba.sinif_esle({"label": "legitimate"}) == "mesru"
    assert ba.sinif_esle({"label": "spam"}) == "reklam"
    assert ba.sinif_esle({"label": "fraud", "category": "bahis"}) == "bahis"
    assert ba.sinif_esle({"label": "fraud", "category": "devlet"}) == "oltalama"


def test_yer_tutucu_numara_takma_ada_cevrilmez():
    metin = ba.yer_tutuculari_cevir("Sayin Ad Soyad, 0500 000 00 00 nolu hattiniz")
    assert metin == "Sayin <AD>, <TEL> nolu hattiniz"
    maskeli, turler = me.maskele(metin, anahtar=b"k")
    assert "TEL" not in turler and "<TEL:" not in maskeli


def test_aktarim_kaydi(tmp_path, monkeypatch):
    kaynak = tmp_path / "real_sms.jsonl"
    kaynak.write_text(json.dumps({"id": "b1", "text": "Kargonuz yolda, 89,90 TL https://krg.la/xxxx", "label": "legitimate",
                                  "category": "kargo", "channel": "sms", "sender": "KARGO", "sender_type": "alfanumerik",
                                  "date": "2026-09", "labeled_by": "insan", "eval_split": "test"}) + "\n")
    hedef = tmp_path / "m.jsonl"
    monkeypatch.setattr(ba, "ekle", lambda k: me.ekle(k, hedef))
    ba.main(kaynak)
    k = me.kayitlari_oku(hedef)[0]
    assert k["sinif"] == "mesru" and k["kaynak_turu"] == "bulwark" and k["toplama_ayi"] == "2026-09"
    assert "<TUTAR>" in k["metin"] and k["gonderen_takma_adi"] == "KARGO" and k["bulwark"]["labeled_by"] == "insan"
