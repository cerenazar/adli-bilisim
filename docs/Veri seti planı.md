# Türkçe veri seti planı: Zenodo setinden daha iyi bir set (14.12.2026)

Hocanın yönlendirmesi: projenin özgünlüğü **veri setinin kendisi**. Ölçüt, yurt dışındaki setlerin (SmishX,
IMC25, SP24) kalitesi ve Türkçedeki en yeni set olan Zenodo setinden daha iyi olmak.
Teslime yaklaşık 20 gün var (14.12.2026 → ~03.01.2027).

## 1. Karşılaştırılan set: Zenodo 10.5281/zenodo.23374309

Özhan (Tekirdağ Namık Kemal Üniversitesi), Ekim 2026, CC BY 4.0, dosyalar erişim izniyle.
Bilgiler kaydın açıklamasından; veriye henüz erişmedik.

- 5.871 SMS: 3.129 meşru, 2.600 spam, **142 oltalama**. Mesaj başına 9 ikna tekniği etiketi (Gemini 2.5
  Flash), 500 mesajda insan altın standardı (kappa 0,913).
- Yeni toplanan: 944 meşru, 192 spam, 142 oltalama. Gerisi 2015–16 TurkishSMSCollection.
- **Zayıflık (açıklamadaki sayılardan hesaplandı, veride ölçülmedi):** oltalamanın %100'ü yeni, meşrunun %70'i
  ve spam'in %93'ü 2015–16'dan. SmishX'te gösterdiğimiz kaynak karışıklığının aynısı olabilir. Mesajlarda tarih
  ve gönderici yok, kullanıcı bunu denetleyemez.
- Bağlantının sayfası, kurum taklidi etiketi, kaynak bilgisi yok.

Makalede rakip değil **tamamlayıcı** olarak anılır: onlar mesaj dilindeki ikna tekniklerine, biz mesaj,
bağlantı ve sayfa arasındaki tutarsızlığa bakıyoruz.

## 2. Hedef: kalite kartı

Her satır ölçülebilir. Teslimde bu tablo doldurulup raporlanacak.

| # | Ölçüt | Zenodo | Bizim hedef | Şu an (14.12) |
|---|---|---|---|---|
| K1 | Gerçek oltalama mesajı (sentetik hariç) | 142 | **≥ 150** | 126 (15.12: 77 IMC25 maskeli, 34 Şikayetvar, 7 forum, 5 haber, 3 Bulwark); gerçek alan adı yalnızca 12 tanesinde |
| K2 | Oltalama üçlüsü (mesaj + bağlantı + sayfa, SHA-256) | 0 | **≥ 150** | 100 (20.12: 34 A sentetik, 66 C gerçek) + 83 meşru M üçlüsü = 183 |
| K3 | Gerçek mesajın kendi bağlantısının canlı sayfası (A düzeyi gerçek) | 0 | **≥ 20** | 0 |
| K4 | Bağlantılı meşru mesaj, 2024–2026 | bilinmiyor | **≥ 100** | 85 (Bulwark) |
| K5 | Meşru üçlü (meşru mesaj + alan adı + resmî sayfa) | 0 | **≥ 80** | 0 |
| K6 | Bahis sınıfı | yok | ≥ 100 | 125 (Bulwark) |
| K7 | Mesaj başına ay + kaynak türü | yok | %100 | %100 toplama ayı; IMC25'te mesajın görüldüğü ay çoğunlukla bilinmiyor |
| K8 | Kaynak türü sayısı (her sınıfta) | — | oltalamada ≥ 3, meşruda ≥ 2 | oltalama 5, meşru 5 (Bulwark 192, Şikayetvar 12, haber 5, forum 3, diğer 1): hedef tutuyor ama meşru hâlâ %90 Bulwark; bahiste Bulwark dışı 2 kayıt (Şikayetvar) |
| K9 | **Kaynak kestirmesi testi:** yalnızca "kaynak" ve "ay" bilgisiyle sınıf tahmini | yapılamaz | dengeli doğruluk raporlanır, şans düzeyine yakın olmalı | **0,939** (15.12; yalnızca kaynakla, oltalama/meşru; ilk ölçüm 0,984) → kaynak sınıfı hâlâ ele veriyor; IMC25'te meşru olmadığı için veriyle tam kapanamaz. Karışık kaynaklarda "bağlantı var mı" tek başına 0,925 |
| K10 | İkinci etiketleyici, Cohen's kappa | 0,913 (500 mesaj) | örneklerin ≥ %20'si, kappa raporlanır | yok |
| K11 | Etiket kaynağı her kayıtta (insan / otomatik öneri / dış set) | — | %100 | var |
| K12 | Maskeleme + delil bütünlüğü (SHA-256, UTC) | adlar maskeli | var, takma adlı telefon | var |

**20.12.2026 durumu:** K1 158 (IMC25 77, Şikayetvar 68, forum 5, haber 5, Bulwark 3; gerçek alan adı yalnızca
18'inde) ✓ · K2 100 (34 A sentetik, 66 C gerçek; f ve g kurallarıyla) · K3 0 · K4 83 bağlantılı meşru · K5 83 meşru üçlü (61'i sayfalı)
✓ · K6 138 ✓ · K8 meşru hâlâ %80 Bulwark · K9 0,892 · K10 örneklem hazır (131 mesaj,
`eval/ikinci_etiketleyici.py`, kılavuz `docs/Etiketleme kılavuzu.md`), etiketleyici bekleniyor.

K1, K3 ve K9 bizi Zenodo'dan ayıran asıl üç sayı. K9, İngilizce deneyin bize öğrettiği şeyi kendi setimize
uygulamak demek: setimizin aynı tuzağa düşmediğini sayıyla gösteririz.

