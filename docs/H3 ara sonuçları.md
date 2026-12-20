# H3 ara sonuçları (20.12.2026)

Üretim: `uv run python -m eval.h3_degerlendirme` → `eval/sonuclar/h3_degerlendirme.json`. Bütün sayılar bu
çıktıdan alındı. Çelişki skoru B taslağı (`scoring/celiski.py`); karar kuralı henüz kesinleşmedi (agent.md (a)).

## Veri
- Gerçek küme: 66 oltalama üçlüsü (C düzeyi; mesaj gerçek, sayfa aynı markayı taklit eden gerçek oltalama
  sayfası) + 83 meşru üçlü (M düzeyi; meşru mesaj + alan adının resmî sayfası). 130 kampanya grubu.
- Sentetik küme ayrıca raporlanır (34 A düzeyi sentetik + aynı 83 meşru); mesajlar sayfaya bakılarak yazıldığı
  için iyimser üst sınırdır, ana sonuç değildir.
- Kaynak dağılımı dengesiz: oltalama IMC25 40, Şikayetvar 20, forum 3, haber 2, Bulwark 1; meşru Bulwark 78,
  Şikayetvar 5.

## Sonuç 1: rastgele (kampanya gruplu) 5 kat çapraz doğrulama

| Model | Girdi | Makro-F1 [%95 GA] | Yanlış alarm | Kaçan oltalama |
|---|---|---|---|---|
| Çelişki skoru (eğitimsiz kural) | metin + URL + sayfa | 0,825 [0,758–0,878] | 26 | 0 |
| Yalnızca metin (TF-IDF + LR) | mesaj | 0,980 [0,953–1,0] | 1 | 2 |
| Yalnızca URL, kural | URL | 0,481 [0,403–0,558] | 13 | 53 |
| Yalnızca URL (öznitelik + LR) | URL | 0,979 [0,953–1,0] | 0 | 3 |
| **Yalnızca kaynak adı** (sızıntı kontrolü) | veri setinin adı | **0,959** [0,925–0,987] | 5 | 1 |
| İlişki durumları + LR | çelişki ilişkileri | 0,926 [0,886–0,966] | 11 | 0 |
| Birleşik (metin + ilişkiler, LR) | üçü | 0,926 [0,883–0,966] | 11 | 0 |

Bu tabloda referans modeller önde, ama mesajın hangi veri setinden geldiğini bilmek tek başına 0,959 veriyor.
Yani eğitilen modeller büyük ölçüde oltalamayı değil kaynağı (IMC25/Şikayetvar → oltalama, Bulwark → meşru)
öğreniyor olabilir. Bu karşılaştırma tek başına H3 için kanıt sayılmaz.

## Sonuç 2: kaynak dışarıda bırakma (asıl karşılaştırma)
Her kaynak türü sırayla test edilir; model yalnızca diğer kaynaklarla eğitilir. Soru: model daha önce görmediği
bir kaynaktan gelen mesajda da çalışıyor mu?

| Model | Makro-F1 [%95 GA] | Yanlış alarm | Kaçan oltalama |
|---|---|---|---|
| **Çelişki skoru** | **0,825** [0,762–0,885] | 26 | 0 |
| Yalnızca URL (öznitelik + LR) | 0,588 [0,513–0,663] | 55 | 3 |
| İlişki durumları + LR | 0,503 [0,422–0,586] | 66 | 0 |
| Birleşik (metin + ilişkiler, LR) | 0,493 [0,414–0,573] | 67 | 0 |
| Yalnızca kaynak adı | 0,307 [0,266–0,341] | 83 | 0 |
| Yalnızca metin | 0,200 [0,140–0,260] | 77 | 40 |

Eğitimsiz çelişki skoru kaynak değişince aynı kalıyor (0,825); eğitilen bütün modeller çöküyor ve güven
aralıkları çakışmıyor. H3 ölçütü ("tek kaynaklı referans modellerden yüksek makro-F1") bu, yani kaynaktan
bağımsız testte sağlanıyor.

**Bu sonucu okurken:**
- Test sert: Bulwark sırası test edilirken eğitimde yalnızca 5 meşru üçlü kalıyor. Eğitilen modellerin çöküşünün
  bir kısmı bu azlıktan. Yine de bu, gerçek kullanımdaki durumdur: model yeni bir kaynaktan gelen meşru mesajı
  tanıyamıyor.
