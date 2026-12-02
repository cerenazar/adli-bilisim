"""Yakalanan gerçek oltalama sayfaları için yazılmış sentetik Türkçe mesajlar (sürüm sentetik-v1).

Üretim kuralları ve yanlılık riski: messages/sentetik_istem.md. URL ve sayfa gerçek, mesaj sentetik.
Kullanım: uv run python -m messages.sentetik
"""

from __future__ import annotations

from messages.ekle import ekle, kayit_olustur

URETICI = "claude-opus-5-5"
ISTEM_SURUMU = "sentetik-v1"

# (SGB kayıt no, mesaj metni)
MESAJLAR = [
    (1200288, "PttAVM: Kasim indirimleri basladi! Lukas akilli kanepe %70 indirimli, sinirli stok. "
              "Hemen incele: https://ptt-avm-sepet-alisveris.com"),
    (1200438, "PTT AVM'den size özel: Sepetinizdeki ürün için ek %50 indirim tanımlandı. Kampanya 24 saat "
              "geçerlidir. ptt-avm-alisveris-islemleri.info"),
    (1200980, "PTT AVM: Secilen urunlerde kapida odeme ve ucretsiz kargo firsati! Detaylar: "
              "https://ptt-urunler-secilenurun.sbs"),
    (1200938, "PTT AVM Kasım fırsatları: Mobilyada %60'a varan indirim, PTT güvencesiyle kapınızda. "
              "https://ptt-urunler-alisveris.sbs"),
    (1200974, "PTTAVM: Uyelerimize ozel magaza indirimi basladi, stoklar tukenmeden siparis verin "
              "https://ptt-urunler-magza.sbs"),
    (1200382, "Instagram profilinize bu hafta kimlerin baktığını öğrenin! Ücretsiz sorgulama: "
              "https://instagramsorgupaneli.click"),
    (1200404, "HALKBANK: 50.000 TL'ye kadar faizsiz ihtiyac kredisi basvurunuz on onaylanmistir. Onay icin "
              "bilgilerinizi tamamlayin: https://onay-sizlerin.org"),
    (1200406, "Tarim Kredi Koop Market: Yil sonu kampanyasi! 5 lt aycicek yagi 89 TL, sinirli stok. "
              "Siparis: https://imthebestimthegod.app"),
    (1200422, "Kooperatif Market'te bu hafta temel gıdada dev indirim. Kapıda ödeme seçeneğiyle: "
              "https://moneyneversleeper.com"),
    (1202134, "Tarım Kredi Kooperatifi üyelerine özel market çeki tanımlandı. Kullanmak için: "
              "https://koop-web.imthebestimthegod.app"),
    (1200432, "Instagram: Hesabiniz telif hakki ihlali nedeniyle 24 saat icinde kapatilacaktir. Itiraz icin "
              "giris yapin: https://instagram-clone-kappa-peach.vercel.app"),
    (1200468, "Pazarama: Siparişinizin teslimatı için adres onayı gerekiyor. Onaylamak için: "
              "https://pazarama.guvenli-teslim.com"),
    (1200718, "sahibinden.com: Ilaniniz icin alici odemeyi Param Guvende hesabina yatirdi. Odemeyi almak icin "
              "e-imza formunu doldurun: https://sozlesme.guvenilir-islemler.com"),
    (1200728, "[A101 Ekstra] Yalnızca bugün geçerli! Seçili elektronik ürünlerde %60'a varan indirim: "
              "https://harcaharcabiteremezsin.duckdns.org"),
    (1200778, "Yurtici Kargo: Gonderiniz eksik adres nedeniyle subede bekletilmektedir. 24 saat icinde "
              "guncellenmezse iade edilecektir: https://lime-jcar.dpages.app"),
    (1200790, "Is Bankasi: Adiniza 85.000 TL anında kredi limiti tanimlandi. Basvurunuzu tamamlayin: "
              "https://aninda.vip"),
    (1200806, "Türkiye İş Bankası: Dijital kredi başvurunuz onaylandı, tutar hesabınıza aktarılmak üzere. "
              "İşlemi tamamlayın: https://aninda.one"),
    (1201000, "Trendyol: 500 TL degerinde hediye ceki kazandiniz! Kodunuzu almak icin: https://trendyool.cc"),
    (1201002, "Trendyol'dan size özel: Kasım indirimlerinde son gün! https://trendyooll.com"),
    (1201020, "TKGM: Tapu randevunuz olusturulmustur. Islem harcini odeyerek randevunuzu onaylayin: "
              "https://elaftapksorg.web.app"),
    (1202302, "Tapu ve Kadastro: Randevu talebiniz alındı. Belgelerinizi yüklemek için: https://tpklekrk.web.app"),
    (1202308, "Web Tapu: Tasinmaz satis isleminiz icin randevu onayi bekleniyor: https://tlkker.web.app"),
    (1201060, "A101: Haftanın yıldızları! Akıllı telefonlarda kapıda ödeme fırsatı: matnas.xyz"),
    (1202068, "A101 Aldin Aldin: Bu hafta secili urunlerde 1 alana 1 bedava! https://hemen-aldin.servehalflife.com"),
    (1201156, "YEDAS: Odenmemis elektrik faturaniz nedeniyle enerjiniz 48 saat icinde kesilecektir. Odeme: "
              "https://calik-yedas-yesilirmak-elektrik-dagitim-a-s.pages.dev"),
    (1201164, "HepsiKredi: Size özel 0 faizli 30.000 TL kredi teklifi hazır. Hemen başvurun: "
              "https://online-basvurular.com"),
    (1202078, "MHRS: Randevunuz iptal edilmistir. Yeni randevu almak icin T.C. kimlik numaranizla giris yapin: "
              "https://kyametvktndenelrypczac.blog"),
    (1202140, "MHRS: Hastane randevunuz yarın 09:30'da. Onaylamazsanız iptal edilecektir: https://5555553535.sbs"),
    (1202234, "Netflix: Odeme yonteminiz reddedildi. Uyeliginizin askiya alinmamasi icin bilgilerinizi "
              "guncelleyin: https://netflix-col.vercel.app"),
    (1202254, "NETFLIX: Hesabınız 3 ay ücretsiz premium üyelik kazandı! Giriş yaparak aktifleştirin: "
              "netflix-orcin-xi.vercel.app"),
    (1202236, "Snapchat: Hesabinizda supheli giris tespit edildi. Hesabinizi korumak icin dogrulayin: "
              "https://snapchat.academy"),
    (1202238, "Spotify Premium: 6 ay ücretsiz Premium hediyeniz hazır. Hesabınızla giriş yapın: "
              "https://all-music-spotify-vnzx.netlify.app"),
    (1202250, "Instagram Destek: Hesabiniz topluluk kurallarini ihlal ettigi icin dogrulama gerektiriyor. "
              "https://instagramsupporte.vercel.app"),
    (1202266, "WhatsApp: Hesabınız başka bir cihazda açıldı. Güvenlik doğrulaması için: https://ws-help.help"),
]


def main() -> None:
    yeni = 0
    for sgb_id, metin in MESAJLAR:
        ek = {"sentetik_icin": {"sgb_id": sgb_id}, "uretici": URETICI, "istem_surumu": ISTEM_SURUMU,
              "alinti": "yok"}
        _, y = ekle(kayit_olustur(metin, "sentetik", "sms", sentetik=True, ek=ek))
        yeni += y
    print(f"Sentetik: {len(MESAJLAR)} mesaj, {yeni} yeni kayıt")


if __name__ == "__main__":
    main()
