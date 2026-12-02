from brands.logo_topla import adaylar

HTML = b"""<html><head><link rel="apple-touch-icon" href="/apple.png"></head><body>
<header><a href="/"><img src="/img/site-logo.svg" alt="Ana sayfa"></a></header>
<section class="sponsor">
  <a href="https://www.galatasaray.org"><img src="/assets/home/logo-gal.webp"></a>
  <img src="/assets/home/logo-fb.webp">
</section>
<footer><a href="https://instagram.com/marka"><img src="/i/instagram-logo.png" alt="Instagram"></a>
<img src="/i/paribu-logo-beyaz.png" alt=""></footer></body></html>"""


def test_yalnizca_sitenin_kendi_logosu_aday():
    liste, _, elenen = adaylar(HTML, "https://www.paribu.com/", ["paribu", "Paribu", "paribu"])
    adresler = [a for _, a in liste]
    assert "https://www.paribu.com/img/site-logo.svg" in adresler            # üst başlıkta, ana sayfaya bağlı
    assert "https://www.paribu.com/i/paribu-logo-beyaz.png" in adresler      # dosya adında marka adı
    assert "https://www.paribu.com/apple.png" in adresler
    elenen_adresler = [e["adres"] for e in elenen]
    for disari in ("logo-gal.webp", "logo-fb.webp", "instagram-logo.png"):    # kulüp ve sosyal medya logoları
        assert any(a.endswith(disari) for a in elenen_adresler)
        assert not any(a.endswith(disari) for a in adresler)


def test_yeniden_toplama_onceki_adaylari_silmez_ve_tekrar_eklemez(tmp_path, monkeypatch):
    """Commons/elle eklenmiş adaylar ve seçim kodları (SHA-256) yeniden toplamada korunmalı."""
    import hashlib
    import json

    from brands import logo_topla as lt

    monkeypatch.setattr(lt, "LOGOLAR", tmp_path)
    monkeypatch.setattr(lt.time, "sleep", lambda s: None)
    hedef = tmp_path / "ptt"
    hedef.mkdir()
    eski = b"<svg>commons</svg>"
    (hedef / "01_commons.svg").write_bytes(eski)
    (hedef / "kaynak.json").write_text(json.dumps({"marka": "ptt", "dosyalar": [
        {"dosya": "01_commons.svg", "tur": "commons_arama", "sha256": hashlib.sha256(eski).hexdigest()}],
        "hatalar": []}), encoding="utf-8")
    yeni = b"\x89PNG yeni logo"
    monkeypatch.setattr(lt, "getir", lambda adres, sinir=0: (200, adres, "image/png", yeni))
    rapor = {"marka": "ptt", "dosyalar": lt._mevcut(hedef), "hatalar": []}
    liste = [("tarayici_img_logo", "https://www.ptt.gov.tr/logo.png"),
             ("tarayici_favicon", "https://www.ptt.gov.tr/ayni.png")]  # aynı içerik: ikinci kez eklenmez
    lt._indir(liste, [], "https://www.ptt.gov.tr/", hedef, rapor)
    kayit = json.loads((hedef / "kaynak.json").read_text(encoding="utf-8"))
    assert [d["dosya"] for d in kayit["dosyalar"]] == ["01_commons.svg", "02_tarayici_img_logo.png"]
    assert (hedef / "01_commons.svg").read_bytes() == eski