- Çelişki skorunun oltalamada hiç kaçırmaması (66/66) C düzeyinin yapısından geliyor: eşleşen sayfalar zaten
  zararlı bağlantı listesinden alınmış ve resmî olmayan alanlarda markayı taklit ediyor (url_sayfa ilişkisi 66/66
  "çelişir"). Ayırt edici ölçü meşru taraftaki yanlış alarm oranı.
- Sentetik kümede kaynak dışarıda bırakma anlamlı değil (sentetik test edilirken eğitimde oltalama yok); bu yüzden
  yalnızca gerçek küme raporlanır.

## Sonuç 3: hata incelemesi (26 yanlış alarm)
- **17'si marka tabanındaki eksik resmî alan adlarından:** kurumların kendi kısaltıcıları ve grup şirketleri
  (dijital.li ×4, hps.im ×3, turkcell.li ×2, yedas.com ×2, akyatirim.com.tr ×2, yepas.com, mylifebox.com, qnb.mn,
  garantibbvayatirim.com.tr). Bunlar iki kaynaktan doğrulanıp tabana eklenirse yanlış alarm en fazla 9'a iner
  (hesap; ölçülmedi, tabana eklenmeden yeniden çalıştırılmadı).
- **9'u kurumlar arası meşru yönlendirme ya da sayfa markası hatası:** Hepsiburada mesajında Sürat Kargo bağlantısı,
  UYAP mesajında GİB bağlantısı, Sigorta Bilgi Merkezi'nin e-Devlet girişli sayfası, otoyol işletmecisi sayfası
  (HGS sanıldı), arabam.com (sayfa modülü sahibinden sandı), findeks, e-fatura aracısı. Kural tabanlı yaklaşımın
  gerçek sınırı: kurumlar birbirinin hizmetine bağlantı verebiliyor.

## Eşik ve ilişki çıkarma
- Eşik (çelişen ilişki sayısı ≥ t): t = 1 → yanlış alarm %31, kaçan %0; t = 2 → yanlış alarm %6, kaçan %97.
  Oltalama sayfaları çoğunlukla tek bir güçlü çelişki taşıyor (url_sayfa); t = 1 tek kullanışlı nokta.
- İlişki çıkarma: url_sayfa çıkarılınca 0,31 (skorun taşıyıcısı); yönlendirme çıkarılınca 0,68; mesaj_url
  çıkarılınca 0,89'a yükseliyor (meşru mesajlardaki resmî kısaltıcılar bu ilişkide çelişki üretiyor, yukarıdaki
  17 yanlış alarmla aynı kök neden).

## Güncelleme (20.12.2026 gece): proje sahibinin kendi telefonu eklendi
Ekran görüntülerinden 110 mesaj eklendi (58 reklam, 45 meşru, 7 bahis, oltalama yok); bunlardan 34 meşru üçlü
oluştu (M: 83 → 117). Oltalama tarafı değişmedi (66). 149 kampanya grubu.

| Model | Rastgele CV | Kaynak dışarıda | Yanlış alarm / kaçan (kaynak dışarıda) |
|---|---|---|---|
| **Çelişki skoru** | 0,855 [0,803–0,905] | **0,855** [0,801–0,905] | 26 / 0 |
| İlişki durumları + LR | 0,931 | **0,920** [0,879–0,955] | 14 / 0 |
| Birleşik (metin + ilişkiler) | 0,937 | 0,893 [0,847–0,938] | 19 / 0 |
| Yalnızca URL (öznitelik + LR) | 0,982 | 0,832 [0,778–0,884] | 27 / 3 |
| Yalnızca metin | 0,970 | 0,520 [0,443–0,593] | 36 / 43 |
| Yalnızca kaynak adı | 0,965 | 0,032 [0,011–0,059] | 112 / 65 |

**Yukarıdaki Sonuç 2 yorumu bu veriyle zayıfladı, açıkça not ediyorum:**
- Çelişki skorunun 34 yeni meşru üçlüde yanlış alarmı yok (kaynak başına doğruluk 1,0); yanlış alarmlar aynı 26.
- Yalnızca URL modeli kaynak dışarıda 0,588'den 0,832'ye çıktı. Sebep: Bulwark test edilirken eğitimde artık
  5 değil 39 meşru üçlü var. Önceki "eğitilen modeller çöküyor" bulgusunun bir kısmı az veriden geliyormuş.
- Çelişki skoru (0,855) yalnızca URL modelinden (0,832) hâlâ yüksek ama güven aralıkları büyük ölçüde çakışıyor;
  bu fark tek başına anlamlı sayılmaz. Yalnızca metne (0,520) karşı fark açık.
