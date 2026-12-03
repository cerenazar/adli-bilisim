import json

import pytest

from brands import onay_listesi_uret as olu
from brands import wikidata_capraz as wc
from dataset.olustur import etiket_markasi


@pytest.fixture
def klasor(tmp_path, monkeypatch):
    (tmp_path / "dogrulama").mkdir()
    (tmp_path / "dogrulama" / "2026-12-02.json").write_text(json.dumps({
        "kontrol_utc": "2026-12-02T12:00:00Z",
        "sonuclar": [
            {"marka": "ptt", "alan_adi": "ptt.gov.tr", "http_durum": 200, "son_url": "https://www.ptt.gov.tr/",
             "baslik": "PTT", "baslikta_marka_var": True},
            {"marka": "a101", "alan_adi": "a101.com.tr", "http_durum": 403, "son_url": "https://a101.com.tr/",
             "baslik": "Just a moment...", "baslikta_marka_var": False},
        ]}), encoding="utf-8")
    (tmp_path / "dogrulama" / "wikidata_2026-12-02.json").write_text(json.dumps({
        "kontrol_utc": "2026-12-02T13:00:00Z",
        "alanlar": {"a101.com.tr": {"marka": "a101", "ogeler": [{"qid": "Q6034496", "etiket": "A101"}], "hata": None}}}),
        encoding="utf-8")
    monkeypatch.setattr(olu, "KLASOR", tmp_path)
    monkeypatch.setattr(olu, "LISTE", tmp_path / "onay_listesi.md")
    return tmp_path


def test_onay_listesi_iki_kaynagi_yazar_ve_isaretleri_korur(klasor):
    olu.main()
    metin = (klasor / "onay_listesi.md").read_text(encoding="utf-8")
    assert "A101 (Q6034496)" in metin                     # Wikidata sütunu
    assert "## 1. Otomatik kontrolden geçemeyenler (1)" in metin
    # Ceren a101'i onaylayıp not yazıyor; liste yeniden üretilince işaret ve not kalmalı
    metin = metin.replace("| [ ] | a101 | a101.com.tr |", "| [x] | a101 | a101.com.tr |")
    metin = metin.replace("A101 (Q6034496) |  |", "A101 (Q6034496) | tarayıcıda baktım |")
    (klasor / "onay_listesi.md").write_text(metin, encoding="utf-8")
    olu.main()
    yeni = (klasor / "onay_listesi.md").read_text(encoding="utf-8")
    assert "| [x] | a101 | a101.com.tr |" in yeni and "tarayıcıda baktım" in yeni
    assert "Şu an onaylı: 1/2" in yeni


def test_wikidata_ag_kopunca_onceki_sonuc_korunur(tmp_path, monkeypatch):
    monkeypatch.setattr(wc, "KLASOR", tmp_path)
    (tmp_path / "dogrulama").mkdir()
    (tmp_path / "markalar.yaml").write_text(
        "markalar:\n  - {id: ptt, ad: PTT, tema: kargo, resmi_alan_adlari: [ptt.gov.tr], anahtar_sozcukler: [ptt]}\n",
        encoding="utf-8")
    monkeypatch.setattr(wc.time, "sleep", lambda s: None)
    monkeypatch.setattr(wc, "sorgula", lambda alan: [{"qid": "Q3079259", "etiket": "PTT"}])
    wc.main()

    def kopuk(alan):
        raise OSError("nodename nor servname provided")
    monkeypatch.setattr(wc, "sorgula", kopuk)
    wc.main()
    sonuc = json.loads(next((tmp_path / "dogrulama").glob("wikidata_*.json")).read_text(encoding="utf-8"))
    assert sonuc["alanlar"]["ptt.gov.tr"]["ogeler"] == [{"qid": "Q3079259", "etiket": "PTT"}]


def test_diger_etiketi_sonradan_eklenen_kuruma_baglanir():
    taban = {"ptt", "file", "tuvturk"}
    assert etiket_markasi("diger:file_market", taban) == ("file", True)
    assert etiket_markasi("diger:tuvturk", taban) == ("tuvturk", True)
    assert etiket_markasi("diger:koc_rent", taban) == ("koc_rent", False)
    assert etiket_markasi("yok", taban) == (None, True)
    assert etiket_markasi("ptt", taban) == ("ptt", True)


def test_tarayici_dogrulama_son_adresin_kurumda_kaldigini_denetler():
    from brands.tarayici_dogrula import degerlendir
    marka = {"id": "hgs", "ad": "HGS", "anahtar_sozcukler": ["hgs"], "resmi_alan_adlari": ["hgs.ptt.gov.tr"]}
    s = degerlendir({"baslik": "HGS - Hızlı Geçiş", "son_url": "https://hgs.ptt.gov.tr/hgs.jsf"}, dict(marka))
    assert s["baslikta_marka_var"] and s["son_adres_kurumda"]
    # Aynı kayıtlı alan (ptt.gov.tr) kurum içi sayılır; başka bir siteye yönlenme sayılmaz
    assert degerlendir({"baslik": "PTT", "son_url": "https://www.ptt.gov.tr/"}, dict(marka))["son_adres_kurumda"]
    s = degerlendir({"baslik": "HGS Ödeme", "son_url": "https://hgs-odeme.xyz/"}, dict(marka))
    assert s["baslikta_marka_var"] and not s["son_adres_kurumda"]
    assert not degerlendir({"hata": "Error: ERR_HTTP2_PROTOCOL_ERROR"}, dict(marka))["son_adres_kurumda"]
