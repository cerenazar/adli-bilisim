# Resmî alan adları: insan onayı listesi

Otomatik ön kontrol: `brands/dogrulama/2026-12-02.json` (2026-12-02T12:57:20Z), 72 alan adı. Bu dosya `uv run python -m brands.onay_listesi_uret` ile üretilir; işaretler ve notlar yeniden üretimde korunur. Şu an onaylı: 0/72.

Ön kontrol: DNS, HTTPS, yönlendirme ve sayfa başlığında marka adı (`brands/dogrula.py`). **Son kararı insan verir**: alan adını adres çubuğuna elle yaz (arama sonucundan tıklama), sayfanın kurumun sitesi olduğunu ve sertifikanın kuruma ait olduğunu kontrol et, mümkünse kurumun Vikipedi sayfasındaki resmî site bağlantısıyla karşılaştır; `[ ]` → `[x]`. Şüphe varsa Not sütununa yaz.

**Wikidata sütunu** bağımsız ikinci kaynaktır (`brands/wikidata_capraz.py`, 2026-12-02T18:04:09Z): resmî sitesi (P856) tam olarak bu alan adı olan Wikidata öğeleri. Doğru kurum görünüyorsa alan adı iki bağımsız kaynakla desteklenir. `-` alan adının yanlış olduğunu göstermez (ikincil alanlar genelde Wikidata'da yoktur); bunlara tarayıcıda daha dikkatli bak.

**Tarayıcı** sonucu üçüncü kanıttır (`brands/tarayici_dogrula.py`, 2026-12-03T05:26:38Z): ön kontrolden geçemeyen alan adları gerçek tarayıcıyla açıldı. ✓: başlıkta kurum adı var ve son adres kurumun alan adında kaldı. Ekran görüntüleri: `data/resmi_sayfa/dogrulama/<alan adı>/shot.png`.

## 1. Otomatik kontrolden geçemeyenler (15)
Bot koruması, boş başlık ya da başlıkta marka adının farklı yazılması; alan adının yanlış olduğu anlamına gelmez, ama mutlaka elle bakılmalı.

| Onay | Marka | Alan adı | Otomatik sonuç | Wikidata resmî sitesi (P856) | Not |
|---|---|---|---|---|---|
| [ ] | ptt | pttavm.com | 403, başlık: Just a moment... · **tarayıcı:** 200, başlık: PttAVM.com - Güvenli Alışveriş Merkezi, sertifika: *.pttavm.com ✓ | - |  |
| [ ] | halkbank | paraf.com.tr | 200, başlık: Ana Sayfa · **tarayıcı:** 200, başlık: Ana Sayfa, sertifika: www.paraf.com.tr | - |  |
| [ ] | halkbank | parafcard.com.tr | 200, başlık: Ana Sayfa, yönlendirme: www.paraf.com.tr · **tarayıcı:** 200, başlık: Ana Sayfa, sertifika: www.paraf.com.tr | - |  |
| [ ] | yurtici | yurticikargo.com | 200, başlık: (boş) · **tarayıcı:** 200, başlık: Yurtiçi Kargo, sertifika: *.yurticikargo.com ✓ | Yurtiçi Kargo (Q6505802) |  |
| [ ] | turkcell | turkcell.com.tr | 200, başlık: (boş) · **tarayıcı:** 200, başlık: Turkcell’le Bağlan Hayata!, sertifika: *.turkcell.com.tr ✓ | Turkcell (Q283852) |  |
| [ ] | a101 | a101.com.tr | 403, başlık: Just a moment... · **tarayıcı:** 200, başlık: A101, sertifika: *.a101.com.tr ✓ | A101 (Q6034496) |  |
| [ ] | sahibinden | sahibinden.com | 403, başlık: Just a moment... · **tarayıcı:** 200, başlık: sahibinden.com Yükleniyor, sertifika: www.sahibinden.com ✓ | Sahibinden (Q7399617) |  |
| [ ] | tarimkredi | tarimkredi.org.tr | 200, başlık: Tarım Kredi · **tarayıcı:** 200, başlık: Tarım Kredi, sertifika: *.tarimkredi.org.tr | Türkiye Tarım Kredi Kooperatifleri (Q20010130) |  |
| [ ] | whatsapp | whatsapp.com | 400, başlık: Error · **tarayıcı:** 200, başlık: WhatsApp / Güvenli ve Güvenilir Ücretsiz, sertifika: *.whatsapp.net ✓ | Q1049511 (Q1049511) |  |
| [ ] | binance | binance.com | 202, başlık: (boş) · **tarayıcı:** 202, başlık: Binance: Türkiye Top Crypto Exchange & F, sertifika: *.binance.com ✓ | Binance (Q51403327); Q112112589 (Q112112589) |  |
| [ ] | thy | turkishairlines.com | TimeoutError: The read operation timed out · **tarayıcı:** Error: Page.goto: net::ERR_HTTP2_PROTOCOL_ERROR at https://www.turkishairlines.com/ | Türk Hava Yolları (Q4548); Q131889667 (Q131889667) |  |
| [ ] | surat | suratkargo.com.tr | 200, başlık: Anasayfa · **tarayıcı:** 200, başlık: Anasayfa, sertifika: suratkargo.com.tr | Sürat Kargo (Q6051265) |  |
| [ ] | hepsijet | hepsijet.com | 403, başlık: Hepsiburada / Güvenlik · **tarayıcı:** 403, başlık: Hepsiburada / Güvenlik, sertifika: hepsiburada.com | - |  |
| [ ] | amazon | amazon.com.tr | 202, başlık: (boş) · **tarayıcı:** 202, başlık: Amazon.com.tr: Elektronik, bilgisayar, a, sertifika: www.amazon.com.tr ✓ | - |  |
| [ ] | superonline | superonline.net | 200, başlık: (boş) · **tarayıcı:** 200, başlık: Işık Hızında Fiber İnternet için Superon, sertifika: *.superonline.net ✓ | Turkcell Superonline (Q6101205) |  |

## 2. Otomatik kontrolden geçenler (57)
Başlıkta marka adı görüldü. Hızlı bir göz kontrolü yeter; kısa adlı markalara özellikle bak (01.12.2026'da başlığında "OK" geçen bir ekmek firmasının sitesi yanlışlıkla eşleşmişti).

| Onay | Marka | Alan adı | Otomatik sonuç | Wikidata resmî sitesi (P856) | Not |
|---|---|---|---|---|---|
| [ ] | edevlet | turkiye.gov.tr | 200, başlık: e-Devlet Kapısı Devletin Kısayolu / www. | Türkiye (Q43); Türkiye hükûmeti (Q15462156); e-Devlet (Q25478688) |  |
| [ ] | ptt | ptt.gov.tr | 200, başlık: T.C. Posta ve Telgraf Teşkilatı | PTT (Q3079259) |  |
| [ ] | hgs | hgs.ptt.gov.tr | 200, başlık: HGS Müşteri Hizmetleri Resmi İnternet Si | - |  |
| [ ] | kgm | kgm.gov.tr | 200, başlık: Karayolları Genel Müdürlüğü - Ana Sayfa | - |  |
| [ ] | sgk | sgk.gov.tr | 200, başlık: Sosyal Güvenlik Kurumu | Türkiye Cumhuriyeti Sosyal Güvenlik Kurumu (Q6077658) |  |
| [ ] | ziraat | ziraatbank.com.tr | 200, başlık: Ziraat Bankası | Türkiye Cumhuriyeti Ziraat Bankası (Q696003) |  |
| [ ] | garanti | garantibbva.com.tr | 200, başlık: Kendim İçin / Garanti BBVA | Garanti BBVA (Q322962) |  |
| [ ] | garanti | garanti.com.tr | 200, başlık: Kendim İçin / Garanti BBVA, yönlendirme: www.garantibbva.com.tr | - |  |
| [ ] | garanti | garantibbvaticarikartlar.com | 200, başlık: Ticari Kartlar ile Ödeme Kolaylığı / Gar | - |  |
| [ ] | garanti | garantiticarikartlar.com | 200, başlık: Ticari Kartlar ile Ödeme Kolaylığı / Gar, yönlendirme: www.garantibbvaticarikartlar.com | - |  |
| [ ] | isbank | isbank.com.tr | 200, başlık: Benim Bankam / Türkiye İş Bankası | Türkiye İş Bankası (Q909613) |  |
| [ ] | akbank | akbank.com | 200, başlık: Mobilin Bankası Akbank / Bireysel Bankac | Akbank (Q416624) |  |
| [ ] | akbank | axess.com.tr | 200, başlık: Axess | - |  |
| [ ] | yapikredi | yapikredi.com.tr | 200, başlık: Yapı Kredi / Sınırsız Bankacılık ve Fina | Yapı ve Kredi Bankası A.Ş. (Q8049138) |  |
| [ ] | vakifbank | vakifbank.com.tr | 200, başlık: VakıfBank Daima seninle / VakıfBank | Türkiye Vakıflar Bankası (Q1148521) |  |
| [ ] | halkbank | halkbank.com.tr | 200, başlık: Türkiye Halk Bankası A.Ş. | Türkiye Halk Bankası (Q5642504) |  |
| [ ] | halkbank | halkbank.com | 200, başlık: Türkiye Halk Bankası A.Ş., yönlendirme: www.halkbank.com.tr | - |  |
| [ ] | teb | teb.com.tr | 200, başlık: Türk Ekonomi Bankası | Türk Ekonomi Bankası (Q7862447) |  |
| [ ] | teb | cepteteb.com.tr | 200, başlık: Siz Neredeyseniz CEPTETEB Orada / CEPTET | CEPTETEB (Q26709566) |  |
| [ ] | aras | araskargo.com.tr | 200, başlık: Aras Kargo / Önem Taşır! | Aras Kargo (Q6094691) |  |
| [ ] | mng | mngkargo.com.tr | 200, başlık: DHL eCommerce, yönlendirme: www.dhlecommerce.com.tr | - |  |
| [ ] | mng | dhlecommerce.com.tr | 200, başlık: DHL eCommerce | DHL eCommerce (Q20472590) |  |
| [ ] | turktelekom | turktelekom.com.tr | 200, başlık: Türk Telekom – Değerli Hissettirir | Türk Telekom (Q263700) |  |
| [ ] | vodafone | vodafone.com.tr | 200, başlık: Birlikte Mümkün / Vodafone Türkiye | Vodafone Türkiye (Q1784943) |  |
| [ ] | toki | toki.gov.tr | 200, başlık: TOKİ / Toplu Konut İdaresi Başkanlığı | Toplu Konut İdaresi Başkanlığı (Q6063551) |  |
| [ ] | pazarama | pazarama.com | 200, başlık: Pazarama.com - Online Alışveriş Sitesi | - |  |
| [ ] | mhrs | mhrs.gov.tr | 200, başlık: Merkezi Hekim Randevu Sistemi (MHRS) | - |  |
| [ ] | mhrs | saglik.gov.tr | 200, başlık: T.C. Sağlık Bakanlığı | Türkiye Cumhuriyeti Sağlık Bakanlığı (Q4294365) |  |
| [ ] | trendyol | trendyol.com | 200, başlık: Türkiye’nin Online Alışveriş Sitesi Tren | Trendyol (Q20473304) |  |
| [ ] | hepsiburada | hepsiburada.com | 403, başlık: Hepsiburada / Güvenlik | hepsiburada.com (Q6042123) |  |
| [ ] | tkgm | tkgm.gov.tr | 200, başlık: Anasayfa / Tapu ve Kadastro Genel Müdürl | Tapu ve Kadastro Genel Müdürlüğü (Q119010114) |  |
| [ ] | yesilirmak | yesilirmakedas.com | 200, başlık: YEDAŞ / Ana Sayfa | - |  |
| [ ] | netflix | netflix.com | 200, başlık: Netflix Türkiye - TV Programlarını Çevri | Netflix (Q907311); Trafiği Öğreniyoruz (Q137948419) |  |
| [ ] | spotify | spotify.com | 200, başlık: Spotify – Web Player, yönlendirme: open.spotify.com | Spotify (Q689141); Spotify (Q60269744); Spotify (Q87067874) |  |
| [ ] | snapchat | snapchat.com | 200, başlık: Snapchat - Say It In A Snap | Snapchat (Q333618) |  |
| [ ] | enabiz | enabiz.gov.tr | 200, başlık: e-Nabız | - |  |
| [ ] | gib | gib.gov.tr | 200, başlık: Gelir İdaresi Başkanlığı | Gelir İdaresi Başkanlığı (Q6029385) |  |
| [ ] | uyap | uyap.gov.tr | 200, başlık: UYAP Bilişim Sistemi | Ulusal Yargı Ağı Bilişim Sistemi (Q21523770) |  |
| [ ] | afad | afad.gov.tr | 200, başlık: T.C. İçişleri Bakanlığı Afet ve Acil Dur | Afet ve Acil Durum Yönetimi Başkanlığı (Q5281346) |  |
| [ ] | egm | egm.gov.tr | 200, başlık: T.C. İçişleri Bakanlığı Emniyet Genel Mü | Emniyet Genel Müdürlüğü (Q943607) |  |
| [ ] | denizbank | denizbank.com | 200, başlık: DenizBank | Denizbank (Q1115064) |  |
| [ ] | qnb | qnb.com.tr | 200, başlık: QNB Bankacılık ve Finans Hizmetleri | QNB (Q1416237) |  |
| [ ] | qnb | qnbcard.com.tr | 200, başlık: QNB Kredi Kartı / Avantajlı Kredi Kartla | - |  |
| [ ] | qnb | finansbank.com.tr | 200, başlık: QNB Bankacılık ve Finans Hizmetleri, yönlendirme: www.qnb.com.tr | - |  |
| [ ] | qnb | cardfinans.com.tr | 200, başlık: QNB Kredi Kartı / Avantajlı Kredi Kartla, yönlendirme: www.qnbcard.com.tr | - |  |
| [ ] | enpara | enpara.com | 200, başlık: Bankanın güzeli / Enpara | Enpara (Q31189787) |  |
| [ ] | binance | binance.tr | 200, başlık: Kripto Para Borsası / Bitcoin Borsası -  | - |  |
| [ ] | paribu | paribu.com | 200, başlık: Paribu: Kripto Para, DeFi, Hisse & Getir | - |  |
| [ ] | n11 | n11.com | 200, başlık: n11 - Aradığın Her Şey n11'de Seni Bekli | n11 (Q19612080) |  |
| [ ] | bim | bim.com.tr | 200, başlık: Anasayfa - Bim A.Ş | BİM (Q1022075) |  |
| [ ] | migros | migros.com.tr | 200, başlık: Migros Sanal Market / Online Market Alış | Migros Ticaret (Q1754510) |  |
| [ ] | instagram | instagram.com | 200, başlık: Instagram | Q209330 (Q209330); JKL Dolphins Kampala (Q140386630); Q103849538 (Q103849538) |  |
| [ ] | tuvturk | tuvturk.com.tr | 200, başlık: TÜVTÜRK Araç Muayene İstasyonları, Araç  | TÜVTÜRK (Q2463555) |  |
| [ ] | file | file.com.tr | 200, başlık: File Market | File Market (Q112228237); FİLE (Q134475909) |  |
| [ ] | hsbc | hsbc.com.tr | 200, başlık: HSBC | HSBC (Q1565906); HSBC (Q12060584) |  |
| [ ] | boyner | boyner.com.tr | 200, başlık: İnternetin Boyner'i Online Alışverişin A | Boyner Grup (Q4952569) |  |
| [ ] | okx | okx.com | 200, başlık: Buy Bitcoin, Crypto & Stocks / Crypto Ex | OKCoin Europe (Q133815046) |  |
