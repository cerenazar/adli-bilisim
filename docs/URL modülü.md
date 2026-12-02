# URL modülü: bağlantı hangi markayı çağrıştırıyor, neden şüpheli?

Kod: `analyzers/url.py`, `analyzers/alan_yasi.py` · Testler: `tests/test_url.py`, `tests/test_alan_yasi.py` ·
Ölçüm: `eval/url_olcum.py`

## Ne yapıyor?
Bir adresi alır, şunları döndürür:

| Çıktı | Örnek | Ne işe yarar |
|---|---|---|
| `kayitli_alan` | `ptt-kargo-takip.xyz`, `garantihizli.duckdns.org` | Adresin gerçek sahibi kim (alt alan adları aldatıcı olabilir) |
| `resmi_marka` | `ziraat` (www.ziraatbank.com.tr için) | Adres markanın kendi sitesiyse taklit aranmaz |
| `alan_markasi` + `marka_eslesmeleri` | `ptt` ← "ptt-kargo-takip" parçası, teknik: birleşik | Çelişki skorunun "bağlantı kimi çağrıştırıyor" girdisi |
| `teknikler` | `birlesik`, `yazim_hatasi`, `homoglif`, `alt_alan_adi`, `resmi_alan_gorunumu`, `gov_tr_taklidi` | Rapordaki "taklit yöntemi" |
| `bulgular` | "Uzantı .xyz: oltalamada sık görülen yeni nesil uzantılardan" | Her biri tek cümlelik, doğrulanabilir gerekçe |
| `puan`, `supheli` | 5, true | Yalnızca URL'ye bakan kural tabanlı karar |

## Adımlar (sunumda anlatılacak sıra)
1. **Ayrıştırma.** Defang geri alınır (`hxxps`, `[.]`), IDN (`xn--`) çözülür. Kayıtlı alan adı **Public Suffix
   List** ile bulunur (tldextract paketinin içindeki kopya; ağa çıkmaz). Listenin "özel" bölümü, herkese alt alan
   dağıtan hizmetleri (duckdns.org, vercel.app, web.app…) tanır: `garantihizli.duckdns.org` adresinin sahibi
   duckdns değil, `garantihizli`yi alan kişidir.
