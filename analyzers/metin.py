"""Metin modülü: bir kısa mesajdan iddia edilen markayı, temayı ve baskı işaretlerini çıkarır.

Kural tabanlıdır; her karar, metinde bulunan sözcüğe ve konumuna dayanan bir kanıtla birlikte
döner. Adli raporda "Mesaj PTT'den geldiğini iddia ediyor" cümlesinin gerekçesi buradan gelir.

Adımlar:
  1. Gizleme çözümü: Unicode NFKC, sıfır genişlikli karakterleri silme, Kiril/Yunan harflerini Latin
     karşılığına çevirme (homoglif), harfleri ayrılarak yazılmış marka adlarını birleştirme
     ("B i n a n c e", "P.T.T"). Bulunan her gizleme ayrıca raporlanır; kendisi de bir oltalama işaretidir.
  2. URL'ler ayrılır ve metinden çıkarılır. Alan adındaki marka (ptt-kargo.xyz) URL modülünün işidir;
     burada yalnızca mesajın KENDİ söylediği aranır, yoksa metin ile bağlantı arasındaki çelişki
     görünmez olurdu.
  3. Normalleştirme: Türkçe küçük harf (I->ı, İ->i), sonra ASCII'ye katlama (ş->s, ı->i ...).
  4. Marka: marka tabanındaki anahtar sözcükler sözcük sınırına dikkat edilerek aranır.
     Gönderen başlığı ("PTT:", "[Ziraat]") ve mesajın başı/sonu daha güçlü kanıttır. Zayıf sözcükler
     ("garanti", "yurtiçi") yalnızca gönderen başlığında marka iddiası oluşturur. 1 harf farkla bozuk
     yazılmış marka adları ("Vodafoe") gerçek Türkçe sözcük değilse yakalanır.
  5. Tema ve sinyaller: küçük, okunabilir sözlüklerle (kargo, hgs, banka...; aciliyet, ödeme talebi...).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

MARKA_DOSYASI = Path(__file__).resolve().parent.parent / "brands" / "markalar.yaml"
YAYGIN_DOSYASI = Path(__file__).resolve().parent.parent / "brands" / "yaygin_sozcukler.txt"


@lru_cache(maxsize=4)
def markalar(dosya: Path = MARKA_DOSYASI) -> list[dict]:
    return yaml.safe_load(dosya.read_text(encoding="utf-8"))["markalar"]


# --- 3. Normalleştirme (diğer adımlar da kullandığı için önce tanımlı) ----------------------------

def normallestir(metin: str) -> str:
    """Türkçe küçük harf + ASCII katlama + noktalama sadeleştirme. Anahtar sözcüklere de uygulanır."""
    metin = metin.replace("I", "ı").replace("İ", "i").lower().replace("ı", "i")
    metin = unicodedata.normalize("NFKD", metin)
    metin = "".join(c for c in metin if not unicodedata.combining(c))  # ş->s, ğ->g, â->a ...
    metin = re.sub(r"[-_/|]+", " ", metin)          # e-devlet -> e devlet
    metin = re.sub(r"[ \t\r\n]+", " ", metin)
    return metin.strip()


@lru_cache(maxsize=4)
def bitisik_anahtarlar(dosya: Path = MARKA_DOSYASI) -> frozenset[str]:
    """Tüm anahtar sözcüklerin boşluksuz biçimleri ("ptt", "binance", "turktelekom")."""
    return frozenset(normallestir(s).replace(" ", "") for m in markalar(dosya)
                     for s in (m.get("anahtar_sozcukler") or []) + (m.get("zayif_sozcukler") or []))


# --- 1. Gizleme çözümü -------------------------------------------------------------------------

SIFIR_GENISLIK = re.compile("[​-‏⁠-⁤﻿­]")
# Latin harfe benzeyen Kiril ve Yunan harfleri (yalnızca görsel olarak karıştırılanlar)
HOMOGLIF = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ј": "j", "ѕ": "s",
    "ԁ": "d", "ɡ": "g", "һ": "h", "ӏ": "l", "ԛ": "q", "ԝ": "w",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T",
    "Х": "X", "У": "Y", "І": "I", "Ј": "J", "Ѕ": "S",
    "α": "a", "ο": "o", "ρ": "p", "ε": "e", "ι": "i", "κ": "k", "ν": "v", "τ": "t", "υ": "u",
    "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O",
    "Ρ": "P", "Τ": "T", "Υ": "Y", "Χ": "X",
})
LATIN_DISI = re.compile("[Ͱ-ϿЀ-ӿԀ-ԯ]")  # Yunan + Kiril blokları
LATIN = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşü]")
# Harfleri tek tek ayrılarak yazılmış sözcük: "B i n a n c e", "P.T.T", "B-I-N-A-N-C-E" (en az 3 harf).
# Yalnızca birleşince bir marka adı oluyorsa birleştirilir ("T C K N" dokunulmadan kalır).
ARALIKLI = re.compile(r"(?<![^\W\d_])([^\W\d_](?:[ .\-_*][^\W\d_]){2,})(?![^\W\d_])")


def gizleme_coz(metin: str, dosya: Path = MARKA_DOSYASI) -> tuple[str, dict]:
    bulgular: dict = {}
    metin = unicodedata.normalize("NFKC", metin)  # tam genişlikli/matematiksel harfler -> normal
    sifir = len(SIFIR_GENISLIK.findall(metin))
    if sifir:
        bulgular["sifir_genislik_karakter"] = sifir
        metin = SIFIR_GENISLIK.sub("", metin)
    if any(ord(c) in HOMOGLIF for c in metin):
        sozcukler = re.findall(r"\w+", metin)
        if len(LATIN.findall(metin)) > len(LATIN_DISI.findall(metin)):
            # Metin ağırlıkla Latin: Kiril/Yunan harf içeren her sözcük şüpheli ("РТТ:" tamamen Kiril olsa da)
            supheli = [s for s in sozcukler if any(ord(c) in HOMOGLIF for c in s)]
        else:
            # Ağırlıkla Kiril/Yunan metin (ör. Rusça): yalnızca Latin harfle karışık sözcükler şüpheli
            supheli = [s for s in sozcukler if any(ord(c) in HOMOGLIF for c in s) and LATIN.search(s)]
        if supheli:
            bulgular["homoglif_sozcukler"] = supheli[:10]
            for s in set(supheli):
                metin = metin.replace(s, s.translate(HOMOGLIF))
    anahtarlar = bitisik_anahtarlar(dosya)
    aralikli: list[str] = []

    def birlestir(m: re.Match) -> str:
        birlesik = re.sub(r"[ .\-_*]", "", m.group(1))
        if normallestir(birlesik) in anahtarlar:
            aralikli.append(m.group(1))
            return birlesik
        return m.group(1)

    metin = ARALIKLI.sub(birlestir, metin)
    if aralikli:
        bulgular["aralikli_yazim"] = aralikli[:10]
    return metin, bulgular


# --- 2. URL ayırma ------------------------------------------------------------------------------

# Bilinen üst düzey alan adları: yaygın olanlar + 01.12.2026'da SGB verisinde görülen 48 TLD'nin tümü.
# Genel bir "\.[a-z]{2,}" kalıbı "Sn.Musterimiz" gibi metinleri de URL sanıyordu.
TLDLER = frozenset("""
com net org info biz tr xyz top sbs cfd click link online site shop store app dev io co me cc cyou art live
life icu vip buzz pro ly gl gd ws tk ml ga cf gq ru cn in us uk eu de asia win bond lat today world fun space
website tech club work page cloud digital help support gov lol hair at to gg sh ink run wiki rest bar monster
quest autos skin beauty mom makeup pics cam men loan date racing review stream download party trade science
webcam ninja rocks social company news email network systems services solutions center group global one plus
red blue pink green black gold money finance cash fit ltd academy best blog casa ch gifts gy mobile my ph se tv
sx su kz ua az pl nl fr it es ae sa qa pk id th vn kr jp tw hk sg au ca mx br ar cl ai tel host press fyi
""".split())
DEFANG = re.compile(r"\[\.\]|\(\.\)|\{\.\}|\[dot\]|\(dot\)", re.I)
HXXP = re.compile(r"\bhxxp(s?)\[?:\]?//", re.I)
# Sözcük parçaları noktayı içermediği için kalıp doğrusal sürede çalışır (iç içe belirsiz tekrar yok)
URL = re.compile(r"(?:https?://|www\.)\S+|<url>|(?<![\w.@-])[^\W_][\w-]*(?:\.[\w-]+)+(?:/\S*)?", re.I)


def url_ayir(metin: str) -> tuple[str, list[str]]:
    metin = HXXP.sub(r"http\1://", DEFANG.sub(".", metin))  # araştırmacı biçimi (hxxps, [.]) geri çevrilir
    urller: list[str] = []

    def degistir(m: re.Match) -> str:
        u = m.group(0)
        if u.lower() == "<url>":
            return " <URL> "
        if not re.match(r"(?:https?://|www\.)", u, re.I):
            ana = u.split("/", 1)[0]
            if ana.rsplit(".", 1)[-1].lower() not in TLDLER:
                return u  # "1.500", "Sn.Musterimiz": URL değil
        urller.append(u.rstrip(".,;:!?)]'\""))
        return " <URL> "

    return URL.sub(degistir, metin), urller


# --- 4. Marka -----------------------------------------------------------------------------------

KISA_SOZCUK = 4  # bu uzunluğa kadar olan sözcükler ("ptt", "teb") tam sözcük olarak eşleşmeli
# Kısa marka adından sonra kesme işaretsiz gelebilen ekler ("PTTden", "HGSye"). Tek ünlülü ekler
# (e, a, i, u) ve "in/un" bilerek yok: "gib"+"i" = "gibi" gibi sıradan sözcükler oluşuyor.
KISA_EKLER = r"(?:den|dan|ten|tan|de|da|te|ta|ye|ya|yi|yu|nin|nun|le|la|yle|yla)?"
# Bozuk yazılmış marka adının ardından gelebilecek Türkçe ekler ("Vodafoe'den", "Zirattan")
EKLER = frozenset("""a e i u ya ye yi yu da de ta te dan den tan ten in un nin nun na ne nda nde ndan nden ni nu
la le yla yle dir dur tir tur ki daki deki taki teki li lu si su sin sun sinda sinde sindan sinden sina sine sini
lar ler""".split()) | {""}
SOL_SINIR = r"(?<![a-z0-9'’])"  # "Izmir'e devlet" -> "e devlet" sayılmaz
GONDEREN_BOLGESI = 30  # metnin ilk 30 karakteri: "Sayin Ziraat Bankasi musterimiz"
IMZA_BOLGESI = 40  # son 40 karakter: "... B002 Garanti BBVA"
BASLIK_SONU = re.compile(r"\s*[:\])>]")  # "PTT:", "[Ziraat]", "(HGS)"
PUAN = {"guclu": 1.0, "bulanik": 0.9, "zayif": 0.4}
# Konum ek puanları sözcüğün gücüne göre. Bozuk yazım tek başına gövdede (0,9) iddia oluşturmaz;
# zayıf sözcük yalnızca açık gönderen başlığında ("Garanti:") iddia oluşturur.
KONUM_EK_PUAN = {
    "guclu": {"baslik": 2.0, "gonderen": 2.0, "imza": 1.0, "govde": 0.0},
    "bulanik": {"baslik": 2.0, "gonderen": 1.0, "imza": 0.5, "govde": 0.0},
    "zayif": {"baslik": 2.0, "gonderen": 0.0, "imza": 0.0, "govde": 0.0},
}
IDDIA_ESIGI = 1.0  # bir markanın "iddia edilen" sayılması için en az puan
BULANIK_EN_KISA = 5  # bozuk yazım ("Vodafoe") yalnızca en az 5 harfli sözcük parçalarında aranır


@dataclass
class Kanit:
    sozcuk: str
    guc: str        # guclu | bulanik (1 harf farkla bozuk yazım) | zayif
    konum: str      # baslik | gonderen | govde | imza
    baglam: str     # normalleştirilmiş metinden kesit
    baslangic: int  # normalleştirilmiş metindeki konum (sıralama için)


@dataclass
class MarkaAdayi:
    marka: str
    puan: float
    kanitlar: list[Kanit] = field(default_factory=list)


@lru_cache(maxsize=4)
def marka_kaliplari(dosya: Path = MARKA_DOSYASI) -> list[tuple[str, str, str, re.Pattern]]:
    """(marka_id, sözcük, güç, regex) listesi."""
    kaliplar = []
    for m in markalar(dosya):
        for guc, anahtar in (("guclu", "anahtar_sozcukler"), ("zayif", "zayif_sozcukler")):
            for soz in m.get(anahtar) or []:
                n = normallestir(soz)
                if "." in n:  # alan adı biçimindeki sözcükler URL'lerle birlikte çıkarıldı
                    continue
                govde = re.escape(n).replace(r"\ ", r"\s*")  # "garanti bbva" ~ "garantibbva"
                if len(n.replace(" ", "")) <= KISA_SOZCUK:
                    # Kısa sözcük: ardından sınırlı bir ek listesi ya da kesme işaretli ek gelebilir
                    desen = rf"{SOL_SINIR}{govde}{KISA_EKLER}(?![a-z0-9])"
                else:
                    # Uzun sözcük: kesmesiz Türkçe ek de olabilir (trendyoldan, ziraatbankasindan)
                    desen = rf"{SOL_SINIR}{govde}"
                kaliplar.append((m["id"], soz, guc, re.compile(desen)))
    return kaliplar


@lru_cache(maxsize=4)
def marka_temalari(dosya: Path = MARKA_DOSYASI) -> dict[str, str]:
    return {m["id"]: m["tema"] for m in markalar(dosya)}


@lru_cache(maxsize=2)
def yaygin_sozcukler(dosya: Path = YAYGIN_DOSYASI) -> frozenset[str]:
    """Bozuk marka yazımı sayılmayacak gerçek Türkçe sözcükler (brands/yaygin_uret.py üretir)."""
    if not dosya.exists():
        return frozenset()
    return frozenset(s.strip() for s in dosya.read_text(encoding="utf-8").splitlines()
                     if s.strip() and not s.startswith("#"))


def tek_harf_farki(a: str, b: str) -> bool:
    """a ile b arasında tam olarak 1 düzenleme mi var? (silme, ekleme, değiştirme, yer değiştirme)"""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        fark = [i for i in range(len(a)) if a[i] != b[i]]
        return len(fark) == 1 or (len(fark) == 2 and fark[1] == fark[0] + 1
                                  and a[fark[0]] == b[fark[1]] and a[fark[1]] == b[fark[0]])
    kisa, uzun = (a, b) if len(a) < len(b) else (b, a)
    i = 0
    while i < len(kisa) and kisa[i] == uzun[i]:
        i += 1
    return kisa[i:] == uzun[i + 1:]


@lru_cache(maxsize=4)
def bulanik_sozcukler(dosya: Path = MARKA_DOSYASI) -> list[tuple[str, str, str, bool]]:
    """(marka_id, özgün sözcük, boşluksuz normal biçim, çok sözcüklü mü): bozuk yazım aranacaklar.
    Yalnızca güçlü sözcükler; en az bir parçası BULANIK_EN_KISA harfli olmalı."""
    return [(m["id"], soz, n.replace(" ", ""), " " in n) for m in markalar(dosya)
            for soz in m["anahtar_sozcukler"]
            if "." not in (n := normallestir(soz)) and max(len(p) for p in n.split()) >= BULANIK_EN_KISA]


SOZCUK = re.compile(r"[a-z0-9&]+")


def _bozuk_parca(token: str, hedef: str, son_parca: bool, yaygin: frozenset[str]) -> bool:
    """token, hedefin 1 harf farkla bozulmuş hâli mi? Son parçada Türkçe ek olabilir."""
    if len(hedef) < BULANIK_EN_KISA or token[0] != hedef[0] or token in yaygin:
        return False
    for kok_uzunlugu in (len(hedef) - 1, len(hedef), len(hedef) + 1):
        kok, ek = token[:kok_uzunlugu], token[kok_uzunlugu:]
        if (ek == "" or son_parca) and ek in EKLER and kok not in yaygin and tek_harf_farki(kok, hedef):
            return True
    return False


def _tam_parca(token: str, hedef: str, son_parca: bool) -> bool:
    if token == hedef:
        return True
    return son_parca and token.startswith(hedef) and token[len(hedef):] in EKLER


def bulanik_bul(norm: str, dosya: Path = MARKA_DOSYASI) -> list[tuple[str, str, int, int, str]]:
    """Marka adının 1 harf farkla bozulmuş yazımlarını bulur: (marka, sözcük, başlangıç, bitiş, bulunan).
    Kurallar (yanlış alarmı azaltmak için):
      - ilk harf aynı olmalı; bozuk parça en az 5 harfli olmalı;
      - sözcük gerçek bir Türkçe sözcükse (brands/yaygin_sozcukler.txt) bozuk yazım sayılmaz;
      - kökten sonra yalnızca bilinen Türkçe ekler gelebilir ("microsoft" -> "migros" olmaz);
      - çok sözcüklü adlarda ("turk telekom") sözcükler yalnızca boşlukla ayrılmış olmalı, kısa parçalar
        ("e", "yapi") tam eşleşmeli ve yalnızca bir parça bozuk olabilir."""
    tekler = [(m.start(), m.end(), m.group()) for m in SOZCUK.finditer(norm)]
    yaygin = yaygin_sozcukler()
    bulunan: dict[tuple[str, int], tuple] = {}
    for marka, soz, _, cok in bulanik_sozcukler(dosya):
        parcalar = normallestir(soz).split()
        k = len(parcalar)
        for i in range(len(tekler) - k + 1):
            pencere = tekler[i:i + k]
            if any(norm[pencere[j][1]:pencere[j + 1][0]].strip() for j in range(k - 1)):
                continue  # parçalar arasında noktalama var ("yap, kredi")
            bozuk = 0
            for j, (parca, (_, _, token)) in enumerate(zip(parcalar, pencere)):
                son = j == k - 1
                if _tam_parca(token, parca, son):
                    continue
                if _bozuk_parca(token, parca, son, yaygin):
                    bozuk += 1
                else:
                    bozuk = 99
                    break
            if bozuk == 1:
                b, e = pencere[0][0], pencere[-1][1]
                bulunan.setdefault((marka, b), (marka, soz, b, e, norm[b:e]))
    return list(bulunan.values())


def konum_bul(norm: str, baslangic: int, bitis: int) -> str:
    on = norm[:baslangic].strip(" [(<*#")
    if not on and BASLIK_SONU.match(norm, bitis):
        return "baslik"  # "PTT: ...", "[Ziraat] ..."
    if baslangic < GONDEREN_BOLGESI:
        return "gonderen"
    if bitis > len(norm) - IMZA_BOLGESI:
        return "imza"
    return "govde"


def marka_bul(norm: str, dosya: Path = MARKA_DOSYASI) -> list[MarkaAdayi]:
    adaylar: dict[str, MarkaAdayi] = {}

    def ekle(marka: str, soz: str, guc: str, b: int, e: int) -> None:
        aday = adaylar.setdefault(marka, MarkaAdayi(marka, 0.0))
        if any(k.baslangic == b for k in aday.kanitlar):
            return  # aynı yerde zaten kanıt var ("garanti bbva" ve "garanti")
        aday.kanitlar.append(Kanit(soz, guc, konum_bul(norm, b, e), norm[max(0, b - 20):e + 20], b))

    for marka, soz, guc, desen in marka_kaliplari(dosya):
        for e in desen.finditer(norm):
            ekle(marka, soz, guc, e.start(), e.end())
    # Tam eşleşmesi olmayan markalar için bozuk yazım ara
    for marka, soz, b, e, bulunan in bulanik_bul(norm, dosya):
        if marka in adaylar and any(k.guc == "guclu" for k in adaylar[marka].kanitlar):
            continue
        ekle(marka, f"{soz} ~ {bulunan}", "bulanik", b, e)
    for aday in adaylar.values():
        # Sözcük puanları (aynı sözcüğün tekrarı en fazla 2 kez sayılır) + en iyi konumun ek puanı
        sayac: dict[str, int] = {}
        taban = 0.0
        for k in aday.kanitlar:
            sayac[k.sozcuk] = sayac.get(k.sozcuk, 0) + 1
            if sayac[k.sozcuk] <= 2:
                taban += PUAN[k.guc]
        ek = max((KONUM_EK_PUAN[k.guc][k.konum] for k in aday.kanitlar), default=0.0)
        aday.puan = round(taban + ek, 2)
    # Eşit puanda metinde önce geçen marka önce gelir (gerçek eşleşme konumuna göre)
    return sorted(adaylar.values(), key=lambda a: (-a.puan, min(k.baslangic for k in a.kanitlar)))


# --- 5. Tema ve sinyaller -----------------------------------------------------------------------
# Yazım: her giriş bir düzenli ifade parçası. Varsayılan olarak sözcük başında eşleşir ve ek alabilir
# ("kargo" -> "kargonuz"). Sonda "$": sözcük orada bitmeli. Başta "^": sol sınır aranmaz ("150TL").

TEMA_SOZLUGU = {
    "kargo": ["kargo", r"gonderi(?:niz|nizin|nin|n|si|no)?$", "gonderi no", "teslimat", "teslim edilemedi",
              "kurye", "takip no", "takip numara", r"adres(?:iniz|inizde|te)? (?:eksik|hatal|bilgi|yetersiz)",
              "gumruk", r"dagitima (?:cik|ver)", r"paket(?:iniz)? (?:teslim|kargo|bekl|dagit|iade)"],
    "hgs": ["hgs$", "ogs$", "gecis ucret", "gecis borc", r"ihlal\w* (?:karayollari )?gecis", "otoyol",
            r"kopru (?:ve otoyol|gecis)"],
    "edevlet": [r"e ?devlet", "vergi", "borcunuz", r"ceza(?:si|niz|nizi|lari|li)?$", "tebligat", "icra",
                r"dava(?:niz|nin|si|lari|ya|dan)?$", "sgk", r"prim(?:i|iniz|leri|lerin|lerinizi)?$",
                "emeklilik", "randevu", "tapu", "nufus", "mahkeme"],
    "banka": ["hesabiniz", "kartiniz", "kredi karti", "banka karti", "limit", "harcama", "bloke",
              "musteri numara", "internet bankacilig", "mobil bankacilik", r"sube(?:niz|miz|si)?$", "eft$",
              "havale", "iban", "aidat", "ekstre"],
    "yatirim": ["yatirim", "kazanc", r"getiri(?:si|li|nin)?$", "bitcoin", "kripto", "borsa", "hisse", "usdt",
                "btc$", "token", r"coin(?:ler)?$", r"fon(?:u|lar|una)?$", "kar payi"],
    "operator": [r"hatt?iniz(?:a|da|in|i)?$", "tarife", "internet paket", "ek paket", r"\d+ ?gb$",
                 "numara tasima", r"dakika(?:niz)?$", "sms paket"],
}
SINYAL_SOZLUGU = {
    "aciliyet": ["son gun", r"\d+ saat", "hemen", "derhal", r"acil(?:en)?$", "aksi takdirde", "askiya",
                 "iptal edilecek", "kapatilacak", "bloke edilecek", r"bugun$", "son tarih", r"sure(?:niz|si)? dol",
                 "en gec"],
    "odeme_talebi": [r"ucret(?!siz)", "odeme", r"ode(?:yin|yiniz|meniz|nmesi|nmedig)", r"^\d[\d.,]* ?tl(?![a-z])",
                     r"tl$", "^₺", "bedel", "borc", "fatura", "tahsil"],
    "bilgi_talebi": ["guncelle", "dogrula", "onayla", "bilgilerinizi", "giris yap", "sifre", "kimlik",
                     "kart bilgi", "cvv", "dogrulama kodu", "tek kullanimlik"],
    "odul": ["hediye", "kazandiniz", "odul", "bedava", "ucretsiz", "cekilis", "bonus", "puan", "iade"],
    "tiklama_cagrisi": ["tikla", "linke", "baglanti", "asagidaki", "adresinden", "detaylar", "basvur",
                        "giris >", "katil >"],
}
TEMA_MARKA_ESLEME = {"kargo": "kargo", "hgs": "hgs", "edevlet": "edevlet", "saglik": "edevlet",
                     "konut": "edevlet", "banka": "banka", "yatirim": "yatirim", "operator": "operator"}


def _sozluk_kaliplari(sozluk: dict[str, list[str]]) -> dict[str, list[tuple[str, re.Pattern]]]:
    def derle(giris: str) -> re.Pattern:
        sol = "" if giris.startswith("^") else r"(?<![a-z0-9])"
        sag = r"(?![a-z0-9])" if giris.endswith("$") else ""
        return re.compile(sol + giris.removeprefix("^").removesuffix("$") + sag)
    return {ad: [(g.strip("^$"), derle(g)) for g in girisler] for ad, girisler in sozluk.items()}


TEMA_KALIPLARI = _sozluk_kaliplari(TEMA_SOZLUGU)
SINYAL_KALIPLARI = _sozluk_kaliplari(SINYAL_SOZLUGU)


def sozluk_tara(norm: str, kaliplar: dict) -> dict[str, list[str]]:
    """Her başlık için metinde bulunan GERÇEK ifadeleri döner (rapor okunabilir olsun diye kalıp değil)."""
    return {ad: bulunan for ad, liste in kaliplar.items()
            if (bulunan := [m.group(0) for _, d in liste if (m := d.search(norm))])}


# --- Ana işlev ----------------------------------------------------------------------------------

@dataclass
class MetinAnalizi:
    iddia_edilen_marka: str | None
    marka_adaylari: list[MarkaAdayi]
    tema: str
    tema_kanitlari: dict[str, list[str]]
    sinyaller: dict[str, list[str]]
    urller: list[str]
    gizleme: dict
    normal_metin: str

    def sozluk(self) -> dict:
        return asdict(self)


def analiz_et(metin: str, dosya: Path = MARKA_DOSYASI) -> MetinAnalizi:
    cozulmus, gizleme = gizleme_coz(metin, dosya)
    urlsiz, urller = url_ayir(cozulmus)
    norm = normallestir(urlsiz)
    adaylar = marka_bul(norm, dosya)
    iddia = adaylar[0].marka if adaylar and adaylar[0].puan >= IDDIA_ESIGI else None
    bozuk = [k.sozcuk for a in adaylar for k in a.kanitlar if k.guc == "bulanik"]
    if bozuk:
        gizleme["bozuk_marka_yazimi"] = bozuk  # filtrelerden kaçmak için marka adı bozulmuş olabilir

    tema_kanitlari = sozluk_tara(norm, TEMA_KALIPLARI)
    if tema_kanitlari:
        tema = max(tema_kanitlari, key=lambda t: len(tema_kanitlari[t]))
    elif iddia:
        tema = TEMA_MARKA_ESLEME.get(marka_temalari(dosya)[iddia], "diger")
    else:
        tema = "diger"
    sinyaller = sozluk_tara(norm, SINYAL_KALIPLARI)
    if urller or "<url>" in norm:
        sinyaller.setdefault("tiklama_cagrisi", []).append("<URL>")
    return MetinAnalizi(iddia, adaylar, tema, tema_kanitlari, sinyaller, urller, gizleme, norm)