## 3. Kaynaklar

| Sınıf | Kaynak | Not |
|---|---|---|
| Oltalama | X ve Şikayetvar ekran görüntüleri (asıl kaynak) | Bağlantı aynı gün izole yakalayıcıya verilir → A düzeyi şansı |
| Oltalama | IMC25 Türkçe satırları (77) | Marka ve bağlantı maskeli, yalnızca C düzeyi |
| Oltalama | Zenodo seti (142) | Erişim izni gerekiyor (Ceren'in hesabıyla). Tarih yok, ayrı raporlanır |
| Oltalama | Sentetik (34) | Ayrı etiketli, K1'e sayılmaz |
| Meşru | Bulwark Bench TR (193, 85'i bağlantılı) | Tek kişinin telefonu; etiketlerin 345/434'ü Claude önerisi + sahibin onayı |
| Meşru | Ceren'in telefonu (~15 bağlantılı) | İkinci kaynak; kaynağa göre ayrılmış test için gerekli |
| Bahis, reklam | Bulwark (125 bahis, 112 reklam) | |
| Sayfa | SGB API + izole yakalayıcı (588 canlı oltalama sayfası) | Darboğaz değil |

## 4. İş listesi (öncelik sırasıyla)

**Bu akşam**
1. ✅ CLAUDE.md'deki "hazır Türkçe oltalama seti yok" cümlesi düzeltildi.
2. ✅ Bulwark aktarıldı (`messages/bulwark_aktar.py`): 192 meşru, 125 bahis, 112 reklam, 4 oltalama.
   Maskeleme düzeltmesi: MERSİS numaraları artık kart sayılmıyor (Luhn + önek kontrolü).
3. ✅ Üçlü eşleştirici yalnızca oltalama sınıfını oltalama sayfalarıyla eşleştiriyor.
4. **Ekran görüntüsü hattı:** `messages/raw/ekran/` klasörü (GitHub'a gitmez). Görüntü → metne çevirme →
   maskeleme → kayıt (görüntü SHA-256) → bağlantı aynı gün yakalayıcı kuyruğuna.
5. **Kaynak kestirmesi testi (K9)** betiği: her ölçümde otomatik.

**1–3. gün**
6. Ceren: X/Şikayetvar'dan günde 10–15 ekran görüntüsü; ilk 3 günde verim ölçülür, K1 hedefi gerekirse düzeltilir.
7. Ceren: Zenodo erişim isteği; kendi telefonundan bağlantılı kurum SMS'leri (`kendi_telefon`).
8. Meşru üçlü kurucu (K5): meşru mesajdaki alan adı → marka tabanında resmî alan mı? → resmî sayfanın izole
   yakalaması. Bağlantıların yol kısmı maskeli olduğu için meşru üçlüler "aynı alan adının bugünkü sayfası"
   düzeyinde olur; bu ayrı bir eşleşme düzeyi olarak raporlanır.
9. Markaların kendi kısa bağlantı alanları (`trcll.im`, `hps.im`, `qnb.mn`, `dijital.li`…) marka tabanına
   "resmî kısaltıcı" olarak eklenir (iki kaynaktan doğrulanarak).

**4–12. gün**
10. Toplama sürer. 63 eşleşmemiş gerçek mesaj her gün yeni sayfalarla yeniden eşleştirilir.
11. İkinci etiketleyici (sınıftan biri): rastgele %20, bağımsız etiket, kappa (K10).
12. Bulwark etiketlerinin bizim tarafımızdan gözden geçirilmesi (özellikle Claude önerili 345).
13. Zenodo'ya erişim olursa: K9 testinin aynısı onların setinde (yeni/eski bilgisiyle sınıf tahmini).

**13–17. gün:** çelişki skoru (H3), referans modeller, kaynağa göre ayrılmış test, PDF rapor (H4).
**18–20. gün:** veri belgesi (datasheet), rapor, sunum.

## 5. Riskler

| Risk | Olasılık | B planı |
|---|---|---|
| X/Şikayetvar'dan yeterli gerçek mesaj çıkmaz (K1) | orta | Zenodo'nun 142 oltalaması ayrı kaynak olarak eklenir; hedef "gerçek ≥ 150, en az 3 kaynaktan" |
| Paylaşılan mesajların sayfaları çoktan kapanmış (K3) | yüksek | K3 küçük tutuldu (≥ 20); kapanmış olanlar B (urlscan) / C düzeyine düşer |
| Meşru sınıf tek kişiye dayanıyor | yüksek | Ceren'in telefonu ikinci kaynak; test kaynağa göre ayrılır |
| Bulwark etiketleri büyük ölçüde LLM önerisi | orta | Gözden geçirme + ikinci etiketleyici örneklemine dahil |
| Zenodo erişimi gelmez | orta | Karşılaştırma açıklamadaki sayılarla, "ölçülmedi" notuyla yapılır |

## 6. Toplama günlüğü: 14.12.2026 gecesi

**Mesaj toplama (arama motoru dizini).** Şikayetvar, Ekşi Sözlük ve haber sitelerinden şikâyetçinin tırnak içinde
aktardığı 37 SMS alındı (`messages/metin_aktar.py`). Gerçek oltalama 85 → 122. Kaynak sitelere doğrudan istek
gönderilmedi; Şikayetvar sayfalarının tam metnini çekme isteği otomatik izin denetiminde reddedildi ve yeniden
denenmedi.
- 19 kısmi alıntı (arama özeti kesiyor); dönem: ana 20, eski 1, tarihi bilinmeyen 16.
- Doygunluk: Şikayetvar birkaç baskın kampanyayı (HGS avukat, KGM hız ihlali, kargo adres, e-Devlet aidat
  iadesi) tekrar tekrar getiriyor. Aynı şablonun kopyaları eklenmedi; kampanya gruplaması hâlâ gerekli.
- Banka teması zayıf: Şikayetvar'daki banka dolandırıcılığı şikâyetlerinin çoğu telefon araması.
- Alınmayanlar: blog ve hukuk sitelerindeki "örnek sahte SMS" metinleri (çoğu uydurma ya da yer tutuculu),
  DMM ve kurum uyarılarındaki kalıp ifadeler (tam mesaj değil), parafrazlar.

**SGB araması (`collector/sgb_ara.py`).** API'nin belgelenmiş `q` parametresi parça eşleşmesi yapıyor. Ham
yanıtlar SHA-256 ve UTC zamanıyla kaydedildi, bulunan kayıtlar `sgb_kayit` tablosuna eklendi (2.654 → 35.055; yerel veritabanı önceden yalnızca 28.11.2026 sonrasını kapsıyordu).
- Şikâyetlerden çıkan 14 alan adının 9'u resmî listede: `btlym.xyz` (BP, 06.08.2025), `ngpmit.cc` (BP,
  01.05.2026), `jpgqmh.buzz` (BP), `htlgid.help` (BP), `sicilegm.org` (BP), `turkiye.gov.clskl.com` (PH),
  `uvnflb.homes` (PH), `takipmali.org` (PH), `kgm.izsmy.xyz` (PH). Listede olmayanlar: `tagwbd.help`,
  `kgmmgov.click`, `cutty.lol`, `destek-yardimim.com`, `qjqzeg.buzz`.
- Mesaj metninde alan adı geçen iki kayda `sgb_kanit` yazıldı (M0549, M0576): kaynaktan bağımsız etiket kanıtı.
- Marka sözcükleriyle arama (26 terim, terim başına en çok 3.000 kayıt). URL modülüyle markaya bağlanan alan
  adı sayıları (kısmi: yalnızca aranan terimler, bazıları 3.000'de kesildi): e-Devlet 6.755, Garanti 2.991,
  Ziraat 2.984, Yapı Kredi 2.164, PTT 2.081, Halkbank 1.537, İş Bankası 1.003, Akbank 943, VakıfBank 899,
  HGS 879, TOKİ 735, KGM 452, Yurtiçi 216. Yıllara dağılım kampanyaların zamanını gösteriyor (ör. TOKİ 2025'te
  563, KGM 2025–2026'da 363). Raporda "X markası N alan adıyla taklit ediliyor" biçiminde kullanılabilir;
  "tüm liste" sayısı değildir.

**Olumsuz bulgu.** SP'24 (Nahapetyan vd., IEEE S&P 2024, 68.029 mesaj) setinde Türkçe mesaj yok (`+90` alıcı 0;
Türkçe sanılan satırlar İsveççe ve Almanca).

**Eşleşme darboğazı (eşleşmeyen 86 gerçek mesaj).**
- 50 mesajda iddia edilen marka otomatik bulunmuyor. Bir kısmı gerçekten markasız ("Siparişiniz teslim
  edilemedi…"); bir kısmında marka var ama metin modülü tanımıyor: "Karayolları" zayıf sözcük olduğu için tek
  başına iddia üretmiyor (tasarım kararı), "e -d. E. V. L. E. T" aralıklı yazım kalıbına uymuyor, Petrol Ofisi
  marka tabanında yok. Çözüm: iddia edilen marka için insan etiketi (aşağıda).
- 24 mesajda aynı markanın sayfası var ama tema farklı; 12 mesajın markasında (HGS 6, Vodafone 3, VakıfBank 2,
  Paribu 1) hiç sayfa yok.
- Gerçek mesajlarda gerçek alan adı yalnızca 3 tane (IMC25 maskeli, Şikayetvar bağlantıyı siliyor). A/B düzeyi
  için bağlantıyı tam gösteren kaynak gerekiyor: X ekran görüntüleri ve kişisel telefon.

**Kod düzeltmesi.** URL modülü, PSL'deki joker özel uzantılarda (`*.localto.net`) çöküyordu
(`edevlet.localto.net`). Düzeltildi, test eklendi. `test_url_kalibi_dogrusal_surede` yüksek sistem yükünde
2 sn sınırını aşıyor; değişiklikten önceki kodda da aynı süre ölçüldü (gerileme değil).

**Kurum teyidi (döngü 1).** KGM'nin 2065 numaralı "Kamuoyunun Dikkatine" duyurusu (30.04.2026, kgm.gov.tr)
`kgm.htlgid.help` ve `kgm.ngpmit.cc` adreslerini sahte diye anıyor; ikisi SGB listesinde de var. Kurum
duyurularında adı geçen alan adları `messages/kurum_teyitleri.json` dosyasında tutuluyor; aktarıcı eşleşen
mesaja `kurum_kanit` yazıyor (şimdilik M0576: SGB + KGM, iki bağımsız resmî kanıt). Alınmayan: bağlantısız
"evraklarınız iletilemedi, arayın" mesajı (URL yok, gönderen büro adı gerçek bir kişiye ait olabilir).

**K9 ilk ölçüm (döngü 2, 15.12.2026 gecesi).** `eval/kaynak_kestirmesi.py` (karar ağacı, 5 kat, dengeli
doğruluk, metne bakmadan). Oltalama/meşru ayrımında yalnızca kaynak türüyle **0,984**; meşrunun tamamı Bulwark'tan,
oltalamanın 118/122'si Bulwark dışından. Mesaj ayıyla 0,928 (oltalamada ay çoğunlukla bilinmiyor). Ham
`toplama_ayi` alanı 0,924: Bulwark dışında aktarım günü yazıldığı için bir boru hattı izi, modele verilmemeli.
Dört sınıfta kaynak 0,49 (bahis/reklam/meşru aynı kaynaktan), ay 0,74.
Sonuç: Setin şu anki en büyük kalite sorunu bu. Bu hâliyle eğitilen model metni değil kaynağı öğrenebilir.
Çözüm yolu: meşru mesajı oltalamayla aynı kaynaklardan toplamak. Aktarıcı artık `"sinif": "mesru"` adayları
alıyor; Şikayetvar'dan kurumun kendi bildirimlerinin alıntıları eklendi (Yurtiçi 3, PTT 1). Bu dört
mesajla kaynak skoru 0,973'e indi. Ek önlem: değerlendirmede kaynağa göre ayrılmış test ve kaynak içi
karşılaştırma (Bulwark içinde 4 oltalama, Şikayetvar içinde meşru ↔ oltalama).
Dikkat: Şikayetvar meşru alıntıları kısa ve bağlantısız; uzunluk/bağlantı yeni bir kestirme olabilir, ölçülecek.

**Maskeleme düzeltmesi.** "907962092275 numaralı kargonuz" biçimindeki takip numarası (sözcük numaradan
sonra) kaçıyordu; `TAKIP_ONCE` kuralı eklendi (test var). Bulwark'ın sıfırlanmış yer tutucularına
dokunmaz. Etkilenen tek kayıt M0586 yerinde düzeltildi (kimlikler sayıyla verildiği için silinip
yeniden eklenmedi).

**Döngü 3.** Şikayetvar'dan 5 meşru alıntı daha (Aras 3, Ziraat 1, Turkcell 1); Şikayetvar meşru toplam 9.
K9 (yalnızca kaynak, oltalama/meşru) 0,984 → 0,961. Alınmayanlar: şikâyetçinin o bankayla ilişkisi
olmadığı "borcunuz ödenmemiştir" mesajları (sahte olabilir), bozuk ya da çok kısa parçalar. Takip
numarası maskesi "no'lu kargonuz" biçimini de kapsıyor. Elle yapılan maskeler (<AD>, para birimsiz
<TUTAR>) kayıtların `maskeler` listesine işlendi. Kestirmeyi şans düzeyine indirmek için Şikayetvar/Ekşi
kaynaklı meşru sayısının oltalama sayısına (≈ 40) yaklaşması gerekiyor.

**Döngü 4.** Şikayetvar "Kargo SMS Dolandırıcılığı › PTT sahte mesaj" listesinden 2 yeni PTT oltalama
alıntısı (biri shorturl.at bağlantılı, 2025), Ekşi'den 2 meşru banka harcama bildirimi (biri VakıfBank,
05.2021). Maskeleme: "279,99 tl" gibi küçük harfli para birimi yakalanmıyordu; TL/TRY artık büyük-küçük
harf duyarsız (test eklendi), kayıtlı meşru mesajlar yeniden tarandı, yalnızca M0597 etkilendi ve
`metin_ozeti` güncellendi (yeniden aktarımda yineleme çıkmadığı doğrulandı). K9 0,961 → 0,957.
Gözlem: IMC25'te meşru mesaj hiç yok (77 oltalama), yani "kaynak = imc25 → oltalama" kestirmesi veri
eklenerek kapanamaz. Değerlendirmede kaynak içi karşılaştırma (yalnızca iki sınıfın da bulunduğu
Şikayetvar/forum alt kümesi) ayrıca raporlanmalı. Bu, Ceren'in onayına sunulacak.

**Döngü 5: kampanya gruplaması ve bir etiket hatası.** `eval/kampanya_gruplari.py` eklendi (karakter
4-gram TF-IDF, kosinüs ≥ 0,80, bağlı bileşenler; bağlantı/rakam/maske normalleştirilir; 3 test). 564 gerçek
mesaj → 528 grup; 31 grup birden fazla mesaj içeriyor (67 mesaj: 39 oltalama, 10 meşru, 18 bahis). 0,80'de
sınıfı ya da kaynağı karışık grup yok; 0,60'ta 3 grup kaynak aşıyor (aynı HGS ve e-Devlet aidat kampanyası
hem IMC25'te hem Şikayetvar'da, Yurtiçi şablonu hem forumda hem Şikayetvar'da) ve 1 grup sınıf aşıyor.
Sınıf aşan grup bir **etiket hatasını** gösterdi: Bulwark r-0f37796412 (M0203) "devlet" kategorisinde,
açıklaması yalnızca "e"; metni ve bağlantısı (t.ly/pusulaco) Bulwark'ın kendisinin bahis dediği iki
kayıtla aynı. `bulwark_aktar.ETIKET_DUZELTMELERI` tablosuyla bahis yapıldı, kayda `etiket_duzeltmesi`
(kaynak etiketi + gerekçe) yazıldı, test eklendi. Bulwark gerçek oltalama 4 → 3, K1 124 → 123.
K9 0,957 → 0,961 (Bulwark'taki oltalama azaldığı için beklenen yönde). Üçlüler: C_gercek 36 → 39 (yeni
PTT mesajları), toplam 73, bütünlük 73/73. Öneri: referans modeller ve çelişki skoru GroupKFold ile
`kampanya_id` üzerinden değerlendirilsin. Bulwark M0232'de bir hukuk bürosu adı geçiyor (gerçek büro
olabilir); Ceren'e soruldu, dokunulmadı.

**Döngü 6: haberlerden resmî meşru SMS.** Yeni bir meşru kaynak: kurumun kendisinin gönderdiğini
doğruladığı, haberde tam metni aktarılan toplu SMS'ler. 4 kayıt (M0599–M0602): MSB "Yıldırım-2026
seferberlik tatbikatına görevlendirildiniz…" (15.05.2026, MSB açıklamasıyla doğrulandı; korkutucu
görünen zor negatif), Elazığ ve Giresun İl Emniyet müdürlüklerinin ruhsat sahiplerine SMS'leri, Emniyet'in
dolandırıcılık uyarı SMS'i (AA, eski). Alınmayan: bir hukuk bürosu blogundaki "yoklama kaçağı" SMS'i
(kurum doğrulaması yok). Haber kaynağı artık iki sınıfta da var (4 oltalama, 4 meşru); K8 meşru kaynak
türü 4. K9 0,961 → **0,952**. Maskeleme hatası: "Sayın Ruhsat Sahibi" ad sanılıp <AD> yapılıyordu;
`AD_DEGIL` listesine ruhsat, personel, öğrenci, yolcu eklendi (test), M0600 yerinde düzeltildi.
Kampanya grupları: 568 mesaj → 532 grup, sınıf ya da kaynak karışık grup yok.

**Döngü 7.** Haber ve kurum duyurularından 3 kayıt daha. Meşru: AFAD'ın 12.11.2022 deprem tatbikatı
SMS'i (metni AFAD Başkanı önceden duyurdu; gönderilen metinle birebir aynı olduğu doğrulanmadı) ve AFAD'ın
kendi sitesinde aktardığı İKAS yağış uyarısı (10 Ağustos, yıl okunamadı; kaynak türü şemada "kurum"
olmadığı için `diger`). Oltalama: SGK'nın 19.03.2026'da sahte ilan ettiği "Bayram ikramiyeniz
tanımlandı…" mesajı. Metinde marka geçmediği için iddia edilen marka (SGK) kurum açıklamasından elle
girildi (`etiket_kaynagi: kurum_aciklamasi`). Alınmayanlar: AFAD'ın hücre yayını (CMAS) "hayati uyarı"
bildirimi (SMS değil), kaynağı belirsiz AFAD yağış metinleri, bir blogdaki "bit.ly/sgk-borc" örneği
(anekdot). K9 0,952 → **0,947**. Kampanya grupları: 571 mesaj → 535 grup, karışık grup yok. Not: `diger`
kaynağında şu an yalnızca 1 meşru kayıt var, yani yeni bir saf kaynak; büyürse K9'da izlenmeli.

**Döngü 8: biçim kestirmesi ölçüldü.** K9 betiğine `bicim` takımı eklendi (uzunluk kovası, bağlantı var
mı, alıntı tam/kısmi; içerik yok; test eklendi). İkili (n=333): bicim 0,713, kaynak+bicim 0,979. Asıl
bulgu iki sınıfın da bulunduğu kaynaklarda (Şikayetvar + forum + haber + diğer, n=61: 44 oltalama, 17
meşru): **yalnızca "bağlantı var mı" 0,925**, uzunluk 0,338 (kestirme değil), alıntı türü 0,592. Meşru
alıntıların 16/17'si bağlantısız, oltalamanın 40/44'ü bağlantılı. Bulwark içinde bağlantı kestirme değil
(meşruların 85/193'ü bağlantılı). Sonuç: kısa alıntı endişesi yersiz çıktı, ama **bağlantısız meşru**
toplamak yeni bir kestirme kuruyor. Bundan sonra meşru toplamada öncelik resmî alan adlı bağlantı içeren
gerçek kurum SMS'leri (aras.com.tr, yurticikargo.com, turkiye.gov.tr, ptt.gov.tr, banka alan adları).
Öteki tarafta bağlantısız oltalama (geri arama dolandırıcılığı) kurala göre alınmıyor; bu karar
kestirmeyi büyütüyor, Ceren'e soruldu.
Ek ipucu: Şikayetvar'daki bir şikâyette (12.05.2026) e-Devlet "kredi kartı aidatı iadesi" SMS'inin
bağlantısı `turkiye.gov.clskl.com` olarak geçiyor; alan adı SGB'de var (kayıt 1125510, 10.06.2026, PH).
Mesaj metni aktarılmadığı için kayıt eklenmedi. IMC25'teki maskeli "e-DEVLET … Kredi Kart Aidat"
mesajlarıyla aynı tema, C düzeyi eşleşme adayı. Sayfası yakalanmadı (izole ortam ve urlscan izni gerekiyor).
Haberlerden (Cumhuriyet, GZT, Aralık 2026) yeni tam metin çıkmadı. Kurum duyurularında sahte alan adı
listeleyen yine yalnızca KGM.

**Döngü 9 ve kapanış (15.12.2026 sabah).** Bağlantılı meşru SMS arandı (Şikayetvar'da kargo, e-Devlet,
pazar yeri alan adlarıyla; haberlerde UETS, MHRS). Sonuç yok: Şikayetvar özetleri bağlantıları
göstermiyor, haberler gerçek SMS metni yerine yalnızca tarif veriyor. Çıkan iki bağlantılı oltalama
(e-tebligat "Dosyanızın son günüdür…", "… ile biten elektronik takip numarası gecikmiş…") sette zaten
var olan kampanyaların kopyası olduğu için alınmadı. Döngü burada durduruldu: kalan darboğaz (bağlantılı
meşru mesaj, yani K4/K8/K9) açık kaynaklardan kapanmıyor. En güçlü kaynak Ceren'in kendi telefonundaki
kurum SMS'leri (`kendi_telefon` kaynak türü şemada hazır).

**Döngü 10: yalnızca metin modeli ve bölme biçimi (15.12.2026).** Forumlarda bağlantılı meşru SMS araması
yine boş döndü; bulunan iki oltalama (Yurtiçi "gonderim merkezine iade") sette zaten var. Bunun yerine
yalnızca metne bakan bir ölçüm yapıldı (harf 2–5 gram TF-IDF + lojistik regresyon, oltalama/meşru,
sentetik hariç; betik henüz depoya alınmadı):

| Düzen | n | makro-F1 | dengeli doğr. |
|---|---|---|---|
| Rastgele 5 kat | 333 | 0,971 | 0,965 |
| Kampanya gruplu 5 kat | 333 | 0,954 | 0,945 |
| Kampanya gruplu, `<URL>` silindi | 333 | 0,937 | 0,927 |
| Yalnızca karışık kaynaklar, gruplu | 61 | 0,887 | 0,853 |
| **Bulwark+IMC25 ile eğit → Şikayetvar/forum/haber/diğer ile test** | 61 | **0,313** | **0,545** |

Son satır asıl bulgu: başka kaynakla eğitilen model gerçek oltalamanın 40/44'ünü "meşru" dedi
(meşruların 17/17'si doğru). Yani yüksek skorlar büyük ölçüde kaynak üslubundan geliyor; İngilizce
SmishX deneyindeki tuzağın Türkçe karşılığı. İki somut neden ölçüldü:
1. IMC25 oltalamasının 68/77'sinde `<NAMED_ENTITY>` maske işareti var; başka hiçbir kaynakta yok.
   Model bu işareti "oltalama" diye öğreniyor.
2. Tema kayması: kargo/teslimat geçen mesaj IMC25'te 1/77, Şikayetvar'da 21/41, forumda 7/9,
   Bulwark meşrusunda 15/195. Model "kargo = meşru" öğreniyor, gerçek Türk oltalamasının yarısı kargo.
Öneriler (Ceren'in onayına): (a) değerlendirmede `<NAMED_ENTITY>` ve bizim maskelerimiz tek bir nötr
işarete indirgensin; (b) ana sonuç kaynaklar arası testle verilsin, rastgele bölme yalnızca ek olarak;
(c) IMC25'in tema dağılımı ayrı raporlansın. Kampanya gruplu bölme tek başına küçük fark yaratıyor
(0,971 → 0,954); asıl sızıntı kampanyadan değil kaynaktan.
Öneri (a) hemen sınandı: bütün maskeler ve URL'ler tek bir `<M>` işaretine indirilip küçük harfe
çevrilince kaynaklar arası dengeli doğruluk 0,545 → **0,659** (oltalama 14/44 doğru, meşru 17/17).
Maske ve URL tamamen silinince 0,465 (şans). Yani maske üslubu farkın bir kısmını açıklıyor, kalanı
tema ve kaynak kayması. Bunu kapatacak olan, bağlantılı meşru ve kargo dışı temalı gerçek oltalama
verisi; yöntem değil.

**Döngü 11: tema çeşitliliği için oltalama/dolandırıcılık araması (15.12.2026).** Eksik temalar hedeflendi
(trafik cezası, TOKİ, fatura iadesi, aidat iadesi, banka, operatör puanı, yatırım). Eklenenler:
- M0606 oltalama, Şikayetvar 19.08.2026: uzlaşma dosyası + `ebilgi.org/dosya07532` (gerçek alan adı; SGB'de yok).
  Alıcı adı `<AD>` yapıldı.
- M0610 oltalama, Şikayetvar 24.01.2026: "Yeni Evim" TOKİ/e-Devlet kampanyasının ikinci metni, `l24.im` kısaltıcı
  (yol kısmen yıldızlı). 11.01 sürümü zaten vardı; metinler farklı olduğu için kampanya grubu ayrı çıktı (eşik 0,8).
- M0607 meşru (zor örnek): Ziraat'in 08.06.2026 gecesi gönderdiği "telegram @ayyıldızteams … 1000000,00 TL
  harcamanız için şifre" SMS'i. Banka açıklaması (Hürriyet/Odatv tam metin): deneme başka bankanın sanal POS'undan,
  bildirimi bankanın sistemi göndermiş, kayıp yok. Mesaj oltalama değil; korkutucu ama bağlantısız, bilgi istemiyor.
- M0609 meşru: Güvence Hesabı trafik poliçesi hatırlatması (28.11.2024). Kurum duyurusu bu SMS'i doğruluyor.
  Plaka `<PLAKA>` yapıldı (elle; ekle.py'de plaka kuralı yok, sette başka plaka yok).
- M0608 bahis, Şikayetvar 22.02.2026: "30 gün yatır … vıp Bonus kazan … üye ol 1000 TL hediye". Bahiste ilk
  Bulwark dışı kayıt.
Kanıt olarak not edilenler (mesaj metni birebir olmadığı için kayıt yok): KGM hız ihlali kampanyasının
`jpgqmh.buzz` alan adı SGB'de (1115334, 08.05.2026, BP); `qjqzeg.buzz` ve `Tagwbd.` SGB'de yok; şikâyetteki
sahte e-Devlet sitesi `takipmali.org` şikâyetle aynı gün (24.10.2026) SGB'ye girmiş; SGB'de KGM taklidi
`.buzz` alan adları: kgmagov.buzz, kgm.ovefoj.buzz, kgm.ijugyf.buzz, kgm.iifkvg.buzz; ayrıca edevlet.buzz,
sgk-marmaranexis.buzz.
Gözlem: Şikayetvar'daki dolandırıcılık SMS'lerinin büyük çoğunluğu bağlantısız "hukuk bürosu / uzlaşma dosyası,
arayınız" mesajları (Dava/İcra kategorisinde binlerce şikâyet). Kural gereği alınmadı; Ceren'in kararı bekleniyor.
Sonra: 611 kayıt, gerçek oltalama 126, K9 0,943, 74 üçlü, kampanya gruplarında sınıf karışması yok, 162 test geçiyor.

**Döngü 12: /loop (1 saat), 15.12.2026.** Eklenenler:
- M0611 bahis, Şikayetvar 23.01.2026 ("Havale minimum limit 1.000 TL, Üye ol 1000 TL hediye … 800 milyon tl Jackpot").
- M0612 meşru (zor), Technopat: Tosla'nın "para transferi ve nakit çekim işlemleri … geçici bir süre kısıtlanacak"
  bildirimi. Meşruluk yalnızca forum yanıtlarına dayanıyor, kurum açıklaması bulunamadı (doğrulanmadı); tarih yok.
- M0613 meşru, **bağlantılı**, Şikayetvar "Kargo SMS Dolandırıcılığı" kategorisinden: Aras Kargo'nun dağıtım
  şablonu ("… kodlu kargonuzu anlık takip edin! … Takip ve teslimat seçenekleri için: <URL> KVKK: <URL> b016").
  Alıcı sahte sanmış; aynı şablon gerçek teslimat şikâyetlerinde de geçiyor ve Aras SSS'si SMS bağlantısıyla
  takip sunduğunu yazıyor. Bulwark dışından gelen ilk bağlantılı meşru; tam da K9'un "bağlantı varsa oltalama"
  kestirmesine karşı örnek. Bağlantının alan adı Şikayetvar'da kırpıldığı için <URL>.
Kanıt notları (kayıt yok, metin birebir değil):
- `uvnflb.homes` (KGM "etc borç bildirimi", şikâyet 28.01.2026) SGB'de 1074538, PH, **aynı gün** listelenmiş.
- HGS "avukat" kampanyasının `btlym.xyz` adresi SGB'de 982308 (BP, 06.08.2025); M0549'da zaten var.
- Hukuk bürosu dolandırıcılığının bağlantı ayağı: Şikayetvar'da SMS bağlantısız, ama aranınca kurban sahte
  e-Devlet sayfasına yönlendiriliyor (`takipmali.org`, `kurumadliye.org`, `maliyesicil.org`; ilki SGB'de).
  Yerel SGB tablosunda 2026'da alan adında maliye/adliye/mahkeme/uyap/sicil/icra/dosya/uzlaş/tebligat/hukuk/dava
  geçen 64 kayıt var, 48'i Aralık'ta (ör. maliyebirimi.org, tradliyesorgu.org, ehukukdosya.com). **Uyarı:**
  Aralık'ta tabloya 2.353 kayıt girmiş, önceki aylarda ~250; oran olarak Aralık %2,0, Kasım %1,3, önceki aylar
  ~%0,4. Sayılar küçük ve tarama kapsamı aylara eşit değil; artış doğrulanmadı.
  Sonuç: Bu ailede "mesaj ↔ sayfa" bağı SMS'te değil telefonda kuruluyor. Geri arama mesajları alınırsa
  üçlü değil "iki aşamalı" kayıt olarak tutulmalı (mesaj + aramada verilen alan adı).
- Technopat ekleri (ekran görüntüleri) üyelik istiyor, indirilemedi; Şikayetvar sayfalarının tam metni okunmuyor
  (yalnızca arama özetleri).
Sonra: 613 kayıt; meşru 213 (Bulwark 192), bahis 128; K9 kaynak 0,939, kaynak+biçim 0,963; 74 üçlü; 162 test geçiyor.

**Döngü 12 (devam), 15.12.2026 13:54–14:30.** 44 kayıt eklendi (M0614–M0657). Sınıflara göre:
- Oltalama (11): M0614 KGM (sitemizegir.com), M0616 "Sn. Sanık" (maskeleyici yanlış pozitifi elle düzeltildi),
  M0623 burs, M0626 TOKİ, M0628–M0629 ve M0645 USDT "finansal hesabın eklendi" (ad içeriyor, maske AD),
  M0642 ve M0649 "Paketiniz adres nedeniyle gönderim merkezine iade edilmiştir", M0646 "INFO" başlıklı kargo
  (bit.ly, 2021), M0655 Garanti BBVA "hesabınız bloke edilmiştir" (gshv.site), M0657 Yurtiçi "aksi takdirde
  göndericiye geri iade edilecektir".
- Meşru (19): Fibabanka, Ziraat (3), MHRS, Aksa, Enerjisa, Ony OTP, SKTT, GİB e-TEBLİGAT ve MTV, Turkcell fatura,
  Ziraat dijital şifre kilidi, TÜİK (2), Sağlık Bakanlığı aile hekimi aktarımı, Turkcell BTK iadesi, BTK IMEI
  kayıt dışı, İBB Sosyal Yardım, e-Devlet doğrulama kodu ("bu kodu görevliye iletiniz", Technopat).
  Çoğu **zor meşru**: resmî kurum, aciliyet ya da "kod ilet" dili taşıyor.
- Bahis (12): Savoy (aynı marka Bulwark'ta 10 mesajda var, metinler farklı; kampanya aracı aynı gruba koymadı), çevrimsiz bonus, Onwin Telegram, cutt.ly FreeSpin, +44/+376
  numaralı "BEDAVA 100TL", "Tebrikler 250 TL Bonus", Betlab "2026 TL deneme bonusu", "Jackpot 1 milyar TL"
  (aynı kampanya Haluk Levent adıyla da gönderilmiş, Odatv).
- Reklam (1): Yapı Kredi Esnek Hesap.

Bulgular:
- **Doğal mesaj–sayfa marka çelişkisi:** M0642'de mesaj Yurtiçi Kargo adına, tıklanan sayfa PTT; M0649'da
  mesaj marka söylemiyor, sayfa PTT. Şikâyetçilerin kendi anlatımı; sayfalar yakalanmadı (doğrulanmadı).
- **Gönderici başlığı güvenilir değil:** sahte SMS'ler gerçek PTT konuşmalarının içine (Ekşi, X 2025-04),
  "UYAP" başlığıyla ve Turkcell "2100" kısa koduyla (DonanımHaber) gelmiş; "Yeni Evim", "INFO", "Privado",
  "Bskntelk" gibi alfanümerik başlıklar da kullanılıyor.
- **SGB gecikmesi değişken:** egibkontrol.com, sicilegm.org, savcilikevrakdava.org, takipmali.org şikâyetle aynı
  gün listelenmiş; turkiye.gov.clskl.com yaklaşık 1 ay, jpgqmh.buzz yaklaşık 10 gün sonra. gshv.site BP
  2025-08-25.
- **SGB'de olmayanlar:** sitemizegir.com, qjqzeg.buzz, yhfk.com ve USDT kampanyasının tüm alan adları (bscsep,
  xktuk, fkhcgo, toksti … canlı aramada da 0). Bu kampanya SMS, e-posta ve WhatsApp'tan aynı anda yürüyor,
  kurbana adıyla hitap ediyor ve her mesajda yeni bir alan adı kullanıyor.
- **Aralık 2026 SGB kümeleri** (SMS metni bulunamadı): e-devlet-(risk-)merkez-raporu.xyz ve IDN
  xn--e-devlet-rapor-merkez-4gd.site/.shop (TBB Risk Merkezi raporunu taklit ediyor olabilir), randevu-tkgm.lat
  (1 Aralık'ta başlayan Tapuda Güvenli Ödeme ile aynı dönem), garanti-emekli .cloud (emekli promosyonu dönemi),
  mhrs.*, trendyol.*-NN.sbs, pttavm.*, ebasvurtoki, hgsbakieyuklem.web.app.
- **Karma zincir:** "evraklarınız iletilememiştir … Danışmanlık" geri arama SMS'i → telefon → WhatsApp bağlantısı
  → sahte e-Devlet/Adalet Bakanlığı sayfası. Kayda alınmadı; `geri_arama` kararını destekliyor.
- **Doygunluk:** Şikayetvar'ın kargo ve "sahte web sitesi" kategorilerinde son aramalarda bulunan adayların
  çoğu zaten veri setindeydi. Yatırım dolandırıcılığı neredeyse tamamen WhatsApp/Telegram üzerinden; SMS metni yok.
- HGS "avukat" SMS'i oltalama etiketinde kaldı (KGM, PTT ve avukat açıklamalarına göre); etiket riski notu.
- Alınmayanlar: "Bu fotoğraftaki sen misin?" (yalnızca aktarım), Reel Alacak (gerçek şirket, etiket belirsiz),
  TKGM "..." şablonu, Hizmet Ekspres e-postaları, UYAP "Aile mahkemesi … gider avansı" (bağlantısız, etiket
  belirsiz), yatırım grubu davetleri (WhatsApp).

**Mükerrer düzeltmesi (20.12.2026, Ceren'in onayıyla).** M0568, M0569, M0578 sırasıyla M0001, M0002, M0003'e
birleştirildi: tam kayıtları `birlestirilen` alanında duruyor, kimlikleri boş kaldı (yeniden verilmez).
`ekle.py`: kaynak adresi olan yeni kayıt, aynı adresten ya da adressiz ve aynı kaynak türünden bir kayıtla yalnızca
noktalama ve `<…>` belirteçlerinde ayrılıyorsa aynı gözlem sayılır. Genel bir gevşek kural denendi ama
M0003/M0571 (Ekşi ve Şikayetvar), M0012/M0024 (IMC25) ve M0270/M0414 (Bulwark) gibi farklı gözlemleri de
birleştiriyordu; bu yüzden kural kaynakla sınırlandı. Yeni kimlik artık "kayıt sayısı + 1" değil, birleştirilenler
dahil en büyük numara + 1.

**`geri_arama` kayıt türü (20.12.2026).** Bağlantısız "arayın" dolandırıcılık SMS'leri artık alınıyor: sınıf
oltalama, `saldiri_yolu: geri_arama`; şikâyetçi aramada verilen alan adını yazmışsa `aramada_verilen_alan_adlari`
(SGB kanıtı bunlar için de aranır). Mesajdaki sabit hat numaraları da takma ada çevriliyor (başında 0 ya da +90
olanlar; 444 ve 0850 dışında). İlk üç kayıt: M0658, M0659 (uzlaştırma dosyası "savcılığa iadesi için son gün",
kampanya aracı ikisini aynı gruba koydu), M0660 ("ceza dosyası ve hukuki süreç"). Büro adları Şikayetvar'da
yıldızlı geldiği için yalnızca baş harfler var.

Sonra: 657 kayıt (meşru 234, bahis 138, reklam 113, oltalama 57, eski sınıfsız 115). K9 ikili (oltalama/meşru,
n=372): kaynak 0,899 (önce 0,939), kaynak+biçim 0,965. Kampanya: 623 mesaj, 585 grup, sınıfı karışık 0,
kaynak aşan 0. 76 üçlü (önce 74), 76/76 sayfa bütünlüğü doğrulandı. 162 test geçiyor.

Sonra (20.12.2026): 657 kayıt (654 + 3 geri arama). K9 ikili: kaynak 0,899, kaynak+biçim 0,957. Kampanya:
587 grup, sınıfı karışık 0, kaynak aşan 0. 76 üçlü. 168 test geçiyor.