2. **Resmî alan kontrolü.** Adres marka tabanındaki resmî alanlardan biri ya da onun alt alanıysa taklit aranmaz.
   En özel alan kazanır (`hgs.ptt.gov.tr` HGS'dir, PTT değil).
3. **Alan adında marka.** Marka tabanındaki kurumların (ölçüm anında 51) anahtar sözcükleri ve resmî alan adlarının etiketleri, adresin her
   etiketinde aranır:

   | Teknik | Örnek | Kural |
   |---|---|---|
   | marka adı / birleşik | `qnb.net`, `ptt-kargo-takip.xyz` | Uzun adlar etiket içinde; kısa adlar (≤4 harf: ptt, teb, egm) yalnızca ayrı parça olarak ya da tanınan bir ek sözcükle bitişik (`pttkargo`, `cepteb`) |
   | yazım hatası | `yapkiredi`, `netfilx`, `cebteteb` | 1 harf farkı, ilk harf aynı, sözcük gerçek Türkçe sözcük değil; yalnızca ≥5 harfli adlarda |
   | rakam / harf benzetme | `suratkarg0`, `instagrarn` | 0→o, 1→i/l, 3→e…; rn→m, vv→w |
   | homoglif | `аkbank.com` (Kiril а) | Kiril/Yunan harf Latin'e çevrilince marka ortaya çıkıyorsa |
   | Türkçe harf | `ısbank.net` | Türkçe harf ASCII'ye indirilince marka ortaya çıkıyorsa |
   | alt alan adı | `pazarama.ilekargotakibim.com` | Marka yalnızca alt alanda, asıl alan ilgisiz |
   | resmî alan görünümü | `turkishairlines.com.odeme-x.top`, `akbank-com.onay.shop` | Resmî alan adı adresin içinde ama sonunda değil |
   | gov.tr taklidi | `edevlet.gov.tr-dogrulama.sbs` | "gov.tr" geçiyor ama uzantı gov.tr değil |

   Yanlış eşleşmeyi önleyen iki kural: (a) eşleşme tireyi ancak bir parçanın **başından** başlıyorsa aşabilir
   (`giris-cepteb` içinde İşbank'ın "iscep"i aranmaz); (b) aynı markanın güçlü kanıtı zayıf olanı geçersiz kılar.
   Zayıf sözcükler (garanti, ziraat, aras…) alan adında yalnızca **orta** ağırlıkta bulgu verir.
4. **Diğer işaretler.** Güçlü: IP adresi, `@` hilesi, homoglif, 30 günden genç alan adı. Orta: paylaşımlı alan,
   kısaltıcı (hedef gizli), mesajlaşma bağlantısı (t.me, wa.me), standart dışı port, 30-180 günlük alan adı.
   Zayıf: yeni nesil uzantı (.sbs, .cfd, .xyz… SGB verisinde en sık olanlar), işlem sözcüğü (guncelle, odeme…),
   3+ tire, rakam ağırlığı, derin alt alan, http.
5. **Puan.** Güçlü 3, orta 2, zayıf 1; toplam **3 ve üstü şüpheli**.

**Eşik neden 3?** Train bölümünde eşik 2 olsaydı Oltanom makro-F1 0,97'ye çıkardı, ama gerçek reklam
SMS'lerindeki bağlantıların **%42'si** şüpheli sayılırdı (kısaltıcılar ve http yüzünden). Eşik 3'te bu oran %0,4.
Yalnızca sentetik veriye bakarak eşik seçmek yanlış eşiği seçtirirdi.

| Eşik | Oltanom train kesinlik | duyarlılık | makro-F1 | Gerçek meşru SMS URL'lerinde yanlış alarm |
|---|---|---|---|---|
| 2 | 0,970 | 0,975 | 0,970 | %41,9 |
| **3** | 0,976 | 0,802 | 0,882 | **%0,4** |
| 4 | 1,000 | 0,670 | 0,819 | %0,1 |

## Alan adı yaşı (RDAP)
`analyzers/alan_yasi.py`, alan adının kayıt tarihini **RDAP** ile sorgular (WHOIS'in yerini alan, JSON döndüren
resmî protokol). Hangi uzantının hangi sunucuya sorulacağı IANA'nın listesinde yazar; sunucuya yalnızca alan adı
gönderilir. Ham yanıt `data/rdap/` altına yazılır, SHA-256 ve UTC zamanı `alan_kayit` tablosunda tutulur.
Gece döngüsü her çalışmada yeni alan adlarını sorgular (en fazla 100).

Sınırlılıklar: `.tr`, `.de`, `.ph`, `.se` IANA'nın RDAP listesinde yok (02.12.2026 kontrol edildi); paylaşımlı
hizmetlerdeki adreslerin yaşı ölçülemez (kayıt tarihi duckdns.org'a aittir).

**SGB alan adlarında bulgu (02.12.2026, 28.11–02.12 arası kayıtlar):** RDAP'tan kayıt tarihi alınan 369 alan
adında, kayıt ile SGB listesine giriş arasındaki süre:

| Süre | Alan adı | Oran |
|---|---|---|
| ≤ 7 gün | 272 | %74 |
| ≤ 30 gün | 311 | %84 |
| ≤ 180 gün | 347 | %94 |
| > 1 yıl | 9 | %2 (büyük olasılıkla ele geçirilmiş eski siteler; ör. 21 yıllık bir alan) |

Medyan **2 gün**. En sık kayıt kuruluşu Dynadot (132), ardından NiceNIC (34). 15 alan adı sorgu anında
zaten silinmişti (`bulunamadi`), 31'i RDAP'sız uzantıdaydı.

Yaş eklenince SGB'de yalnızca URL'ye bakılarak şüpheli bulunan alan oranı **%23'ten %74'e** çıkıyor (581 kayıtta
132 → 430). Dikkat: meşru yeni sitelerin yaş dağılımı ölçülmedi; "genç alan adı" tek başına oltalama kanıtı
değildir, raporda diğer bulgularla birlikte verilir.

## Ölçüm (02.12.2026)
Kurallar Oltanom **train** bölümüne ve SGB kayıtlarına bakılarak geliştirildi; **test** bölümü bir kez, en sonda
ölçüldü. Kısaltıcılar (bit.ly) ve mesajlaşma bağlantıları (t.me) tasarım gereği tek başına şüpheli sayılmaz:
gerçek reklam SMS'lerinde de çok kullanılıyorlar; hedefi sayfa modülü görür.

| Veri | Adres | Kesinlik | Duyarlılık | Makro-F1 |
|---|---|---|---|---|
| Oltanom train (geliştirme): şüpheli tespiti | 4.621 | 0,976 | 0,802 | 0,882 |
| **Oltanom test: şüpheli tespiti** | 925 | **0,994** | **0,853** | **0,890** |
| Oltanom train: alan adındaki marka (markalı teknikler) | 2.046 | 0,908 | 0,878 | F1 0,893 |
| **Oltanom test: alan adındaki marka** | 432 | **1,000** | **0,963** | F1 0,981 |
| Oltanom test: resmî alan tanıma | 298 | 1,000 | 0,990 | |

**Gerçek, oltalama olmayan bağlantılar** (TurkishSMSCollection + akuysal, 1.138 adres, 2011-2016 reklam ve kişisel
SMS): ilk ölçümde **55** adres şüpheli çıktı; **hepsi markaların kendi ikincil alanlarıydı** (parafcard.com.tr,
cardfinans.com.tr, axess.com.tr, cepteteb.com.tr, garanti.com.tr…). Bunlar tek tek kontrol edildi (markanın ana
sitesine yönleniyorlar) ve marka tabanına eklendi; sonra **4** kaldı:
- `parafcard.com` (3 adres): artık DNS'te yok. Markanın bıraktığı alan adını bir saldırgan kaydedebilir;
  bugün açısından uyarı vermek doğru davranış.
- `turktelekomkariyer.com`: sertifikası uyuşmuyor, doğrulanamadı, eklenmedi.

Bu ölçüm geliştirmede kullanıldığı için %0,4 iyimserdir; asıl ders şu: **marka tabanının ikincil alanları
eksiksiz değilse en büyük yanlış alarm kaynağı markaların kendi alanlarıdır.**

**Gerçek oltalama alan adları (SGB, 516):** 119'u (%23) yalnızca URL'ye bakınca şüpheli, 74'ünde marka
bulundu (en çok TEB 24, PTT 11, Sahibinden 11). Geri kalanların çoğu markasız: araç kiralama dolandırıcılığı
(`avsarackirala.online`), "101-extra-…" kampanyaları, rastgele adlar (`fenvatru.cfd`). Bu, projenin ana tezini
destekliyor: **yalnızca URL'ye bakan bir sistem gerçek oltalama alan adlarının çoğunu kaçırır**; mesaj ve sayfa
gerekir.

### Hata incelemesi (test)
- **Kısa marka adında yazım hatası** (`egms.net`, `egrn.com` → EGM, 12 adres): ≤4 harfli adlarda yazım hatası
  bilinçli olarak aranmıyor ("teb" → "tek", "bim" → "bin" yanlış alarmı). Test bölümünün yazım hatası
  duyarlılığını 0,17'ye düşüren tek neden bu. Aday iyileştirme: kısa adlara yalnızca rn→m benzetmesini
  uygulamak (`egrn`). Test görüldükten sonra kural değiştirilmedi.
- **Zayıf sözcükle birleşik alan** (`garanti-online.com`, `ziraathizmet.info`): 2 puanla eşiğin altında kalıyor.
  Aday iyileştirme: alan adında zayıf sözcük + işlem sözcüğü birlikteyse güçlü sayılması.
- Markasız birleşik adlar (`destek-guncelle-tr.support`): marka yok, yalnızca zayıf işaretler var.
- Oltanom `gov_spoof` etiketlerinde hedef marka SGK/AFAD/GİB iken alan adında "edevlet" geçiyor; modül alan adının
  çağrıştırdığını (e-Devlet) söylüyor. Bu bir hata değil, etiketin anlamı farklı (mesajın iddiası).
- Oltanom `hgs.com.tr`yi resmî sayıyor; bu alan 01.12.2026'da DNS'te yoktu, tabana eklenmedi.

## Bilinen sınırlılıklar
- Marka ancak tabandaysa tanınır; Outlook, Microsoft gibi markalar tabanda yok.
- Yoğun bozulmuş adlar (`tarmkpmarkonlinsg` = Tarım Kredi Koop Market) yakalanmıyor.
- Paylaşımlı hizmet listesine eklenen `my-homeip.de`, `abrdns.com`, `myonlineportal.ch` SGB verisinde çok
  sayıda farklı oltalama alt alanıyla görüldüğü için eklendi; hizmet türleri doğrulanmadı.
- Yol (path) incelenmiyor (`/3d-secure`, `/kart-bilgileri`): Oltanom'un yolları şablonla üretildiği için bunlara
  kural yazmak sentetik veriye aşırı uyum olurdu; SGB kayıtları çoğunlukla yalnızca alan adı.
