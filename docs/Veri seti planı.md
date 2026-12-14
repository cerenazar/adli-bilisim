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
| K1 | Gerçek oltalama mesajı (sentetik hariç) | 142 | **≥ 150** | 85 (77 IMC25 maskeli, 4 alıntı, 4 Bulwark) |
| K2 | Oltalama üçlüsü (mesaj + bağlantı + sayfa, SHA-256) | 0 | **≥ 150** | 56 (34 A sentetik, 22 C gerçek) |
| K3 | Gerçek mesajın kendi bağlantısının canlı sayfası (A düzeyi gerçek) | 0 | **≥ 20** | 0 |
| K4 | Bağlantılı meşru mesaj, 2024–2026 | bilinmiyor | **≥ 100** | 85 (Bulwark) |
| K5 | Meşru üçlü (meşru mesaj + alan adı + resmî sayfa) | 0 | **≥ 80** | 0 |
| K6 | Bahis sınıfı | yok | ≥ 100 | 125 (Bulwark) |
| K7 | Mesaj başına ay + kaynak türü | yok | %100 | %100 toplama ayı; IMC25'te mesajın görüldüğü ay çoğunlukla bilinmiyor |
| K8 | Kaynak türü sayısı (her sınıfta) | — | oltalamada ≥ 3, meşruda ≥ 2 | oltalama 5, meşru 1 |
| K9 | **Kaynak kestirmesi testi:** yalnızca "kaynak" ve "ay" bilgisiyle sınıf tahmini | yapılamaz | dengeli doğruluk raporlanır, şans düzeyine yakın olmalı | ölçülmedi |
| K10 | İkinci etiketleyici, Cohen's kappa | 0,913 (500 mesaj) | örneklerin ≥ %20'si, kappa raporlanır | yok |
| K11 | Etiket kaynağı her kayıtta (insan / otomatik öneri / dış set) | — | %100 | var |
| K12 | Maskeleme + delil bütünlüğü (SHA-256, UTC) | adlar maskeli | var, takma adlı telefon | var |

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
