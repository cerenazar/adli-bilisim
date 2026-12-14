# SmishX veri setinde setler arası deney: gece raporu (14.12.2026)

Hazırlayan: Claude Code (Ceren Azar için). Dal: `ingilizce-capraz-deney`. Bu rapordaki her sayı
`eval/sonuclar/ingilizce/` altındaki dosyalardan geliyor; komutlar en sonda.

## Kısa sonuç

SmishX'in (SOUPS 2025) 1.200 mesajlık veri setinde iki sınıf farklı dönemlerden geliyor. 622 meşru
mesajın 487'sinin metni 2011 tarihli UCI SMS setinde de geçiyor; 578 zararlı mesajın 379'u ise 2022–23
tarihli SP24 setinden. Kökeni bilinen 918 mesajda "UCI'den geliyorsa meşru, SP24'ten geliyorsa zararlı"
tahmini **%94,3** doğru. Bu yüzden basit modeller SmishX içinde makaleye çok yakın sonuç veriyor
(TF-IDF + lojistik regresyon %97,7; makaledeki GPT-4o'lu SmishX %98,8). Aynı modeller, SmishX'in hiçbir
büyük sette geçmeyen 179 tekil mesajında sınandığında dengeli doğruluk **%63,0'a** iniyor. Hata neredeyse
tamamen güncel meşru bildirimlerde: Amazon kargo, WhatsApp kodu, banka uyarısı gibi 58 meşru mesajın
yalnızca %27,6'sı doğru sınıflanıyor. Aynı tuzak Türkçe verilerde de kuruluyor: eski gerçek meşru mesajlarla sentetik
oltalamayı birleştiren bir set, kendi içinde %100 verirken güncel meşru mesajların yarısını oltalama sayıyor.

Gece çalışan yerel LLM (qwen3:8b, eğitimsiz, SmishX'in talimatıyla) bu tabloyu tamamlıyor. LLM SmishX
içinde ML'in gerisinde kalıyor (%96,4'e karşı LR %98,2), ama kaynak dışı mesajlarda belirgin biçimde önde
(%82,8'e karşı %63,0). UCI ve Mendeley'de de üstün. Yani köken kestirmesi asıl olarak *eğitilen*
modelleri yanıltıyor. Yine de LLM'in meşru doğruluğu kaynak dışında %67,2'ye düşüyor. Yanlış işaretlediği
19 meşru mesajın 17'sinde kısaltılmış ya da markaya ait kısa bağlantı var (Walmart `w-mt.co`, Amazon
`a.co`, `bit.ly`). Bunları ayırmak için bağlantının nereye gittiğini ve sayfanın kime ait olduğunu bilmek
gerekiyor, ki bu da projemizin URL ve sayfa modüllerinin işi.

Bu bulgu projemize üç şey söylüyor. Birincisi, SmishX'e "biz de %98 aldık" diye karşılık vermek anlamsız;
o veri setinde %98 kolay. İkincisi, kendi Türkçe veri setimizi kurarken meşru ve oltalama örneklerini
aynı dönemden ve mümkünse aynı kanaldan toplamamız, testi de kaynağa göre ayırmamız gerekiyor. Üçüncüsü,
"GPT yerine eğitilmiş ML" fikri bu veride desteklenmiyor: yalnızca metinle eğitilen ML, eğitimsiz küçük
bir LLM'den daha kırılgan. Farkımızı model türünde değil, metnin yanına URL ve sayfa kanıtını koymakta
aramalıyız.

## 1. Neden bu deney?

Hoca, Türkçe çalışmaya geçmeden önce birebir benzeyen İngilizce çalışmanın verisinde sonuç görmek
istedi. En yakın çalışma SmishX (Wang vd., SOUPS 2025): mesajdaki markayı ve URL'yi çıkarıp yönlendirme
zinciri, WHOIS, sayfa metni, ekran görüntüsü ve marka araması topluyor, kararı GPT-4o'ya verdiriyor.
Makalenin Tablo 1'ine göre genel doğruluk %98,8, bağlamsız (yalnızca metin) GPT-4o ise %96,0.

SmishX'in tam hâli bugün tekrarlanamıyor. URL'ler 2022–24 arasından kalma ve oltalama sayfaları genelde
kısa sürede kapanıyor (bu deneyde URL'lerin canlılığı ölçülmedi). Google'ın marka araması için
kullandığı API yeni kullanıcı almıyor, GPT-4o da ücretli. Bu nedenle deney iki kola ayrıldı:
ücretsiz klasik ML modelleri ve SmishX'in kendi talimatıyla çalışan yerel bir LLM. Hiçbir URL açılmadı.

## 2. Veri setleri

| Set | Ne | Boyut | Dönem | Lisans |
|---|---|---|---|---|
| SmishX | Meşru / spam / smishing, elle yeniden etiketlenmiş | 1.200 (622 / 319 / 259) | karışık | MIT |
| SP24 (Nahapetyan vd., IEEE S&P 2024) | Açık SMS ağ geçitlerinden, VirusTotal/APWG ile işaretli; **yalnızca zararlı** | 68.029 (20.329 İngilizce, 5.134 tekil) | 05.2022–06.2023 | MIT |
| UCI SMS Spam Collection | Ham / spam | 5.574 (4.827 / 747) | 2011 | CC BY 4.0 |
| Mendeley (Mishra ve Soni, SoCPaR 2022) | Ham / spam / smishing; büyük kısmı UCI mesajları | 5.971 (4.844 / 489 / 638) | 2022 yayını | CC BY 4.0 |

Setler arası karşılaştırmada iki mesaj, URL'ler silinip rakamlar 0 yapıldıktan sonra metinleri aynıysa
"aynı" sayıldı. Bu bilerek gevşek tutulan bir ölçüt: yalnızca kısaltıcı bağlantısı farklı olan kampanya
mesajlarını da yakalıyor. Test kümelerinden eğitimde geçen her mesaj bu ölçütle çıkarıldı.

## 3. Bulgu 1: SmishX'in sınıfları farklı kaynaklardan geliyor

![SmishX köken](../eval/sonuclar/ingilizce/gorseller/f1_smishx_koken.png)

| SmishX sınıfı | SP24'te var | UCI'de var | Yalnız Mendeley'de | Hiçbirinde yok |
|---|---|---|---|---|
| Smishing (259) | 161 | 29 | 6 | 63 |
| Spam (319) | 218 | 7 | 1 | 93 |
| Meşru (622) | 16 | 487 | 48 | 71 |

Makale zararlı mesajların yaklaşık %48'inin "Mayıs 2024'e kadar gizli tutulan yakın tarihli bir
çalışmadan" geldiğini söylüyor ve bu çalışma olarak SP24'ü gösteriyor; metin örtüşmesi bunu doğruluyor.
Meşru mesajların kaynağı olarak ise makale Kaggle'daki bir SMS setini ve Mishra ile Soni'nin Mendeley
setini gösteriyor, UCI'yi değil. Ancak Mendeley setinin kendisi büyük ölçüde UCI mesajlarından oluşuyor
(URL ve rakamlar çıkarıldıktan sonra Mendeley'deki 5.822 tekil mesajın 4.944'ü UCI'de de var). Tabloda
"UCI'de var" sütunu bu yüzden "metni 2011 UCI setinde de geçen" anlamında okunmalı: mesaj SmishX'e
dolaylı yoldan gelmiş olabilir, ama yazıldığı dönem 2011. Bu mesajlar çoğunlukla Singapur ve
İngiltere kaynaklı arkadaş sohbetleri ("ok lor", "what you doing").
Modelin meşru yönünde en güçlü sözcükleri de bu yüzden "my", "it", "ok", "thanks" gibi sohbet sözcükleri;
zararlı yönünde ise "https" ve SP24 kampanyalarındaki `tx.vc` kısaltıcısı. URL oranları da aynı
ayrımı gösteriyor: meşru mesajların %11,4'ünde, smishing mesajlarının %94,2'sinde, spam'in %99,7'sinde
URL var.

SmishX'te meşru etiketli 16 mesaj SP24'te de geçiyor; SP24 yalnızca zararlı diye işaretlenmiş mesajlardan
oluşuyor. Bunların çoğu sipariş onayı, etkinlik bileti ya da iş ilanı gibi gerçekten meşru görünen
mesajlar, yani etiket tanımları setten sete değişiyor. Biri ise ters yönde bir soru işareti taşıyor:
"[KuCoin] Alert: Your password has been updated. Not you? Please visit: hxxps://kucoin-auth.web[.]app"
mesajı SmishX'te meşru etiketli, ama bağlantı KuCoin'in kendi alan adına değil, Firebase barındırma
hizmetine gidiyor. Bu mesajın SmishX etiketi yanlış olabilir (**doğrulanmadı**).

SmishX kendi içinde de tekrar içeriyor: 1.200 satırın 25'i bir başka satırın birebir kopyası, URL ve
rakamlar çıkarıldığında tekil mesaj sayısı 1.027. Çapraz doğrulamada bu tekrarlar aynı katta tutuldu,
kaynak dışı test de tekil mesajlarla yapıldı.

## 4. Bulgu 2: Anlamı hiç okumayan modeller bile %93'e ulaşıyor

SmishX içinde, şablon tekrarları aynı katta tutulan 5 katlı çapraz doğrulama (5 tekrar):

| Model | Smishing | Spam | Meşru | Genel | Makro-F1 |
|---|---|---|---|---|---|
| URL varsa zararlı (öğrenme yok) | %94,2 | %99,7 | %88,6 | %92,8 | 0,927 |
| Yalnızca biçim (uzunluk, büyük harf, rakam, URL var mı…) | %94,7 | %98,3 | %91,2 | %93,8 | 0,938 |
| Naive Bayes | %96,1 | %97,1 | %97,2 | %96,9 | 0,969 |
| TF-IDF + lojistik regresyon | %97,3 | %98,2 | %97,6 | %97,7 | 0,977 |
| TF-IDF + doğrusal SVM | %98,1 | %98,4 | %97,6 | %97,9 | 0,979 |
| *Makale: SmishX (GPT-4o + bağlam)* | *%100* | *%99,1* | *%98,2* | *%98,8* | — |
| *Makale: bağlamsız GPT-4o* | *%100* | *%99,4* | *%92,6* | *%96,0* | — |
| *Makale: PhishE (ML aracı)* | — | — | *%93,1* | *%85,0* | — |

Tek satırlık "URL varsa zararlı" kuralı, makalenin karşılaştırdığı PhishE'yi geçiyor. Dikkat: ML modelleri
SmishX'in bir kısmıyla eğitiliyor, SmishX ise hiç eğitilmeden çalışıyor. Bu tablo "ML, SmishX'ten iyidir"
demiyor; "bu veri setinde yüksek doğruluk almak kolay" diyor.

## 5. Bulgu 3: Kaynak dışı mesajlarda başarı çöküyor

Deney: SmishX'in büyük setlerde de geçen 973 mesajıyla eğit, hiçbir büyük sette geçmeyen mesajlarla test
et. Bu mesajlar 227 satır tutuyor; tekrarlar teke indirilince 179 mesaj kalıyor (54 smishing, 67 spam,
58 meşru). Test mesajları SmishX'in kendi etiketlerini taşıyor; değişen tek şey kaynakları. Eğitimle
test arasında ortak mesaj olamaz, çünkü test mesajlarının hiçbiri büyük setlerde geçmiyor.

![Rastgele bölme ve kaynak dışı test](../eval/sonuclar/ingilizce/gorseller/f2_rastgele_vs_kaynak_disi.png)

| Model | Rastgele bölme (dengeli doğruluk) | Kaynak dışı (dengeli doğruluk, %95 GA) | Kaynak dışı meşru doğruluğu |
|---|---|---|---|
| URL kuralı | %92,9 | %62,5 (57,3–68,1) | %25,9 |
| Biçim özellikleri | %93,9 | %58,3 (53,1–63,5) | %20,7 |
| Naive Bayes | %96,9 | %64,8 (58,3–70,9) | %36,2 |
| TF-IDF + LR | %97,7 | %63,0 (57,3–69,0) | %27,6 |
| TF-IDF + SVM | %97,9 | %63,4 (57,3–69,8) | %27,6 |
| Maskeli TF-IDF + LR | %97,7 | %59,5 (54,3–65,1) | %20,7 |

Tekilleştirme sonucu değiştirmiyor: 227 satırın tamamıyla LR'nin dengeli doğruluğu %62,7, meşru
doğruluğu %26,8.

**Yakın kopya denetimi.** Köken birebir eşleşmeyle belirlendiği için, bir harfi farklı olan kopyalar
"kaynak dışı" sayılmış olabilir. Bunu sınamak için her kaynak dışı mesajın SP24, UCI ve Mendeley'deki en
benzer mesaja olan benzerliği (harf 3–5 gram TF-IDF, kosinüs) hesaplandı. Meşru mesajlar gerçekten yeni:
en yakın benzerliğin ortancası 0,20. Spam'lerin yarısı ise SP24 kampanyalarının yakın kopyası (ortanca
0,82). Eşikler sonuca bakmadan seçildi ve en sıkısında bile sonuç aynı kalıyor:

| Çıkarılan | Kalan (meşru) | URL kuralı | NB | LR | SVM |
|---|---|---|---|---|---|
| Hiçbiri | 179 (58) | %62,5 | %64,8 | %63,0 | %63,4 |
| Benzerliği ≥ 0,9 olanlar | 131 (56) | %63,4 | %62,3 | %62,7 | %62,5 |
| Benzerliği ≥ 0,8 olanlar | 125 (56) | %63,4 | %61,9 | %62,7 | %62,5 |
| Benzerliği ≥ 0,7 olanlar | 119 (54) | %62,0 | %60,4 | %61,3 | %61,1 |

Kaynak: `eval/sonuclar/ingilizce/d4_yakin_kopya.csv`.

![Sınıf bazında](../eval/sonuclar/ingilizce/gorseller/f3_kaynak_disi_sinif_bazinda.png)

Zararlıları yakalama oranı kaynak dışında da %93–100 arasında kalıyor. Düşüş meşru mesajlardan
geliyor: 58 meşru mesajın 43'ünde (%74) URL var ve modeller bunları zararlı sayıyor. LR'nin yanlış
işaretlediği 42 meşru mesajın 35'inde URL bulunuyor. Örnekler (kişisel bilgiler maskelendi, bağlantılar
tıklanamaz hâle getirildi):

- "Shipped: Your Amazon package with Old Spice High Endurance Deodorant … will be delivered Tue, May 24. Track at hxxp://a[.]co/<KOD>"
- "Your WhatsApp code: <KOD> You can also tap on this link to verify your phone: v.whatsapp[.]com/<KOD>"
- "Biometric authentication is enabled for Kotak Bank Mobile Banking App on <CİHAZ> for CRN <NO>. To report fraud, click kotak[.]com/fraud"
- "KFC is preparing your order, to be delivered between 12:50 PM and 1:00 PM. Track your food online or with the Grubhub app grubhub.app[.]link/sms"
- "100% of daily 1.50 GB data quota exhausted as on 28-Apr-22 19:30. Jio Number : <TELEFON> … click hxxp://tiny1.jio[.]com/HelpfulTips"

Bu, SmishX makalesinin de işaret ettiği zor alt küme. Makaleye göre bağlamsız GPT-4o URL'li 70 meşru
mesajda %71,4'te kalıyor; dış bağlamın asıl katkısı burada. Ancak makale bu alt küme için tam SmishX'in
sonucunu vermiyor, yalnızca 622 meşru mesajın tamamında %98,2 diyor. 622'nin 487'si UCI sohbeti olduğu
için o sayı ağırlıkla kolay örneklerden oluşuyor. Ağustos 2026'da SSRN'de yayımlanan ve SmishX'i birebir
yeniden üreten bir çalışma (Druker), kendi 283 mesajlık kümesinde SmishX'in özgüllüğünü (meşruları doğru
bilme oranı) %67,6 olarak raporluyor. Bu çalışmanın yalnızca özeti okundu; sayı **doğrulanmadı**, ama
bulgumuzla aynı yönde.

