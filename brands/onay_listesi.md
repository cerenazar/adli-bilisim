# Resmî alan adları: insan onayı listesi

Otomatik ön kontrol: `brands/dogrulama/2026-12-02.json` (2026-12-02T12:39:00Z), 66 alan adı. Bu dosya `uv run python -m brands.onay_listesi_uret` ile üretilir; işaretler ve notlar yeniden üretimde korunur. Şu an onaylı: 0/66.

Ön kontrol: DNS, HTTPS, yönlendirme ve sayfa başlığında marka adı (`brands/dogrula.py`). **Son kararı insan verir**: alan adını adres çubuğuna elle yaz (arama sonucundan tıklama), sayfanın kurumun sitesi olduğunu ve sertifikanın kuruma ait olduğunu kontrol et, mümkünse kurumun Vikipedi sayfasındaki resmî site bağlantısıyla karşılaştır; `[ ]` → `[x]`. Şüphe varsa Not sütununa yaz.

## 1. Otomatik kontrolden geçemeyenler (14)
Bot koruması, boş başlık ya da başlıkta marka adının farklı yazılması; alan adının yanlış olduğu anlamına gelmez, ama mutlaka elle bakılmalı.

| Onay | Marka | Alan adı | Otomatik sonuç | Not |
|---|---|---|---|---|
| [ ] | ptt | pttavm.com | 403, başlık: Just a moment... |  |
| [ ] | halkbank | paraf.com.tr | 200, başlık: Ana Sayfa |  |
| [ ] | halkbank | parafcard.com.tr | 200, başlık: Ana Sayfa, yönlendirme: www.paraf.com.tr |  |
| [ ] | yurtici | yurticikargo.com | 200, başlık: (boş) |  |
| [ ] | turkcell | turkcell.com.tr | 200, başlık: (boş) |  |
| [ ] | a101 | a101.com.tr | 403, başlık: Just a moment... |  |
| [ ] | sahibinden | sahibinden.com | 403, başlık: Just a moment... |  |
| [ ] | tarimkredi | tarimkredi.org.tr | 200, başlık: Tarım Kredi |  |
| [ ] | whatsapp | whatsapp.com | 400, başlık: Error |  |
| [ ] | binance | binance.com | 202, başlık: (boş) |  |
| [ ] | thy | turkishairlines.com | TimeoutError: The read operation timed out |  |
| [ ] | surat | suratkargo.com.tr | 200, başlık: Anasayfa |  |
| [ ] | hepsijet | hepsijet.com | 403, başlık: Hepsiburada / Güvenlik |  |
| [ ] | amazon | amazon.com.tr | 202, başlık: (boş) |  |

