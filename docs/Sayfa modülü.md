# Sayfa modülü: sayfa hangi markayı taklit ediyor, ne istiyor?

Kod: `analyzers/sayfa.py` · Testler: `tests/test_sayfa.py` · Ölçüm: `eval/sayfa_olcum.py`

Girdi, izole tarayıcının kaydettiği klasör (`info.json`, `html.txt` = tarayıcının oluşturduğu son DOM). HTML
yalnızca **ayrıştırılır** (BeautifulSoup); betik çalıştırılmaz, bağlantı açılmaz, form doldurulmaz.

## Ne yapıyor?

| Çıktı | Örnek | Ne işe yarar |
|---|---|---|
| `sayfa_markasi` + `kanitlar` | `mhrs` ← başlık "MHRS \| Randevu Al" (3), görünür metinde 6 kez (3) | Çelişki skorunun "sayfa kimi taklit ediyor" girdisi |
| `istenen_veriler` | `sifre`, `tckn`, `kart`, `cvv`, `sms_kodu`… | Rapordaki "sayfa şunları istiyor" |
| `has_login_form` | şifre isteniyorsa true | Üçlü kaydındaki alan |
| `icerik_durumu` | `park`, `bos`, `engel` | İçeriksiz sayfa canlı sayılmaz |
| `bulgular` | Telegram botu, sağ tık/F12 engeli, formun başka siteye gitmesi, gerçek siteden görsel çekme | Adli rapordaki teknik bulgular |
| `dil`, `tema` | `tr`, `kargo` | Mesaj teması ile tutarlılık |

## Adımlar
1. **İçerik durumu.** DOM 600 bayttan küçükse boş; başlıkta Plesk, "Index of /", "Domain for sale" varsa park;
   "Just a moment", "Bir dakika lütfen" varsa engel (bot denetimi).
2. **Marka puanı.** Marka sözcükleri sayfanın neresinde geçiyor?

   | Yer | Puan | Neden |
   |---|---|---|
   | `<title>` | 3 | Kit yazarı sekmede markayı göstermek ister |
   | Görsel adı / alt metni / favicon (`/img/ptt-logo.svg`) | 2 | Logo dosyaları çoğunlukla marka adını taşır |
   | Meta (`og:site_name`, description…) | 2 | |
   | Markanın **resmî alanından** yüklenen kaynak (`cdn2.a101.com.tr`) | 3 | Kitler görselleri gerçek siteden çeker |
   | Resmî alana bağlantı | 2 | |
   | Görünür metin | 1 / 2 / 3 (1, 2-4, 5+ geçiş) | Metin tek başına ancak marka sık geçiyorsa yeter |

   En az **3 puan** alan en yüksek marka sayfanın markasıdır. İki kural yanlış alarmı önler:
   - **Sosyal platformlar** (WhatsApp, Instagram, Snapchat): neredeyse her sitenin altbilgisinde paylaşım düğmesi
     var. Bunlarda görsel/bağlantı sayılmaz, metin en çok 2 puan verir; iddia için başlık gerekir. Bu kural
     olmadan 113 markasız sayfanın 15'inde "WhatsApp" iddiası çıkıyordu (araç kiralama siteleri WhatsApp'tan
     rezervasyon alıyor).
   - Aynı metin konumu iki kalıba uyuyorsa ("whatsapp" ve "whats app") bir kez sayılır.
3. **Formun istediği veriler.** Her `input/select/textarea` için type, name, id, placeholder, autocomplete,
   aria-label ve bağlı `<label>` metni birleştirilir, desenlerle eşlenir (ör. `cvv|cvc|güvenlik kodu`).
   Gizli alanlar ve **arama kutuları** atlanır ("Modül ara (tc, gsm, iban…)" yer tutucusu veri talebi değil).
4. **Bulgular.**
   - `hassas_veri_talebi` (şifre, TCKN, kart, CVV, SMS kodu, IBAN, son kullanma)
   - `telegram_bot`: sayfa verileri `api.telegram.org/bot…` adresine gönderiyor. Bot anahtarı raporda
     maskelenir; yalnızca ilk 4 karakter yazılır.
   - `form_dis_hedef`: form başka bir siteye gönderiliyor
   - `analiz_engeli`: sağ tık ya da F12 engelleniyor
   - `resmi_kaynak_kullanimi`: gerçek markanın sitesinden görsel çekiliyor

## Ölçüm (02.12.2026): taslak etiketlerle uyum
Referans `data/etiketler/sayfa_taslak.jsonl`: bir ajanın ekran görüntüsü + HTML'e bakarak yazdığı **134 taslak
etiket**. İnsan gözden geçirmesi yapılmadı; kurallar da bu sayfalara bakılarak düzeltildi. Bu yüzden aşağıdakiler
**geliştirme kümesinde uyum**dur, bağımsız test değil. Bağımsız test için etiketten sonra yakalanan sayfalar
ayrıca etiketlenmeli.

| Ölçüt | Sonuç |
|---|---|
| Sayfa markası (marka tabanındaki 21 sayfa) | kesinlik 1,00 · duyarlılık 0,95 (20/21) |
| Markasız 113 sayfada yanlış marka iddiası | 2 |
| Giriş formu | kesinlik 0,96 · duyarlılık 1,00 |
| İçeriksiz sayfa (park/boş/engel) | kesinlik 1,00 · duyarlılık 0,97 |
| İstenen veriler | tümünde kesinlik 1,00; duyarlılık 0,67-1,00 (örnek sayısı küçük) |

Kalan uyuşmazlıklar:
- Trendyol "Home": HTML'de markaya dair hiçbir metin yok; logo yalnızca görselde. **Ekran görüntüsünden logo
  tanıma gerektiren tek örnek.**
- "HepsiKredi" sayfası: tabanda `hepsikredi` Hepsiburada'nın sözcüğü; taslak etiket "marka yok" diyor. İnsan karar
  vermeli.
- Short.gy kısaltıcı sayfası: entegrasyon logoları (amazon.png) yüzünden Amazon.

## İlk çelişki gözlemi (canlı 104 sayfa, URL modülüyle birlikte)

| Durum | Sayfa | Örnek |
|---|---|---|
| Sayfa marka taklit ediyor, URL'de marka yok | 20 | `5555553535.sbs` → MHRS randevu sayfası; `aninda.one` → İş Bankası adına kredi formu |
| URL ve sayfa aynı markayı gösteriyor | 12 | `ptt-avm-sepet-alisveris.com` → "PttAVM.com" |
| URL marka diyor, sayfa başka bir şey | 5 | `ptt-urunler-*.sbs` → "Ada Home" mobilya mağazası |
| İkisinde de marka yok | 67 | araç kiralama, yatırım, sorgu panelleri |

İlk satır projenin tezini doğrudan gösteriyor: bu 20 sayfanın taklidi **yalnızca sayfaya bakılınca** görülüyor.

## Bilinen sınırlılıklar
- Ekran görüntüsü kullanılmıyor: logosu yalnızca görselde olan sayfalar kaçar (bir sonraki adım).
- Görünür metin ölçütü, sayfa içinde markayı anan meşru siteleri (karşılaştırma siteleri) yanlış işaretleyebilir.
- Form desenleri Türkçe ve İngilizce; başka dillerdeki kitler eksik çıkar.
- Etiketler taslak; sonuçlar insan gözden geçirmesinden sonra yeniden hesaplanmalı.
