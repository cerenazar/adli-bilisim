import re

import pytest

from messages import ekle as me


def gecerli_tckn(ilk9: str) -> str:
    """Testler için algoritmayla üretilmiş (gerçek kişiye ait olmayan) geçerli numara."""
    d = [int(c) for c in ilk9]
    on = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    on_bir = (sum(d) + on) % 10
    return f"{ilk9}{on}{on_bir}"


def test_tckn_sagama():
    t = gecerli_tckn("100000001")
    assert me.tckn_gecerli(t)
    assert not me.tckn_gecerli(t[:-1] + str((int(t[-1]) + 1) % 10))
    assert not me.tckn_gecerli("01234567890")


ANAHTAR = b"test-anahtari-0123456789abcdef!!"


def test_maskeleme_turleri():
    t = gecerli_tckn("123456789")
    metin = (f"Sayın AHMET YILMAZ, {t} TC nolu borcunuz icin 0532 111 22 33 arayin. "
             "IBAN: TR12 0001 0002 0003 0004 0005 00 kart 4111 1111 1111 1111 mail a.b@ornek.com")
    maskeli, turler = me.maskele(metin, anahtar=ANAHTAR)
    assert turler == ["AD", "EPOSTA", "IBAN", "KART", "TCKN", "TEL"]
    for parca in (t, "0532", "AHMET", "TR12", "4111", "ornek.com"):
        assert parca not in maskeli
    assert maskeli.startswith("Sayın <AD> ")
    assert re.search(r"<TEL:[0-9a-f]{10}>", maskeli)


def test_telefon_takma_adi_bicimden_bagimsiz_ve_anahtara_bagli():
    adlar = {me.telefon_takma_adi(n, ANAHTAR) for n in ("+90 532 111 22 33", "0532 1112233", "5321112233")}
    assert len(adlar) == 1
    assert me.telefon_takma_adi("05321112233", ANAHTAR) != me.telefon_takma_adi("05321112234", ANAHTAR)
    assert me.telefon_takma_adi("05321112233", ANAHTAR) != me.telefon_takma_adi("05321112233", b"baska-anahtar")
    # aynı numara farklı mesajlarda aynı takma ada dönüşür (kampanya ilişkilendirme)
    a = me.maskele("Hemen 0532 111 22 33 arayin", anahtar=ANAHTAR)[0]
    b = me.maskele("WhatsApp: +905321112233", anahtar=ANAHTAR)[0]
    assert re.search(r"<TEL:\w+>", a).group(0) == re.search(r"<TEL:\w+>", b).group(0)


def test_gecersiz_on_bir_hane_ve_kurumsal_numara_maskelenmez():
    maskeli, turler = me.maskele("Referans 12345678901 degil, cagri merkezi 444 1 788, 0850 222 0 600")
    assert "TCKN" not in turler and "TEL" not in turler
    assert "444 1 788" in maskeli and "0850 222 0 600" in maskeli


def test_takip_numarasi_maskelenir_sozcuk_maskelenmez():
    maskeli, turler = me.maskele("Kargo takip no: 7301234567890 ile gonderiniz yolda. Siparis numaraniz TY-88812345")
    assert turler == ["TAKIP_NO"]
    assert "7301234567890" not in maskeli and "88812345" not in maskeli
    assert "Kargo takip no: <TAKIP_NO>" in maskeli
    # rakam içermeyen sözcük takip numarası sayılmaz
    assert me.maskele("Gonderi takip sayfasindan bakabilirsiniz")[1] == []


def test_tutar_yalnizca_mesru_mesajda_maskelenir():
    metin = "Siparisiniz 1.249,90 TL tutarinda onaylandi, iade 150 ₺"
    assert "1.249,90 TL" in me.maskele(metin)[0]  # oltalama: tutarı dolandırıcı yazar, analizde gerekli
    maskeli, turler = me.maskele(metin, mesru=True)
    assert turler == ["TUTAR"] and "1.249" not in maskeli and "150" not in maskeli