- Çelişki ilişkileri üzerinde eğitilen LR (0,920) en iyi model; aralığı yalnızca URL modelininkiyle neredeyse
  çakışmıyor (0,879 ile 0,884). Yani üç kaynağın ilişkileri öznitelik olarak işe yarıyor, ama eğitimsiz kural
  ve öğrenilmiş birleştirme ayrı ayrı raporlanmalı.
- H3 ölçütü sağlanıyor, ama güçlü bir biçimde değil. Meşru taraftaki çeşitlilik arttıkça referans modeller
  iyileşiyor; asıl sınama gerçek A düzeyi oltalama üçlüleriyle yapılmalı.
- Eşik: t = 1 → yanlış alarm %22, kaçan %0. Çıkarma: url_sayfa çıkarılınca 0,356; mesaj_url çıkarılınca 0,909.

## Güncelleme 2 (20.12.2026): eşleştirme kuralları genişletildi, sentetik-v2

**Ne değişti (veri tarafı):**
- "Karayolları geçiş (borcu)" artık KGM iddiası sayılıyor (önce "Karayolları" yalnızca zayıf sözcüktü); "geçiş
  borcu" HGS tema kanıtı. Etkisi: 4 gerçek mesaj (M0557, M0559, M0614, M0686) C üçlüsü oldu.
- Tema kuralının reddettiği 4 mesaj tek tek okundu; markası açık 3'ü gerekçesiyle kabul edildi (M0009, M0039, M0074),
  Trendyol adına iş ilanı (M0071) reddedildi.
- Yeni **C_tema** düzeyi (ayrı dosya): markasız ama bağlantılı ve temalı 16 gerçek mesaj aynı temadaki sayfayla.
- 25 yeni sentetik mesaj (sentetik-v2, aynı kurallar), 19 markaya yayıldı.

**Oltalama üçlüleri: 150** = 75 C gerçek + 16 C_tema gerçek + 59 A sentetik (sentetik payı %39). Meşru üçlü 117.

**Gerçek küme (75 oltalama + 117 meşru), makro-F1:**

| Model | Rastgele CV | Kaynak dışarıda (LOSO) | LOSO yanlış alarm / kaçan |
|---|---|---|---|
| Çelişki skoru (eğitimsiz) | 0,864 | **0,864** [0,815–0,911] | 26 / 0 |
| İlişki LR | 0,941 | 0,925 [0,884–0,958] | 14 / 0 |
| Yalnızca URL (LR) | 0,983 | 0,842 [0,791–0,895] | 27 / 3 |
| Yalnızca metin | 0,972 | 0,556 [0,487–0,625] | 37 / 43 |

**Gerçek + C_tema (91 oltalama):** çelişki 0,875 (LOSO 0,875), url_lr LOSO 0,856, ilişki LR LOSO 0,932, metin LOSO
0,559. C_tema eklenince sıralama değişmiyor.

**Sentetik küme (59 oltalama):** çelişki 0,847. LOSO burada anlamsız: sentetik kaynak tümüyle oltalama olduğu için
eğitilen modeller o kaynakta hiç oltalama görmeden test ediliyor (hepsi 0,30–0,34).

**K9 (sınıf kaynaktan kestirilebiliyor mu):** kaynak 0,908 (değişmedi). Çelişki skorunun 26 yanlış alarmı aynı
(hepsi Bulwark meşru mesajları): bu turdaki değişiklikler yanlış alarmı ne artırdı ne azalttı.

**Yorum:** H3 ölçütü ("tek kaynaklı referanslardan yüksek") kaynak dışarıda bırakma testinde hâlâ sağlanıyor:
çelişki 0,864 > URL 0,842 > metin 0,556. Ancak çelişki ile URL arasındaki fark güven aralıklarının içinde; anlamlı
üstünlük iddia edilemez. Metinden açık ara iyi. En güçlü sonuç ilişkiler üzerinde eğitilen model (0,925).

## Sınırlılıklar
- Gerçek A düzeyi (mesajın kendi sayfası) yok; mesaj–sayfa ve mesaj–URL ilişkileri oltalama tarafında hep
  "bilinmiyor". Çelişki skorunun üç kaynaklı gücü gerçek verinin tamamında henüz sınanmadı.
- Etiketler otomatik öneri; insan onayı ve ikinci etiketleyici bekleniyor (K10).
- Meşru sayfalar alan adının bugünkü ana sayfası, mesajdaki yolun kendisi değil.
