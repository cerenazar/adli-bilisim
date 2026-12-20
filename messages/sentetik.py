"""Yakalanan gerçek oltalama sayfaları için yazılmış sentetik Türkçe mesajlar (sürüm sentetik-v1).

Üretim kuralları ve yanlılık riski: messages/sentetik_istem.md. URL ve sayfa gerçek, mesaj sentetik.
Kullanım: uv run python -m messages.sentetik
"""

from __future__ import annotations

from messages.ekle import ekle, kayit_olustur, kayitlari_oku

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

# sentetik-v2 (20.12.2026): aynı kurallar (sentetik_istem.md). Ana üçlü sayısını 150'ye tamamlamak için, henüz
# kullanılmamış ve markası açık canlı sayfalardan 19 markaya yayılmış 25 sayfa. Seçim dışı bırakılanlar istem
# belgesinde.
MESAJLAR_V2 = [
    (1200712, "FILE Market: Yilbasi alisverisinizde kapida odeme yok, kartla odemede ek %20 indirim! "
              "Siparis: https://xn--marketspar-3ubda75d.site"),
    (1203666, "TÜVTÜRK: Aracınızın muayene süresi doluyor. Gecikme cezası uygulanmadan randevunuzu oluşturun: "
              "https://aracmuayenen.space"),
    (1204212, "Arac muayene randevunuz onaylanmadi. Online on basvuru ucretini odeyerek yerinizi ayirtin. "
              "TUVTURK https://aracmuayenenburada.sbs"),
    (1203038, "A101 Haftanin Yildizlari: Secili urunlerde stoklarla sinirli %50 indirim, sadece online! "
              "https://11111000000111111.gotdns.ch"),
    (1203260, "MobilDeniz: Hesabiniza yeni yil kampanyasi kapsaminda 2.500 TL bonus tanimlanmistir. Aktif etmek "
              "icin giris yapin: https://yeniiyilkmnpyabasvr1245.online"),
    (1203880, "Hazine ve Maliye Bakanlığı: Adınıza iade edilecek vergi tutarı tespit edilmiştir. Başvuru son günü "
              "yarın: https://trmahkemeadliye.org"),
    (1204196, "MHRS: Muayene randevunuzun kesinlesmesi icin hizmet bedelinin odenmesi gerekmektedir, aksi halde "
              "randevu iptal edilir. https://bnbtrdnyabrdaym.online"),
    (1213950, "Hastane randevunuz sistem hatası nedeniyle askıya alındı. e-Devlet bilgilerinizle MHRS'ye giriş "
              "yaparak onaylayın: https://hadibirazzsngrlmnnrr.rest"),
    (1203754, "CEPTETEB: Aralik ayina ozel kampanyaya katilim hakkiniz dolmak uzere. Hemen giris yapin: "
              "https://aralkayiikmpnyabsvr1245.online"),
    (1203536, "Garanti BBVA Mobil: Uygulamaniz guncel degil, hesabiniz gecici olarak kisitlandi. Guncelleme: "
              "https://melvani.sbs"),
    (1203578, "Kimlik numaranıza 75.000 TL anında kredi onayı çıktı! Başvurunuzu bugün tamamlayın. İş Bankası "
              "https://tradnloan.top"),
    (1210380, "IS BANKASI: Internet subenize farkli bir cihazdan giris denemesi yapildi. Siz degilseniz "
              "dogrulayin: https://msaksapakmsla-samksaapsas.sbs"),
    (1202962, "sahibinden.com: Aracınız için alıcı ödemeyi Güvenli Ödeme hesabına yatırdı. Tutarı almak için "
              "bilgilerinizi onaylayın: https://s-guvenlikaskosigortaodemenoktalarin.duckdns.org"),
    (1210218, "Koop Market eylul kampanyasi: Un, seker, yag paketi 199 TL! Sinirli stok: https://eylul-burada.com.tr"),
    (1210678, "Akbank: Kredi kartı limitiniz 40.000 TL artırılmak üzere onaylandı. Onaylamak için: "
              "https://dataroid.auth-service.info"),
    (1212862, "AKBANK: 0 faizli ihtiyac kredisi basvurunuz on onay aldi, son adim icin tiklayin "
              "https://firsatsa0sahdhahsda.click"),
    (1204782, "Ziraat Bankası: Hesabınızda şüpheli işlem tespit edildi, güvenliğiniz için internet şubenize giriş "
              "yapıp doğrulayın: https://ziraatbank.netlify.app"),
    (1203664, "KGM: Odenmemis kopru ve otoyol gecis ucretiniz bulunmaktadir. Cezali duruma dusmemek icin: "
              "https://gecssetketyukbayniz.web.app"),
    (1146188, "HGS bakiyeniz yetersiz, son geçişiniz ihlalli sayıldı. Bakiye yükleyerek cezadan kurtulun: "
              "https://ptthizligecisbakiyenileme.web.app"),
    (1210876, "Tapu ve Kadastro: Tapu randevunuz oluşturuldu, harç ödemesi yapılmazsa iptal edilecektir. "
              "https://taputoplama.duckdns.org"),
    (1214138, "BIM Aktuel: Bu cuma gelecek urunler online'da simdiden satista! https://bimaktuel.cfd"),
    (1205204, "Yapi Kredi: Hesap guvenliginiz icin sifrenizi 24 saat icinde yenilemeniz gerekmektedir. "
              "https://61726172615.servebeer.com"),
    (1205980, "Halkbank: Esnaf destek kredisi başvurunuz ön değerlendirmeden geçti. Formu doldurarak "
              "tamamlayın: https://onaylarbasvurular.xyz"),
    (1211318, "Instagram: Hesabiniz mavi tik icin uygun bulundu. Basvuruyu tamamlamak icin giris yapin: "
              "https://1nstagram.vercel.app"),
    (1205120, "TOKİ sosyal konut kurası için ön başvurular başladı. Şartları ve başvuru formu: "
              "https://toplukonuttbilgial.site"),
]


def main() -> None:
    yeni = 0
    toplam = [(s, m, ISTEM_SURUMU) for s, m in MESAJLAR] + [(s, m, "sentetik-v2") for s, m in MESAJLAR_V2]
    # Aynı sayfa için sentetik kayıt zaten varsa atla: maskeleme kuralı değiştiğinde (ör. 5555553535.sbs alan adı
    # telefon sanılıp maskelendi) yeniden çalıştırma aynı mesajı yeni metin özetiyle ikinci kez eklemesin.
    var = {k["sentetik_icin"]["sgb_id"] for k in kayitlari_oku() if k.get("sentetik_icin")}
    for sgb_id, metin, surum in toplam:
        if sgb_id in var:
            continue
        ek = {"sentetik_icin": {"sgb_id": sgb_id}, "uretici": URETICI, "istem_surumu": surum,
              "alinti": "yok"}
        _, y = ekle(kayit_olustur(metin, "sentetik", "sms", sentetik=True, ek=ek))
        yeni += y
    print(f"Sentetik: {len(toplam)} mesaj, {yeni} yeni kayıt")


if __name__ == "__main__":
    main()