def test_sinif_ve_gonderen_takma_adi(tmp_path, monkeypatch):
    monkeypatch.setattr(me, "ANAHTAR", tmp_path / "gizli" / "anahtar")
    k = me.kayit_olustur("Kargonuz yola cikti, tutar 89,90 TL", "diger", sinif="mesru", gonderen_no="0532 111 22 33")
    assert k["sinif"] == "mesru" and "<TUTAR>" in k["metin"]
    assert re.fullmatch(r"[0-9a-f]{10}", k["gonderen_takma_adi"])
    assert (tmp_path / "gizli" / "anahtar").stat().st_mode & 0o777 == 0o600
    assert me.kayit_olustur("PTT: bekliyor", "diger", gonderen_no="PTT")["gonderen_takma_adi"] == "PTT"
    with pytest.raises(ValueError):
        me.kayit_olustur("metin", "diger", sinif="bilinmeyen")


def test_hitapta_kisi_adi_olmayan_sozcuk():
    maskeli, turler = me.maskele("Sayın Müşterimiz, gönderiniz bekliyor.")
    assert turler == [] and maskeli.startswith("Sayın Müşterimiz")


def test_kayit_tekillik_ve_oneri(tmp_path):
    yol = tmp_path / "m.jsonl"
    k1, yeni1 = me.ekle(me.kayit_olustur("PTT: Gonderiniz bekletiliyor hxxps://ptt-kargo[.]xyz/a", "sikayetvar",
                                         "sms", "2026-11"), yol)
    k2, yeni2 = me.ekle(me.kayit_olustur("PTT:  gonderiniz   bekletiliyor https://ptt-kargo.xyz/a", "sikayetvar",
                                         "sms", "2026-11"), yol)
    assert yeni1 and not yeni2 and k2["mesaj_id"] == k1["mesaj_id"] == "M0001"
    assert k1["urller"] == ["https://ptt-kargo.xyz/a"]
    assert k1["oneri"]["iddia_edilen_marka"] == "ptt" and k1["oneri"]["etiketleyen"] == "otomatik_oneri"


def test_kaynak_dosya_ozeti_ve_sentetik_kurali(tmp_path):
    f = tmp_path / "ekran.png"
    f.write_bytes(b"goruntu")
    k = me.kayit_olustur("e-Devlet: iadeniz var", "x_ekran", dosya=f)
    assert len(k["kaynak_dosya_sha256"]) == 64 and k["sentetik"] is False
    with pytest.raises(ValueError):
        me.kayit_olustur("metin", "sentetik", sentetik=False)
    with pytest.raises(ValueError):
        me.kayit_olustur("metin", "haber", sentetik=True)


def test_marka_ve_unvan_kisi_adi_sayilmaz_avukat_adi_maskelenir():
    assert me.maskele("Sn. Binance kullanicisi hesabiniz kilitlendi")[1] == []
    assert me.maskele("Sayin Aday basvurunuz onaylandi")[1] == []
    maskeli, turler = me.maskele("Icra islemleri baslatilacaktir. Av.LEVENT KOC")
    assert turler == ["AD"] and "LEVENT" not in maskeli


def test_mersis_numarasi_kart_sayilmaz_luhn_gecmeyen_de():
    assert me.maskele("Kampanya! Mersis: 0123456789012345 iptal icin RET yaz")[1] == []
    assert me.maskele("MN: 0859134191600001")[1] == []
    assert me.maskele("SMSRET / MS: 0859134191600001 / Bilgi")[1] == []
    assert me.maskele("iptal edebilirsin. Mrs: 0859134191600001")[1] == []
    assert me.maskele("numara 1234 5678 9012 3456")[1] == []  # Luhn sağlamasını geçmiyor
    assert me.maskele("kart 4111 1111 1111 1111 bloke")[1] == ["KART"]  # test kartı, Luhn geçerli
