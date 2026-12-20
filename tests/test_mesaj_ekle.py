import json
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


def test_numarasi_once_gelen_takip_numarasi_maskelenir():
    maskeli, turler = me.maskele("907962092275 numaralı kargonuz gönderici müşterimizden teslim alınmıştır")
    assert "907962092275" not in maskeli and maskeli.startswith("<TAKIP_NO> numaralı kargonuz") and turler == ["TAKIP_NO"]
    assert "<TAKIP_NO> takip numaralı" in me.maskele("113361092409 takip numaralı gönderiniz yolda")[0]
    # tutar ya da sıradan sayı maskelenmez
    assert me.maskele("2 numaralı peron")[1] == []


def test_sifirlanmis_yer_tutucu_yeniden_maskelenmez():
    assert me.maskele("00000000000000 takip numarali kargonuz teslim edilmistir")[1] == []


def test_nolu_takip_numarasi_maskelenir():
    maskeli = me.maskele("6443 kodu ile temassız teslim alabilirsiniz, 6501262594721 no'lu kargonuz yolda")[0]
    assert "6501262594721" not in maskeli and "<TAKIP_NO> no'lu kargonuz" in maskeli


def test_kucuk_harfli_tl_tutari_mesru_mesajda_maskelenir():
    metin, turler = me.maskele("kartınızla 279,99 tl tutarında harcama yaptınız. 50 Tl iade", mesru=True)
    assert "279,99" not in metin and "50 Tl" not in metin
    assert metin.count("<TUTAR>") == 2 and "TUTAR" in turler


def test_bulwark_etiket_duzeltmesi_uygulanir():
    from messages.bulwark_aktar import sinif_esle
    assert sinif_esle({"id": "r-0f37796412", "label": "fraud", "category": "devlet"}) == "bahis"
    assert sinif_esle({"id": "baska", "label": "fraud", "category": "devlet"}) == "oltalama"


def test_ruhsat_sahibi_hitabi_ad_sayilmaz():
    metin, turler = me.maskele("Sayın Ruhsat Sahibi, 2521 Sayılı Kanun gereği", mesru=True)
    assert "<AD>" not in metin and "AD" not in turler


def test_sabit_hat_takma_ada_cevrilir_kurumsal_numara_kalir():
    maskeli, turler = me.maskele("Mağduriyet yaşamamak adına arayın: 0212 908 14 05, çağrı merkezi 444 0 333",
                                 anahtar=b"test-anahtari")
    assert "TEL" in turler and "908 14 05" not in maskeli and "444 0 333" in maskeli
    # başında 0 ya da +90 olmayan on hane sabit hat sayılmaz (takip/sipariş numarası olabilir)
    assert "TEL" not in me.maskele("Referans 2129081405", anahtar=b"test-anahtari")[1]


def _yaz(yol, kayitlar):
    import json
    yol.write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kayitlar), encoding="utf-8")


def test_ayni_gozlem_url_ya_da_adressiz_elle_kayit(tmp_path):
    yol = tmp_path / "m.jsonl"
    _yaz(yol, [{"mesaj_id": "M0001", "metin": "sayın müşterimiz, paketiniz bekliyor.", "kaynak_turu": "forum",
                "metin_ozeti": "x"}])
    yeni = {"metin": "sayın müşterimiz, paketiniz bekliyor <URL>", "kaynak_turu": "forum",
            "kaynak_url": "https://eksi.test/1", "metin_ozeti": "y"}
    k, eklendi = me.ekle(dict(yeni), yol)
    assert not eklendi and k["mesaj_id"] == "M0001"
    # başka kaynak türünden gelen aynı metin ayrı gözlemdir
    _, eklendi = me.ekle(dict(yeni, kaynak_turu="sikayetvar", kaynak_url="https://sv.test/2"), yol)
    assert eklendi
    # kaynak adresi olmayan toplu aktarım (Bulwark, IMC25) gevşek kurala girmez
    _, eklendi = me.ekle({"metin": "sayın müşterimiz paketiniz bekliyor", "kaynak_turu": "forum",
                          "metin_ozeti": "z"}, yol)
    assert eklendi


def test_birlestir_kimlik_bosluk_birakir_ve_yeniden_aktarimi_tanir(tmp_path):
    yol = tmp_path / "m.jsonl"
    _yaz(yol, [{"mesaj_id": "M0001", "metin": "teslimat durdurulmuştur. link: <URL>", "kaynak_turu": "forum",
                "metin_ozeti": "a"},
               {"mesaj_id": "M0002", "metin": "başka", "kaynak_turu": "forum", "metin_ozeti": "b"},
               {"mesaj_id": "M0003", "metin": "durdurulmuştur <URL>", "kaynak_turu": "forum",
                "kaynak_url": "https://eksi.test/9", "metin_ozeti": "c"}])
    hedef = me.birlestir("M0001", ["M0003"], yol)
    kayitlar = me.kayitlari_oku(yol)
    assert [k["mesaj_id"] for k in kayitlar] == ["M0001", "M0002"]
    assert hedef["birlestirilen"][0]["mesaj_id"] == "M0003"
    # aynı adresten aynı metin tekrar gelirse birleştirilen kayıt sayesinde tanınır
    k, eklendi = me.ekle({"metin": "durdurulmuştur. <URL>", "kaynak_turu": "forum",
                          "kaynak_url": "https://eksi.test/9", "metin_ozeti": "d"}, yol)
    assert not eklendi and k["mesaj_id"] == "M0001"
    # silinen kimlik yeniden verilmez
    k, eklendi = me.ekle({"metin": "yepyeni", "kaynak_turu": "forum", "metin_ozeti": "e"}, yol)
    assert eklendi and k["mesaj_id"] == "M0004"
    with pytest.raises(ValueError):
        me.birlestir("M0001", ["M0001"], yol)


def test_onerileri_yenile_yalnizca_oneriyi_gunceller(tmp_path):
    yol = tmp_path / "m.jsonl"
    k = {"mesaj_id": "M0001", **me.kayit_olustur("Adınıza ait ödenmemiş Karayolları geçiş borcu var <URL>", "forum")}
    k["oneri"]["iddia_edilen_marka"] = None  # eski marka tabanıyla hesaplanmış gibi
    k["sinif"] = "oltalama"
    yol.write_text(json.dumps(k, ensure_ascii=False) + "\n", encoding="utf-8")
    degisen = me.onerileri_yenile(yol)
    assert [d[0] for d in degisen] == ["M0001"]
    yeni = me.kayitlari_oku(yol)[0]
    assert yeni["oneri"]["iddia_edilen_marka"] == "kgm"
    assert {a: v for a, v in yeni.items() if a != "oneri"} == {a: v for a, v in k.items() if a != "oneri"}
    assert me.onerileri_yenile(yol) == []  # ikinci çalıştırma değiştirmez
