"""Mesaj kayıt aracı: oltalama mesajını maskeleyip tekilleştirerek kaydeder (H2).

Her mesaj data/messages/mesajlar.jsonl dosyasına bir satır olarak yazılır. Kayıt sırasında:
  1. Kişisel veriler maskelenir (CLAUDE.md, KVKK bölümü; karar 14.12.2026). Ne maskelendiği kayda yazılır.
     - Silinenler (geri döndürülemez): TCKN (resmî sağlama algoritmasıyla doğrulanan 11 hane), IBAN, kart
       numarası, e-posta, "Sayın AD SOYAD" kalıbı, avukat adları, kargo takip/sipariş numarası; meşru
       mesajlarda ayrıca tutar.
     - Takma ada çevrilenler: cep ve sabit hat numaraları <TEL:xxxxxxxxxx> olur (sabit hat yalnızca başında
       0 ya da +90 varsa; 444 ve 0850 gibi kurumsal numaralara dokunulmaz). Değer, yalnızca yerelde duran
       gizli bir anahtarla HMAC-SHA256'dan geçirilir. Aynı numara her mesajda aynı takma ada dönüşür, böylece
       kampanyalar ilişkilendirilebilir; anahtar olmadan numara geri bulunamaz (telefon numarası uzayı küçük
       olduğu için anahtarsız düz özet geri çözülebilirdi). Anahtar data/gizli/ altında kalır, kimseyle
       paylaşılmaz.
  2. URL'ler ayrılır (defang geri alınır), mesajın iddia ettiği marka ve tema metin modülünden ÖNERİ olarak
     eklenir (etiketleyen: otomatik_oneri). Son etiketi insan verir.
  3. Tekillik: normalleştirilmiş metnin SHA-256 özeti. Aynı mesaj ikinci kez eklenmez. Ayrıca kaynak adresi
     olan bir kayıt, aynı adresten (ya da adressiz, aynı kaynak türünden elle girilmiş) bir kayıtla yalnızca
     noktalama ve <URL> gibi belirteçlerde ayrılıyorsa aynı gözlem sayılır. Farklı kaynaklardaki aynı metin
     ayrı gözlem olarak kalır (kampanya ölçümü için gerekli). Birleştirilen mükerrerler `birlestirilen`
     alanında saklanır ve yeniden aktarımda da tanınır.
  4. Ekran görüntüsünden yazıya geçirildiyse görüntünün SHA-256 özeti ve UTC zamanı tutulur.
     Paylaşan kişinin kullanıcı adı ve gönderi bağlantısı TUTULMAZ; yalnızca kaynak türü ve ay.

Kullanım:
  uv run python -m messages.ekle --metin "PTT: Gonderiniz..." --kaynak sikayetvar --kanal sms --ay 2026-11
  uv run python -m messages.ekle --metin "..." --kaynak x_ekran --dosya ekran.png
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import re
import secrets
from datetime import UTC, datetime
from pathlib import Path

from analyzers.metin import analiz_et, bitisik_anahtarlar, normallestir
from analyzers.url import refang

KOK = Path(__file__).resolve().parent.parent
MESAJLAR = KOK / "data" / "messages" / "mesajlar.jsonl"
ANAHTAR = KOK / "data" / "gizli" / "takma_ad_anahtari"
KAYNAK_TURLERI = ("x_ekran", "sikayetvar", "haber", "forum", "imc25", "bulwark", "gonullu", "kendi_telefon",
                  "sentetik", "diger")
KANALLAR = ("sms", "imessage", "whatsapp", "eposta", "bilinmiyor")
# reklam: gerçek bir işletmenin yasal reklamı; bahis: yasa dışı bahis/kumar tanıtımı (kurum taklidi yok)
SINIFLAR = ("oltalama", "mesru", "bahis", "reklam")

# --- Maskeleme ----------------------------------------------------------------------------------

E_POSTA = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
IBAN = re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.I)
KART = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
SABIT = re.compile(r"(?<![\d+])(?:\+90[\s-]?|0)[234]\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)")
CEP = re.compile(r"(?<![\d+])(?:\+?90[\s-]?)?0?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)")
ON_BIR_HANE = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
HITAP = re.compile(r"\b(Say[ıi]n|Sn\.?|De[ğg]erli|Merhaba)\s+((?:[A-ZÇĞİÖŞÜ][a-zçğıöşüA-ZÇĞİÖŞÜ]+\.?\s?){1,3})")
# Dolandırıcıların mesaja koyduğu avukat adları gerçek kişilere ait olabilir: "Av.LEVENT KOC"
AVUKAT = re.compile(r"\b(Av\.|Avukat)\s*((?:[A-ZÇĞİÖŞÜ][A-Za-zÇĞİÖŞÜçğıöşü]+\s?){1,3})")
# Hitaptan sonra gelen ama kişi adı olmayan sözcükler ("Sayın Müşterimiz")
AD_DEGIL = {"musterimiz", "musteri", "kullanici", "kullanicimiz", "abonemiz", "abone", "uyemiz", "vatandasimiz",
            "vatandas", "yetkili", "ilgili", "alici", "aliciya", "hesap", "kart", "sahibi", "aday", "sevgili",
            "degerli", "uye", "musterilerimiz", "kullanicilarimiz", "veli", "hasta", "mukellef", "sigortali", "ruhsat",
            "personel", "ogrenci", "ogrencimiz", "yolcu", "yolcumuz", "abonemiz"}
# Kargo takip / sipariş / gönderi numarası: yalnızca önünde bu sözcüklerden biri varsa ("Takip no: 123…").
# Numara en az 6 karakter ve en az bir rakam içermeli; "takip no" sonrası sıradan bir sözcük maskelenmez.
TAKIP = re.compile(
    r"\b((?:kargo\s+)?(?:takip|g[öo]nderi|sipari[şs]|order|barkod|referans)"
    r"(?:\s+(?:no|numaras[ıi]|numaran[ıi]z|kodu|kodunuz))?\s*[:#]?\s*)"
    r"(?=[A-Z0-9-]*\d)([A-Z0-9][A-Z0-9-]{5,})\b", re.I)
# Numaranın arkadan nitelendiği biçim: "907962092275 numaralı kargonuz", "1133… takip numaralı gönderiniz".
TAKIP_ONCE = re.compile(
    r"\b(?=[A-Z0-9-]*[1-9])([A-Z0-9][A-Z0-9-]{5,})(\s+(?:takip\s+)?(?:numaral[ıi]|no['’]?lu)\s+"
    r"(?:kargo|g[öo]nderi|sipari[şs]|paket|teslimat))", re.I)
# Tutar (yalnızca meşru mesajlarda: oltalamada tutarı dolandırıcı yazar ve analiz için anlamlıdır)
TUTAR = re.compile(r"(?:₺\s?\d[\d.]*(?:,\d{1,2})?|\b\d[\d.]*(?:,\d{1,2})?\s?(?:(?i:TL|TRY)\b|₺))")


def tckn_gecerli(s: str) -> bool:
    """T.C. kimlik numarası sağlama algoritması (10. ve 11. hane kontrolü)."""
    if len(s) != 11 or not s.isdigit() or s[0] == "0":
        return False
    d = [int(c) for c in s]
    on = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    return on == d[9] and sum(d[:10]) % 10 == d[10]


# Şirket sicil numarası (MERSİS, 16 hane) kart numarası değildir; yasal reklamlarda zorunludur ve analizde işe yarar
MERSIS_ONEK = re.compile(r"(?:mers[iİı]s|\bmrs|\bms|\bmn|\bm)\s*(?:no|numaras[ıi])?\s*[:.]?\s*$", re.I)


def luhn_gecerli(s: str) -> bool:
    """Kart numaralarının sağlama algoritması."""
    d = [int(c) for c in re.sub(r"\D", "", s)][::-1]
    return sum(x if i % 2 == 0 else (x * 2 - 9 if x * 2 > 9 else x * 2) for i, x in enumerate(d)) % 10 == 0


def kart_mi(m: re.Match) -> bool:
    onceki = m.string[max(0, m.start() - 20):m.start()]
    return luhn_gecerli(m.group(0)) and not MERSIS_ONEK.search(onceki)


def _anahtar(yol: Path | None = None) -> bytes:
    """Takma ad anahtarı; yoksa bir kez üretilir. Anahtar değişirse eski takma adlar yenileriyle eşleşmez."""
    yol = yol or ANAHTAR
    if not yol.exists():
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(secrets.token_bytes(32))
        yol.chmod(0o600)
    return yol.read_bytes()


def telefon_takma_adi(numara: str, anahtar: bytes | None = None) -> str:
    """Biçimden bağımsız takma ad: "+90 532 111 22 33", "0532 1112233" ve "5321112233" aynı sonucu verir."""
    rakam = re.sub(r"\D", "", numara)
    rakam = rakam[-10:]  # ülke kodu ve baştaki 0 atılır: 5xxxxxxxxx
    return hmac.new(anahtar or _anahtar(), rakam.encode(), hashlib.sha256).hexdigest()[:10]


def maskele(metin: str, mesru: bool = False, anahtar: bytes | None = None) -> tuple[str, list[str]]:
    """(maskeli metin, uygulanan maske türleri). mesru=True ise tutarlar da maskelenir."""
    turler: list[str] = []

    def degistir(desen: re.Pattern, jeton: str, kosul=lambda m: True):
        nonlocal metin

        def f(m: re.Match) -> str:
            if not kosul(m):
                return m.group(0)
            turler.append(jeton)
            return f"<{jeton}>"
        metin = desen.sub(f, metin)

    degistir(E_POSTA, "EPOSTA")
    degistir(IBAN, "IBAN")
    degistir(KART, "KART", kart_mi)
    degistir(ON_BIR_HANE, "TCKN", lambda m: tckn_gecerli(m.group(0)))

    def telefon(m: re.Match) -> str:
        turler.append("TEL")
        return f"<TEL:{telefon_takma_adi(m.group(0), anahtar)}>"
    metin = CEP.sub(telefon, metin)
    metin = SABIT.sub(telefon, metin)

    def takip(m: re.Match) -> str:
        turler.append("TAKIP_NO")
        return f"{m.group(1)}<TAKIP_NO>"
    metin = TAKIP.sub(takip, metin)

    def takip_once(m: re.Match) -> str:
        turler.append("TAKIP_NO")
        return f"<TAKIP_NO>{m.group(2)}"
    metin = TAKIP_ONCE.sub(takip_once, metin)
    if mesru:
        degistir(TUTAR, "TUTAR")

    def hitap(m: re.Match) -> str:
        sozcukler = m.group(2).split()
        ilk = normallestir(sozcukler[0]).rstrip(".")
        if ilk in AD_DEGIL or ilk in bitisik_anahtarlar():  # "Sayın Müşterimiz", "Sn. Binance kullanıcısı"
            return m.group(0)
        turler.append("AD")
        return f"{m.group(1)} <AD> "
    metin = HITAP.sub(hitap, metin).replace("<AD>  ", "<AD> ")

    def avukat(m: re.Match) -> str:
        turler.append("AD")
        return f"{m.group(1)} <AD> "
    metin = AVUKAT.sub(avukat, metin).replace("<AD>  ", "<AD> ")
    return metin, sorted(set(turler))


def metin_ozeti(metin: str) -> str:
    """Tekillik için: maskeli metnin defang'ı geri alınmış, normalleştirilmiş, boşluksuz biçiminin SHA-256 özeti
    ("hxxps://a[.]xyz" ile "https://a.xyz" aynı mesajdır)."""
    return hashlib.sha256(re.sub(r"\s+", "", normallestir(refang(metin))).encode()).hexdigest()


# --- Kayıt --------------------------------------------------------------------------------------

def kayitlari_oku(yol: Path = MESAJLAR) -> list[dict]:
    if not yol.exists():
        return []
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]


def kayit_olustur(metin: str, kaynak_turu: str, kanal: str = "bilinmiyor", ay: str | None = None,
                  gonderen_turu: str = "bilinmiyor", sentetik: bool = False, dosya: Path | None = None,
                  not_: str | None = None, ek: dict | None = None, sinif: str = "oltalama",
                  gonderen_no: str | None = None) -> dict:
    if kaynak_turu not in KAYNAK_TURLERI:
        raise ValueError(f"kaynak türü {KAYNAK_TURLERI} içinden olmalı")
    if kanal not in KANALLAR:
        raise ValueError(f"kanal {KANALLAR} içinden olmalı")
    if sinif not in SINIFLAR:
        raise ValueError(f"sınıf {SINIFLAR} içinden olmalı")
    if sentetik != (kaynak_turu == "sentetik"):
        raise ValueError("sentetik mesajın kaynak türü 'sentetik' olmalı (ve tersi)")
    maskeli, maskeler = maskele(metin.strip(), mesru=sinif == "mesru")
    analiz = analiz_et(maskeli)
    simdi = datetime.now(UTC)
    kayit = {
        "metin": maskeli,
        "maskeler": maskeler,
        "sinif": sinif,
        "kaynak_turu": kaynak_turu,
        "kanal": kanal,
        "gonderen_turu": gonderen_turu,
        "toplama_ayi": ay or simdi.strftime("%Y-%m"),
        "sentetik": sentetik,
        "urller": analiz.urller,
        "oneri": {"iddia_edilen_marka": analiz.iddia_edilen_marka, "tema": analiz.tema,
                  "gizleme": analiz.gizleme, "etiketleyen": "otomatik_oneri"},
        "eklenme_utc": simdi.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "metin_ozeti": metin_ozeti(maskeli),
    }
    if gonderen_no:
        # Göndericinin numarası da takma ada çevrilir; alfanumerik başlıklar ("PTT", "TEB") olduğu gibi kalır
        kayit["gonderen_takma_adi"] = (telefon_takma_adi(gonderen_no) if re.fullmatch(r"[\d\s+()-]{7,}", gonderen_no)
                                       else gonderen_no.strip())
    if dosya:
        kayit["kaynak_dosya_sha256"] = hashlib.sha256(dosya.read_bytes()).hexdigest()
    if not_:
        kayit["not"] = not_
    if ek:
        kayit.update(ek)
    return kayit


def tekil_anahtar(metin: str) -> str:
    """Gevşek karşılaştırma için: <URL>, <AD> gibi belirteçler ve noktalama atılmış metnin özeti."""
    sade = re.sub(r"<[^>]*>", "", normallestir(refang(metin)))
    return hashlib.sha256(re.sub(r"[\W_]+", "", sade).encode()).hexdigest()


def ayni_gozlem(mevcut: dict, kayit: dict) -> bool:
    """Kaynak adresi olan yeni kayıt, mevcut kaydın (ya da ona birleştirilmiş bir mükerrerin) aynı gözlemi mi?"""
    url = kayit.get("kaynak_url")
    if not url:
        return False
    anahtar = tekil_anahtar(kayit["metin"])
    for k in [mevcut, *mevcut.get("birlestirilen", [])]:
        if tekil_anahtar(k["metin"]) != anahtar:
            continue
        if k.get("kaynak_url") == url:
            return True
        if not k.get("kaynak_url") and k.get("kaynak_turu", mevcut["kaynak_turu"]) == kayit["kaynak_turu"]:
            return True
    return False


def sonraki_kimlik(kayitlar: list[dict]) -> str:
    """Silinen (birleştirilen) kayıtların kimliği yeniden verilmez: birleştirilenler dahil en büyük numara + 1."""
    kimlikler = [k["mesaj_id"] for k in kayitlar] + [b["mesaj_id"] for k in kayitlar
                                                      for b in k.get("birlestirilen", []) if "mesaj_id" in b]
    return f"M{max((int(x[1:]) for x in kimlikler), default=0) + 1:04d}"


def ekle(kayit: dict, yol: Path = MESAJLAR) -> tuple[dict, bool]:
    """Kaydı ekler; aynı metin ya da aynı gözlem zaten varsa eklemez. (kayıt, yeni_mi)"""
    mevcut = kayitlari_oku(yol)
    for k in mevcut:
        if k["metin_ozeti"] == kayit["metin_ozeti"] or ayni_gozlem(k, kayit):
            return k, False
    kayit = {"mesaj_id": sonraki_kimlik(mevcut), **kayit}
    yol.parent.mkdir(parents=True, exist_ok=True)
    with yol.open("a", encoding="utf-8") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    return kayit, True


def birlestir(kalan: str, silinecekler: list[str], yol: Path = MESAJLAR) -> dict:
    """Mükerrer kayıtları `kalan` kaydın `birlestirilen` alanına taşır ve listeden çıkarır.
    Kimlikler yeniden numaralanmaz; silinen kimlik boş kalır."""
    kayitlar = kayitlari_oku(yol)
    sozluk = {k["mesaj_id"]: k for k in kayitlar}
    if kalan not in sozluk or any(s not in sozluk or s == kalan for s in silinecekler):
        raise ValueError("kimlik bulunamadı ya da kalan kayıt silinecekler arasında")
    hedef = sozluk[kalan]
    for s in silinecekler:
        eski = sozluk[s]
        hedef.setdefault("birlestirilen", []).append({a: d for a, d in eski.items() if a != "birlestirilen"})
        hedef["birlestirilen"].extend(eski.get("birlestirilen", []))
    kalanlar = [k for k in kayitlar if k["mesaj_id"] not in silinecekler]
    gecici = yol.with_suffix(".tmp")
    gecici.write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kalanlar), encoding="utf-8")
    gecici.replace(yol)
    return hedef


def onerileri_yenile(yol: Path = MESAJLAR) -> list[tuple[str, dict, dict]]:
    """`oneri` (otomatik marka/tema önerisi) eklendiği andaki metin modülüyle hesaplanmıştı; marka tabanı
    değiştikten sonra güncel modülle yeniden hesaplar. Metne, maskelere, sınıfa ve insan etiketine dokunmaz.
    Döner: [(mesaj_id, eski, yeni)] yalnızca değişenler."""
    kayitlar = kayitlari_oku(yol)
    degisen = []
    for k in kayitlar:
        a = analiz_et(k["metin"])
        yeni = {**k["oneri"], "iddia_edilen_marka": a.iddia_edilen_marka, "tema": a.tema, "gizleme": a.gizleme}
        if yeni != k["oneri"]:
            degisen.append((k["mesaj_id"], k["oneri"], yeni))
            k["oneri"] = yeni
    if degisen:
        gecici = yol.with_suffix(".tmp")
        gecici.write_text("".join(json.dumps(k, ensure_ascii=False) + "\n" for k in kayitlar), encoding="utf-8")
        gecici.replace(yol)
    return degisen


def main() -> None:
    import sys
    if sys.argv[1:] == ["--onerileri-yenile"]:  # marka tabanı değişince: uv run python -m messages.ekle --onerileri-yenile
        for no, eski, yeni in onerileri_yenile():
            print(no, eski.get("iddia_edilen_marka"), "->", yeni["iddia_edilen_marka"], "|",
                  eski.get("tema"), "->", yeni["tema"])
        return
    p = argparse.ArgumentParser(description="Oltalama mesajını maskeleyip kaydet")
    p.add_argument("--metin", required=True)
    p.add_argument("--kaynak", required=True, choices=KAYNAK_TURLERI)
    p.add_argument("--kanal", default="bilinmiyor", choices=KANALLAR)
    p.add_argument("--gonderen", default="bilinmiyor", help="alfanumerik | kisa_kod | gsm | bilinmiyor")
    p.add_argument("--gonderen-no", help="göndericinin numarası ya da başlığı (numaralar takma ada çevrilir)")
    p.add_argument("--sinif", default="oltalama", choices=SINIFLAR)
    p.add_argument("--ay", help="mesajın görüldüğü ay, YYYY-AA")
    p.add_argument("--dosya", type=Path, help="yazıya geçirilen ekran görüntüsü (yalnızca özeti tutulur)")
    p.add_argument("--not", dest="not_", help="kısa not (kişisel bilgi yazmayın)")
    a = p.parse_args()
    kayit, yeni = ekle(kayit_olustur(a.metin, a.kaynak, a.kanal, a.ay, a.gonderen, a.kaynak == "sentetik",
                                     a.dosya, a.not_, sinif=a.sinif, gonderen_no=a.gonderen_no))
    print(("Eklendi " if yeni else "Zaten var ") + kayit["mesaj_id"], "| maskeler:", kayit["maskeler"] or "-",
          "| öneri:", kayit["oneri"]["iddia_edilen_marka"], kayit["oneri"]["tema"], "| URL:", kayit["urller"])
    if "AD" not in kayit["maskeler"]:
        print("Hatırlatma: metinde kişi adı varsa <AD> ile elle maskeleyin.")


if __name__ == "__main__":
    main()