## 6. Bulgu 4: Başka setlerde de benzer tablo

![Setler arası ısı haritası](../eval/sonuclar/ingilizce/gorseller/f4_setler_arasi_isi_haritasi.png)

SmishX'in tamamıyla eğitilen modeller (dengeli doğruluk; SP24 sütununda yalnızca duyarlılık):

| Test kümesi | n | URL kuralı | Biçim | NB | LR | SVM |
|---|---|---|---|---|---|---|
| UCI 2011 (SmishX'te yok) | 4.574 | %58,3 | %84,7 | %78,9 | %76,9 | %82,4 |
| Mendeley (SmishX ve UCI'de yok) | 724 | %65,4 | %85,9 | %78,4 | %75,8 | %79,5 |
| SP24 İngilizce (SmishX'te yok), yalnız zararlı | 4.911 | %99,7 | %96,5 | %91,9 | %93,1 | %93,3 |

UCI ve Mendeley'de meşru doğruluğu %99'un üstünde, yani model eski sohbet mesajlarını tanıyor. Kaçan
taraf eski dönem zararlılar: LR, UCI'nin 2011 spam'lerinin yalnızca %53,9'unu, Mendeley'in smishing
mesajlarının %59,3'ünü yakalıyor. Kaçanların çoğunda URL yok, bir telefon numarası var ("U have WoN £100
of Gift Vouchers … call now <TELEFON>", "ATM BLOCK: … To Activate call customer care <TELEFON>").
Kısacası model "URL'li ve güncel görünen = zararlı, eski üslup = meşru" kuralını öğrenmiş; dönem değişince
her iki yönde de yanılıyor. SP24'te yüksek görünen yakalama oranı da aynı kuraldan geliyor: SP24'ün
İngilizce mesajlarının %99,4'ünde URL var.

## 7. Bulgu 5: Yerel LLM (eğitimsiz) aynı tuzağa düşüyor mu?

Kurulum: SmishX'in tespit talimatı (`main.py`) aynen, model yerel qwen3:8b (Ollama, Q4_K_M), sıcaklık 0,
dış bağlam yok. Bu, makaledeki "bağlamsız" koşulun yerel karşılığıdır; GPT-4o ile aynı sonucu vermesi
beklenmez. SmishX kodu bağlam yokken talimata "No URL in the SMS" ekliyor; mesajda URL varken bu yanlış
bilgi olacağı için eklenmedi. 1.179 öncelikli mesajın (179 + 400 + 300 + 300) ve SmishX'in geri kalanındaki 848 tekil
mesajın hepsi (toplam 2.027) işlendi; mesaj başına ortalama 10–20 saniye sürdü. Yanıtlardan 10'unda
JSON biçimi bozuktu; SmishX kodundaki gibi bunlar "zararlı" sayıldı.

ML ile karşılaştırma aynı mesajlarda yapıldı; fark kesin McNemar testiyle sınandı (yalnızca birinin doğru
bildiği mesaj sayıları). ML sütununda LR var; NB ve SVM sonuçları aynı yönde
(`eval/sonuclar/ingilizce/d5_llm_ml_eslesik_qwen3_8b.csv`).

| Test kümesi | n | LLM dengeli (%95 GA) | LLM meşru | LLM zararlı | LR dengeli | Yalnız LLM doğru / yalnız LR doğru | McNemar p |
|---|---|---|---|---|---|---|---|
| SmishX içi (kaynak dışı olmayan) | 848 | %96,4 (95,0–97,6) | %96,7 | %96,0 | %98,2 | 8 / 26 | 0,003 |
| SmishX kaynak dışı | 179 | %82,8 (76,3–88,8) | %67,2 | %98,3 | %63,0 | 31 / 8 | < 0,001 |
| UCI 2011 örneklemi | 400 | %91,0 (88,3–93,8) | %98,5 | %83,5 | %78,5 | 59 / 9 | < 0,001 |
| Mendeley örneklemi | 300 | %93,0 (90,5–95,2) | %100 | %86,0 | %77,5 | 69 / 7 | < 0,001 |
| SP24 örneklemi (yalnız zararlı) | 300 | — | — | %98,3 (97,0–99,7) | %93,7 duyarlılık | 19 / 5 | 0,007 |

SmishX içinde LR, kaynak dışı test kümelerinin hepsinde LLM öne geçiyor. Bu, Bölüm 5'teki düşüşün asıl
olarak öğrenilmiş bir kestirmeden geldiğini doğruluyor: hiç eğitilmemiş bir model SmishX'in kaynak
yapısını öğrenemez, dolayısıyla onun kaynak dışındaki düşüşü yalnızca mesajların zorluğunu yansıtır.

LLM'in de düştüğü yer var: meşru doğruluğu SmishX içinde %96,7, kaynak dışında %67,2. Bu düşüş
kestirmeden değil, kaynak dışı meşru mesajların daha zor olmasından geliyor; SmishX'in raporladığı
%98,2'lik meşru doğruluğunun neden kolay örneklere dayandığını da gösteriyor. Makalede bağlamsız GPT-4o'nun
URL'li meşru mesajlardaki doğruluğu %71,4; Druker'in yeniden üretiminde tam SmishX'in özgüllüğü %67,6.
Bizim yerel modelimizin kaynak dışı meşru doğruluğu da bu aralıkta (%67,2). Kümeler farklı olduğundan bu
benzerlik yalnızca yön gösterir.

LLM'in yanlış işaretlediği 19 meşru mesajın 17'sinde bağlantı var: beşi Walmart kargo bildirimi
(`w-mt.co`), ikisi Amazon (`a.co`), diğerleri `bit.ly`, Zoom, Kotak gibi bağlantılar. Modelin 19
gerekçesinin hepsi URL'den söz ediyor, 16'sı açıkça "kısaltılmış URL" diyor; birçoğu mesajın meşru bir
bildirime benzediğini kabul edip yine de bağlantı yüzünden zararlı diyor. İki mesajın metni SmishX'in
kendi dosyasında bozuk kodlanmış (İbranice ve Rusça metinler iki kez UTF-8'e çevrilmiş); model bunları
okuyamıyor. UCI'de kaçırdığı 33 spam'in yalnızca
ikisinde URL var; çoğu 2000'lerin ücretli hat ve "bizi arayın" reklamları.

İki uyarı. Birincisi, eğitim verisi sızıntısı: UCI 2011'den beri, SP24 Mayıs 2024'ten beri herkese
açık. qwen3'ün bu mesajları eğitimde görmüş olması mümkün ve bu UCI, Mendeley ve SP24 sonuçlarını
şişirebilir. Kaynak dışı küme ise incelediğimiz üç açık sette bulunmadığı için sızıntıdan en az etkilenmesi
beklenen kümedir (başka bir açık sette bulunup bulunmadığı **doğrulanmadı**). İkincisi, bu bir 8B modeldir; GPT-4o ile aynı deney yapılmadı.

## 8. Bulgu 6: Türkçede de aynı tuzak

![Türkçe](../eval/sonuclar/ingilizce/gorseller/f5_turkce_koken.png)

Hazır Türkçe setleri birleştirerek veri seti kuran birinin elde edeceği küme denendi: meşru =
TurkishSMSCollection "Normal" (2015–16 gerçek, URL oranı %0), oltalama = Oltanom train (sentetik,
URL oranı %85,5). Karşılaştırma için meşru ve oltalamanın aynı üreticiden geldiği Oltanom train kullanıldı.
Test kümeleri aynı: Oltanom testinin güncel meşru mesajları (563, zor negatifler), eğitimde geçmeyen
şablonlarla oltalama (182) ve IMC25'in gerçek Türkçe kullanıcı bildirimleri (88).

| TF-IDF + LR | Kendi içinde ÇD | Güncel meşru | Yeni şablon oltalama | Gerçek bildirim (IMC25) |
|---|---|---|---|---|
| Karışık köken | %100 | %47,4 (43,2–51,7) | %73,6 | %34,1 (25,0–44,3) |
| Aynı köken | %100 | %84,5 (81,3–87,6) | %76,4 | %71,6 (62,5–81,8) |

İki eğitim kümesi kendi içinde ayırt edilemiyor: ikisi de %100. Fark yalnızca dışarıda görünüyor:
karışık kökenli model güncel meşru mesajların yarısından fazlasını oltalama sayıyor ve gerçek
bildirimlerin üçte ikisini kaçırıyor. Naive Bayes'te durum daha da uç: güncel meşru mesajların yalnızca
%10,3'ü doğru. IMC25'te URL'ler `<URL>` diye maskeli olduğu için yer tutucu bir adresle değiştirildi;
markalar da maskeli. IMC25'in 95 satırının 13'ü "spam" türünde; SmishX'in eşlemesine uyularak hepsi
zararlı sayıldı.

## 9. Literatürdeki yeri

Bulgunun genel biçimi bilinen bir sorun ve makalede bu açıkça söylenmeli. Arp vd. (USENIX Security 2022)
güvenlikte ML'in on hatasını sayarken "örnekleme yanlılığı" ve "sahte ilişkiler" başlıklarında tam bu
durumu anlatıyor: farklı kaynaklardan gelen zararlı ve zararsız örnekler istenmeyen kestirmeler yaratır.
Pendlebury vd.'nin TESSERACT çalışması (USENIX Security 2019) aynı sorunu zararlı yazılımda zaman ekseninde
göstermiş. SMS tarafında SpamDam (arXiv 2404.09481, 2024) UCI ile eğitilen bir modelin duyarlılığının 2018–2023
spam'inde %80'in altına indiğini (yalnızca arama özeti okundu), Marchal ve Asokan (CSET 2018) oltalama sayfalarında rastgele bölmenin
başarıyı şişirdiğini bildirmiş. 2026'da e-posta ve web sitesi oltalaması için de benzer setler arası
çalışmalar yayımlanmış; örneğin PhiUSIIL web sitesi setinde meşru URL'lerin ana sayfa olmasından doğan
bir kestirmeyle tek bir kuralın %99,68 doğruluğa ulaştığı gösterilmiş (yalnızca arama özeti okundu).

Bu çalışmayı ayıran noktalar şunlar:

1. Kestirmenin, yakın tarihli bir **LLM ajanı çalışmasının kendi veri setinde**
   gösterilmesi. Taradığımız kaynaklarda SmishX setinin kökenini inceleyen bir çalışma bulunamadı.
   SmishX setini kullanan iki çalışma var (arXiv 2607.11707, etiketleri yeniden denetlemiş; Druker, SSRN
   2026, yeniden üretmiş), ikisi de köken sorununu ele almıyor; ikisinin de yalnızca özetleri okundu.
2. Kaynak dışı testin aynı setin kendi etiketleriyle yapılması. Test, başka bir setin farklı etiket
   tanımına değil, aynı etiketleyicinin kararlarına dayanıyor; bu da düşüşü etiket farkına bağlama
   itirazını zayıflatıyor.
3. Aynı tasarımın Türkçede tekrarlanması ve Türkçe veri seti için somut kurallara çevrilmesi.

İlgili diğer çalışmalar: KorSmishing Explainer (Lee ve Han, EMNLP 2024 Industry) Korece için LLM tabanlı
açıklamalı tespit yapıyor; "Default Zero-Shot LLM APIs Over-Flag Indian Financial SMS" (ACL GroundLM 2026)
eğitimsiz LLM'lerin meşru Hint banka SMS'lerini fazla işaretlediğini gösteriyor. Kaynak dışı testimizde
yanlış işaretlenen meşru mesajların bir kısmı da Hint banka ve operatör bildirimleri. Bu iki çalışmanın da
yalnızca özetleri okundu.

## 10. Akademik çalışma önerisi

**Çalışma başlığı önerisi:** "Kaynak karışıklığı smishing değerlendirmesini nasıl şişiriyor: SmishX
setinde setler arası bir inceleme ve Türkçe veri seti için tasarım kuralları"

**Araştırma soruları**
- AS1: SmishX setinde sınıf etiketi ile mesajın kaynağı ve dönemi ne ölçüde örtüşüyor?
- AS2: Bu örtüşme, rastgele bölmeyle ölçülen başarıyı ne kadar şişiriyor?
- AS3: Eğitimsiz bir LLM bu şişmeden etkileniyor mu, yoksa yalnızca eğitilen modeller mi? (İlk yanıt:
  kestirme eğitilen modelleri vuruyor; LLM'in düşüşü daha küçük ve zorluktan kaynaklanıyor.)
- AS4: Aynı tuzak Türkçe hazır setleri birleştirince de kuruluyor mu?

**Önerilen katkı cümlesi:** SmishX setinin meşru mesajlarının %78'inin 2011 UCI'den, zararlılarının
%66'sının 2022–23 SP24'ten geldiğini gösteriyoruz; kaynak dışı testte üç metin sınıflandırıcısının
(NB, LR, SVM) dengeli doğruluğu %97–98'den %63–65'e iniyor, eğitimsiz yerel bir LLM ise %83'te kalıyor.
Kalan hataların neredeyse hepsi bağlantılı meşru bildirimlerde ve metnin ötesinde kanıt gerektiriyor.

**Türkçe veri setimiz için çıkan kurallar** (H2'ye doğrudan uygulanabilir)
1. Meşru ve oltalama mesajları aynı dönemden toplanmalı. 2015–16 TurkishSMSCollection, 2026 oltalamasının
   karşısına meşru sınıf olarak konmamalı.
2. Meşru sınıfta URL'li güncel kurum bildirimleri (kargo takibi, OTP, banka uyarısı) bulunmalı. Bu örnekler
   olmadan "URL varsa oltalama" kuralı yüksek puan alır.
3. Her mesaja kaynak alanı (`source_type`) yazılmalı ve en az bir test kaynağa göre ayrılmalı.
4. Raporlarda rastgele bölmenin yanında kaynak dışı sonuç ve "URL kuralı" referansı birlikte verilmeli.
5. Projenin üçlü tasarımı (her örnekte URL ve sayfa var) bu kestirmeyi kendiliğinden kapatıyor. Asıl soru
   "URL var mı?" değil, "URL ve sayfa mesajın iddia ettiği kurumla tutarlı mı?" Bu, çelişki tespitinin
   neden gerekli olduğunun sayısal gerekçesi.

**Olası yayın yerleri** (son tarihler ve kapsam **doğrulanmadı**, başvurmadan önce kontrol edilmeli):
ISDFS (International Symposium on Digital Forensics and Security; adli bilişim odağı nedeniyle uygun),
UBMK, APWG eCrime. Kısa bir "değerlendirme yöntemi" bildirisi olarak
ya da Türkçe veri seti makalesinin bir bölümü olarak yazılabilir.

**Yayından önce eksikler**
- GPT-4o ile bağlamsız koşulun 179 kaynak dışı mesajda çalıştırılması (tahmini maliyet birkaç dolar,
  **doğrulanmadı**); ikinci bir yerel modelle (ör. farklı bir aile) tekrar.
- LLM'in hatalı 17 bağlantılı meşru mesajı için yalnızca alan adı bilgisi (kısaltıcı mı, markanın kendi
  alanı mı) eklenince kararın değişip değişmediğinin sınanması. Bu, "metin + bağlantı" katkısını
  sayfaları açmadan ölçmenin en ucuz yolu.
- 179 kaynak dışı mesajın ve SP24'le çakışan 16 meşru mesajın ikinci bir kişi tarafından etiket kontrolü.
- SmishX'in meşru mesajları aldığı Kaggle setinin bulunup köken tablosuna eklenmesi.
- Druker (2026) ve arXiv 2607.11707'nin tam metinlerinin okunması.

## 11. Sınırlılıklar

- Köken, metnin URL ve rakamlar çıkarıldıktan sonra birebir eşleşmesiyle belirlendi. Yakın kopyalar
  ayrıca denetlendi (Bölüm 5); 0,7 benzerlik eşiğiyle çıkarılınca da sonuç değişmiyor. Ancak SmishX'in
  kendi Kaggle kaynağına bakılmadığı için o kaynaktan gelen kopyalar denetlenemedi.
- Kaynak dışı küme küçük (179 tekil mesaj, 58 meşru). Güven aralıkları buna göre geniş, ama rastgele
  bölmeyle arada çakışma yok.
- Kaynak dışı meşru mesajların önemli bir kısmı Hindistan'daki hizmetlerden (Jio, Kotak, ICICI, KFC
  şubeleri). Makaleye göre meşru mesajlar Kaggle'daki bir setten, Mishra ile Soni'nin setinden ve
  araştırmacıların kişisel arşivinden (22 mesaj) geliyor. Kaggle setine bakılmadı; kaynak dışı
  mesajların bir kısmı oradan geliyor olabilir. Bu durumda "kaynak dışı" küme aslında "Kaggle ve kişisel
  arşiv" kaynağıdır ve bulgu yine geçerlidir: modeller bu kaynağı eğitimde görmeden sınanmış olur.
- Makaleye göre SmishX'e yalnızca URL'si toplandığı sırada çalışan mesajlar alınmış. Bu ölçüt meşru
  mesajlarda URL oranını düşürmüş olabilir: URL'si ölmüş eski bir meşru mesaj sete giremiyor.
- ML modellerinin hiperparametreleri sabit tutuldu, ayar araması yapılmadı. Daha güçlü modellerin
  (BERT vb.) aynı düşüşü gösterip göstermediği sınanmadı.
- LLM tek bir küçük modelle (qwen3:8b, 4 bit nicemleme) ve tek bir talimatla denendi; sonuçlar talimata
  duyarlı olabilir. Eğitim verisi sızıntısı dışlanamıyor (Bölüm 7).
- SmishX'in tam hattı (dış bağlamla) çalıştırılamadı. "SmishX de kaynak dışında düşer" denemez; yalnızca
  "SmishX'in raporladığı başarı ağırlıkla kolay örneklerden oluşuyor" denebilir.
- Türkçe deneyde oltalama tarafı sentetik (Oltanom); gerçek oltalama yalnızca 88 IMC25 mesajı.

## 12. Dosyalar ve tekrar üretme

| Ne | Nerede |
|---|---|
| Kod | `eval/ingilizce/` (`veri.py`, `deney_ml.py`, `deney_yakin_kopya.py`, `deney_llm.py`, `deney_turkce.py`, `cizim.py`) |
| Toplu sonuçlar (git'te) | `eval/sonuclar/ingilizce/*.csv`, `ozet.json` |
| Görseller | `eval/sonuclar/ingilizce/gorseller/f1…f5*.png` |
| Mesaj başına tahminler (ham metin, git dışı) | `data/sonuclar_ingilizce/` |
| Veri ve SHA-256 | `data/external/{smishx,sp24,uci_smsspam,mendeley}/`, `data/external/KAYNAKLAR.sha256` |

```
uv run python -m eval.ingilizce.deney_ml        # D1–D4, ~1 dk
uv run python -m eval.ingilizce.deney_yakin_kopya   # D4 yakın kopya denetimi, ~1 dk
uv run python -m eval.ingilizce.deney_turkce    # D6, ~1 dk
uv run python -m eval.ingilizce.deney_llm calistir   # D5, mesaj başına ~20 sn (Ollama + qwen3:8b)
uv run python -m eval.ingilizce.deney_llm olc
uv run python -m eval.ingilizce.cizim
```

Tohum: 20261213. Ortam: Apple M5, 16 GB, Python 3.13, scikit-learn 1.10, Ollama 0.40.19.

## Kaynaklar

- Y. Wang vd., "Can you walk me through it? Explainable SMS phishing detection using LLM-based agents," SOUPS 2025.
- A. Nahapetyan, S. Prasad, K. Childs, A. Oest, Y. Ladwig, A. Kapravelos ve B. Reaves, "On SMS phishing tactics and infrastructure," IEEE S&P 2024. Veri: github.com/wspr-ncsu/sms-phishing
- T. A. Almeida, J. M. G. Hidalgo ve A. Yamakami, "Contributions to the study of SMS spam filtering," DocEng 2011 (UCI SMS Spam Collection).
- S. Mishra ve D. Soni, "SMS phishing dataset for machine learning and pattern recognition," SoCPaR 2022; veri: Mendeley Data, doi: 10.17632/f45bkkt8pr.1
- D. Arp vd., "Dos and don'ts of machine learning in computer security," USENIX Security 2022.
- F. Pendlebury vd., "TESSERACT: Eliminating experimental bias in malware classification across space and time," USENIX Security 2019.
- "SpamDam: Towards privacy-preserving and adversary-resistant SMS spam detection," arXiv 2404.09481, 2024 (yazarlar doğrulanmadı; yalnızca arama özeti okundu).
- S. Marchal ve N. Asokan, "On designing and evaluating phishing webpage detection techniques for the real world," CSET 2018.
- M. Salman vd., "SpaLLM-Guard: Pairing SMS spam detection using open-source and commercial LLMs," arXiv 2501.04985, 2025.
- Y. Lee ve D. Han, "KorSmishing Explainer: A Korean-centric LLM-based framework for smishing detection and explanation generation," EMNLP 2024 Industry Track (yalnızca özet okundu).
- D. Druker, "Verified-source evidence for LLM-based smishing detection: A reproducible extension and evaluation of SmishX," SSRN, 2026 (yalnızca özet okundu).
- "An explainable agentic system for detection of conversational scams with summary-based memory," arXiv 2607.11707, 2026 (yalnızca parçalar okundu).
- "Default zero-shot LLM APIs over-flag Indian financial SMS," ACL GroundLM 2026 (yalnızca parçalar okundu).
- Oltanom (Hugging Face, CC BY 4.0); IMC25: S. Agarwal, A. Papasavva, G. Suarez-Tangil ve M. Vasek, "Fishing for smishing: Understanding SMS phishing infrastructure and strategies by mining public user reports," IMC 2025, doi: 10.1145/3730567.3764431; TurkishSMSCollection: O. Karasoy ve S. Ballı, 2021.
