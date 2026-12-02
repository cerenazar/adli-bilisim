from eval.altyapi_ozeti import deneme_sonucu


def satir(**k):
    s = {"canli_mi": 0, "hata": None, "icerik_durumu": None, "http_durum": 200, "site_disi": 0}
    s.update(k)
    return s


SOCKS = "Page.goto: net::ERR_SOCKS_CONNECTION_FAILED at https://ornek.xyz/"


def test_tor_hatasi_turkiye_denemesiyle_ayrilir():
    # Alan adı hiç çözülmüyorsa kapanmıştır: altyapı hatası değil
    assert deneme_sonucu(satir(hata=SOCKS), {"hata": "gaierror: [Errno -2] Name or service not known"}) == "dns_yok"
    # Türkiye'den yalnızca ISS engel sayfası geliyorsa
    assert deneme_sonucu(satir(hata=SOCKS), {"hata": None, "engelli": True}) == "tr_engel"
    # Türkiye'den açılıyor ama Tor'dan açılmıyorsa: bizim tarafımız (altyapı kaynaklı)
    assert deneme_sonucu(satir(hata=SOCKS), {"hata": None, "engelli": False}) == "tor_erisemedi"
    # Türkiye erişim denemesi yoksa neden bilinmiyor
    assert deneme_sonucu(satir(hata=SOCKS), None) == "olculmedi"


def test_diger_sonuclar():
    assert deneme_sonucu(satir(canli_mi=1), None) == "canli"
    assert deneme_sonucu(satir(hata="Page.goto: net::ERR_TIMED_OUT at http://x/"), None) == "zaman_asimi"
    assert deneme_sonucu(satir(icerik_durumu="park"), None) == "park"
    assert deneme_sonucu(satir(http_durum=404), None) == "http_hata"
    assert deneme_sonucu(satir(http_durum=404, site_disi=1), None) == "http_hata"
    assert deneme_sonucu(satir(site_disi=1), None) == "gizleme"
