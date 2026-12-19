import json

from eval import kampanya_gruplari as kg


def test_normallestirme_baglanti_ve_rakamlari_birlestirir():
    a = kg.normallestir("PTT: Gonderiniz 12345 bekliyor https://ptt-a.xyz/q")
    b = kg.normallestir("PTT: Gonderiniz 99 bekliyor https://baska.top/z")
    assert a == b


def test_yakin_kopyalar_ayni_grupta_farkli_metin_ayri():
    metinler = [
        "PTT: Gonderiniz adres eksikligi nedeniyle bekletilmektedir. https://a.xyz/1",
        "PTT: Gonderiniz adres eksikligi nedeniyle bekletilmektedir. https://b.top/2",
        "Garanti BBVA: Kartinizla 120 TL harcama yapilmistir.",
    ]
    g = kg.grupla(metinler, 0.8)
    assert g[0] == g[1] != g[2]


def test_main_sentetigi_disarida_birakir(tmp_path):
    yol = tmp_path / "m.jsonl"
    satirlar = [
        {"mesaj_id": "M1", "metin": "PTT: adres eksik https://a.xyz", "kaynak_turu": "sikayetvar"},
        {"mesaj_id": "M2", "metin": "PTT: adres eksik https://b.xyz", "kaynak_turu": "imc25"},
        {"mesaj_id": "M3", "metin": "PTT: adres eksik https://c.xyz", "kaynak_turu": "sentetik"},
    ]
    yol.write_text("".join(json.dumps(s) + "\n" for s in satirlar), encoding="utf-8")
    o = kg.main(0.8, yol, tmp_path / "o.json")
    assert o["mesaj"] == 2 and o["cok_uyeli_grup"] == 1 and o["kaynak_asan_grup"] == 1
    assert set(o["eslesme"]) == {"M1", "M2"}