## 2. Otomatik kontrolden geçenler (52)
Başlıkta marka adı görüldü. Hızlı bir göz kontrolü yeter; kısa adlı markalara özellikle bak (01.12.2026'da başlığında "OK" geçen bir ekmek firmasının sitesi yanlışlıkla eşleşmişti).

| Onay | Marka | Alan adı | Otomatik sonuç | Not |
|---|---|---|---|---|
| [ ] | edevlet | turkiye.gov.tr | 200, başlık: e-Devlet Kapısı Devletin Kısayolu / www. |  |
| [ ] | ptt | ptt.gov.tr | 200, başlık: T.C. Posta ve Telgraf Teşkilatı |  |
| [ ] | hgs | hgs.ptt.gov.tr | 200, başlık: HGS Müşteri Hizmetleri Resmi İnternet Si |  |
| [ ] | kgm | kgm.gov.tr | 200, başlık: Karayolları Genel Müdürlüğü - Ana Sayfa |  |
| [ ] | sgk | sgk.gov.tr | 200, başlık: Sosyal Güvenlik Kurumu |  |
| [ ] | ziraat | ziraatbank.com.tr | 200, başlık: Ziraat Bankası |  |
| [ ] | garanti | garantibbva.com.tr | 200, başlık: Kendim İçin / Garanti BBVA |  |
| [ ] | garanti | garanti.com.tr | 200, başlık: Kendim İçin / Garanti BBVA, yönlendirme: www.garantibbva.com.tr |  |
| [ ] | garanti | garantibbvaticarikartlar.com | 200, başlık: Ticari Kartlar ile Ödeme Kolaylığı / Gar |  |
| [ ] | garanti | garantiticarikartlar.com | 200, başlık: Ticari Kartlar ile Ödeme Kolaylığı / Gar, yönlendirme: www.garantibbvaticarikartlar.com |  |
| [ ] | isbank | isbank.com.tr | 200, başlık: Benim Bankam / Türkiye İş Bankası |  |
| [ ] | akbank | akbank.com | 200, başlık: Mobilin Bankası Akbank / Bireysel Bankac |  |
| [ ] | akbank | axess.com.tr | 200, başlık: Axess |  |
| [ ] | yapikredi | yapikredi.com.tr | 200, başlık: Yapı Kredi / Sınırsız Bankacılık ve Fina |  |
| [ ] | vakifbank | vakifbank.com.tr | 200, başlık: VakıfBank Daima seninle / VakıfBank |  |
| [ ] | halkbank | halkbank.com.tr | 200, başlık: Türkiye Halk Bankası A.Ş. |  |
| [ ] | halkbank | halkbank.com | 200, başlık: Türkiye Halk Bankası A.Ş., yönlendirme: www.halkbank.com.tr |  |
| [ ] | teb | teb.com.tr | 200, başlık: Türk Ekonomi Bankası |  |
| [ ] | teb | cepteteb.com.tr | 200, başlık: Siz Neredeyseniz CEPTETEB Orada / CEPTET |  |
| [ ] | aras | araskargo.com.tr | 200, başlık: Aras Kargo / Önem Taşır! |  |
| [ ] | mng | mngkargo.com.tr | 200, başlık: DHL eCommerce, yönlendirme: www.dhlecommerce.com.tr |  |
| [ ] | mng | dhlecommerce.com.tr | 200, başlık: DHL eCommerce |  |
| [ ] | turktelekom | turktelekom.com.tr | 200, başlık: Türk Telekom – Değerli Hissettirir |  |
| [ ] | vodafone | vodafone.com.tr | 200, başlık: Birlikte Mümkün / Vodafone Türkiye |  |
| [ ] | toki | toki.gov.tr | 200, başlık: TOKİ / Toplu Konut İdaresi Başkanlığı |  |
| [ ] | pazarama | pazarama.com | 200, başlık: Pazarama.com - Online Alışveriş Sitesi |  |
| [ ] | mhrs | mhrs.gov.tr | 200, başlık: Merkezi Hekim Randevu Sistemi (MHRS) |  |
| [ ] | mhrs | saglik.gov.tr | 200, başlık: T.C. Sağlık Bakanlığı |  |
| [ ] | trendyol | trendyol.com | 200, başlık: Türkiye’nin Online Alışveriş Sitesi Tren |  |
| [ ] | hepsiburada | hepsiburada.com | 403, başlık: Hepsiburada / Güvenlik |  |
| [ ] | tkgm | tkgm.gov.tr | 200, başlık: Anasayfa / Tapu ve Kadastro Genel Müdürl |  |
| [ ] | yesilirmak | yesilirmakedas.com | 200, başlık: YEDAŞ / Ana Sayfa |  |
| [ ] | netflix | netflix.com | 200, başlık: Netflix Türkiye - TV Programlarını Çevri |  |
| [ ] | spotify | spotify.com | 200, başlık: Spotify – Web Player, yönlendirme: open.spotify.com |  |
| [ ] | snapchat | snapchat.com | 200, başlık: Snapchat - Say It In A Snap |  |
| [ ] | enabiz | enabiz.gov.tr | 200, başlık: e-Nabız |  |
| [ ] | gib | gib.gov.tr | 200, başlık: Gelir İdaresi Başkanlığı |  |
| [ ] | uyap | uyap.gov.tr | 200, başlık: UYAP Bilişim Sistemi |  |
| [ ] | afad | afad.gov.tr | 200, başlık: T.C. İçişleri Bakanlığı Afet ve Acil Dur |  |
| [ ] | egm | egm.gov.tr | 200, başlık: T.C. İçişleri Bakanlığı Emniyet Genel Mü |  |
| [ ] | denizbank | denizbank.com | 200, başlık: DenizBank |  |
| [ ] | qnb | qnb.com.tr | 200, başlık: QNB Bankacılık ve Finans Hizmetleri |  |
| [ ] | qnb | qnbcard.com.tr | 200, başlık: QNB Kredi Kartı / Avantajlı Kredi Kartla |  |
| [ ] | qnb | finansbank.com.tr | 200, başlık: QNB Bankacılık ve Finans Hizmetleri, yönlendirme: www.qnb.com.tr |  |
| [ ] | qnb | cardfinans.com.tr | 200, başlık: QNB Kredi Kartı / Avantajlı Kredi Kartla, yönlendirme: www.qnbcard.com.tr |  |
| [ ] | enpara | enpara.com | 200, başlık: Bankanın güzeli / Enpara |  |
| [ ] | binance | binance.tr | 200, başlık: Kripto Para Borsası / Bitcoin Borsası -  |  |
| [ ] | paribu | paribu.com | 200, başlık: Paribu: Kripto Para, DeFi, Hisse & Getir |  |
| [ ] | n11 | n11.com | 200, başlık: n11 - Aradığın Her Şey n11'de Seni Bekli |  |
| [ ] | bim | bim.com.tr | 200, başlık: Anasayfa - Bim A.Ş |  |
| [ ] | migros | migros.com.tr | 200, başlık: Migros Sanal Market / Online Market Alış |  |
| [ ] | instagram | instagram.com | 200, başlık: Instagram |  |
