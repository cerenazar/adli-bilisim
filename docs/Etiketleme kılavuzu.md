# İkinci etiketleyici için kılavuz

Dosya: `data/etiketleme/ikinci_etiketleyici.csv` (Excel'de açılır). Her satır bir SMS. Yalnızca **sinif**
sütununu doldur; emin değilsen yine bir sınıf seç ve **emin_degilim** sütununa `x` yaz. İstersen **not**
sütununa kısa bir gerekçe yaz.

Yaklaşık 130 mesaj, 30–45 dakika sürer.

## Kurallar
- **Bağlantılara tıklama, adresleri tarayıcıda açma.** Bunların bir kısmı gerçek oltalama sayfası.
- İnternette arama yapma; yalnızca mesajın metnine bakarak karar ver.
- Başkasıyla (proje sahibi dahil) konuşmadan, tek başına etiketle. Amaç bağımsız ikinci bir görüş.
- `<AD>`, `<TEL:…>`, `<TUTAR>`, `<TAKIP_NO>`, `<URL>`, `<MASKE>` gibi ifadeler kişisel bilgilerin
  gizlendiği yerlerdir; gerçek mesajda orada bir ad, numara ya da tutar vardı.

## Sınıflar (sinif sütununa bunlardan birini yaz)

| Yaz | Sınıf | Ne zaman |
|---|---|---|
| `oltalama` | Oltalama / dolandırıcılık | Bir kurumu ya da kişiyi taklit ederek bilgi, para ya da işlem isteyen mesaj: sahte kargo, HGS, e-Devlet, banka, aidat iadesi, hediye çeki, hesap bloke… Bağlantı olmasa da "arayın" diye numara veren sahte dava/icra/soruşturma mesajları da bu sınıftır. |
| `mesru` | Meşru | Gerçek bir kurumun kendi müşterisine gönderdiği hizmet ya da işlem bildirimi: fatura, kargo durumu, doğrulama kodu, randevu, hesap hareketi. Bir şey satmaya çalışmaz. |
| `reklam` | Reklam | Gerçek ve yasal bir işletmenin tanıtım ya da kampanya mesajı: indirim, kampanya, yeni ürün, kredi teklifi. |
| `bahis` | Yasa dışı bahis | Bahis, casino, slot, "bonus", "freespin" tanıtımı. Bir kurumu taklit etmez. |

## Sık karışan durumlar
- **Meşru mu, reklam mı?** Mesaj senin yaptığın bir işlemi ya da hesabını bildiriyorsa meşru; sana bir şey
  satmaya ya da kampanya duyurmaya çalışıyorsa reklam.
- **Reklam mı, oltalama mı?** Gerçek bir işletmenin kampanyası reklamdır. Gerçek olmayacak kadar iyi bir hediye,
  kurum adının bozuk yazılması (ör. "e -d. E. V. L. E. T"), alakasız bir adres ya da acele ettirme oltalama
  işaretidir.
- **Bahis mi, oltalama mı?** Bahis sitesinin kendi tanıtımıysa bahis. Bir bankayı, devleti ya da kargo
  şirketini taklit ediyorsa oltalama.
- Karar veremiyorsan en olası sınıfı yaz ve `emin_degilim`'e `x` koy. Boş bırakma.
