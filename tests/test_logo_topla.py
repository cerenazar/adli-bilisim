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
