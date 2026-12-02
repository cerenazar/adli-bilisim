"""Sayfa modülü: yakalanan bir oltalama sayfasının hangi markayı taklit ettiğini ve ne istediğini bulur.

Girdi, izole tarayıcının kaydettiği klasördür (info.json, html.txt = tarayıcının oluşturduğu son DOM).
HTML yalnızca ayrıştırılır; hiçbir betik çalıştırılmaz, hiçbir bağlantı açılmaz.

Adımlar:
  1. İçerik durumu: boş, park (Plesk, "Index of /"), engel (Cloudflare "Just a moment") sayfaları ayrılır.
  2. Sayfanın markası: marka sözcükleri sayfanın neresinde geçiyorsa o kadar puan:
       <title> 3 · meta (og:site_name vb.) 2 · görsel adı/alt metni/favicon 2 ·
       markanın resmî alanından yüklenen kaynak 3 · resmî alana bağlantı 2 · görünür metin (en çok) 3.
     En az IDDIA_ESIGI puan alan en yüksek marka "sayfanın taklit ettiği marka" olur.
  3. Formun istediği veriler: alanların type/name/id/placeholder/autocomplete/etiket metinlerinden
     (şifre, TCKN, kart, CVV, SMS kodu, IBAN, telefon...). Şifre isteniyorsa has_login_form.
  4. Adli bulgular: hassas veri talebi, formun başka siteye ya da Telegram botuna gönderilmesi, sağ tık/F12
     engelleme, gerçek markanın sitesinden görsel çekme.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from analyzers.metin import (MARKA_DOSYASI, TEMA_KALIPLARI, marka_kaliplari, markalar, normallestir,
                             sozluk_tara)
from analyzers.url import Bulgu, resmi_alanlar

PARK = re.compile(r"plesk|default (web site |web )?page|web server's default page|servers\.guru|^404 not found|"
                  r"^index of /|account suspended|domain (is )?for sale|bu alan ad[ıi] sat[ıi]l[ıi]k|"
                  r"^redirecting\.\.\.$", re.I)
ENGEL = re.compile(r"security check required|bir dakika l[üu]tfen|just a moment|attention required", re.I)
BOS_HTML_BAYT = 600
IDDIA_ESIGI = 3.0
YER_PUANI = {"baslik": 3.0, "meta": 2.0, "gorsel": 2.0, "resmi_kaynak": 3.0, "resmi_baglanti": 2.0}
# Görünür metin: 1 geçiş 1 puan, 2-4 geçiş 2, 5+ geçiş 3. Metin tek başına ancak marka sık geçiyorsa iddia
# oluşturur ("HGS'li araç" diyen kiralama sitesi HGS sayfası değildir).
def metin_puani(n: int) -> float:
    return 1.0 if n == 1 else (2.0 if n <= 4 else 3.0)


# Sosyal platformlar: neredeyse her sitenin altbilgisinde paylaşım düğmesi ve bağlantısı var. Bunlarda görsel
# ve bağlantı kanıtı sayılmaz; yalnızca başlık, meta ve görünür metin.
SOSYAL = frozenset({"whatsapp", "instagram", "snapchat"})
META_ADLARI = ("og:site_name", "og:title", "application-name", "apple-mobile-web-app-title", "description",
               "og:description", "twitter:title")

# Form alanı -> istenen veri. Desenler alanın type/name/id/placeholder/autocomplete/aria-label/etiket
# metninin normalleştirilmiş birleşimine uygulanır. Sıra önemli değil; bir alan birden çok türe girebilir.
VERI_DESENLERI = {
    "sifre": r"sifre|parola|password|passwd|\bpin\b|\bpass\b",
    "tckn": r"\btc\b|tckn|tc ?kimlik|kimlik ?n|identity|\btc ?no|tcno|vatandaslik",
    "kart": r"kart ?n(o|umara)|(?<!identity)(?<!identity )card ?number|cc ?num|cc number|kredi karti|banka karti|cc-number|\bpan\b",
    "cvv": r"cvv|cvc|cvv2|guvenlik kodu|security code|cc-csc",
    "son_kullanma": r"son kullanma|expir|exp ?date|\bskt\b|cc-exp|\bmm ?/ ?yy\b|\bay ?/ ?yil\b",
    "sms_kodu": r"\bsms\b|\botp\b|dogrulama kod|onay kod|verification code|one-time-code|tek kullanimlik",
    "telefon": r"telefon|\bgsm\b|cep ?(tel|no|numara)|phone|mobile|\btel\b",
    "iban": r"\biban\b",
    "dogum_tarihi": r"dogum|birth",
    "ad_soyad": r"ad ?soyad|adiniz|\bisim|fullname|full name|first ?name|last ?name|surname|\bsoyad",
    "adres": r"(?<!posta )(?<!mail )adres|(?<!mail )address|\bil ?ilce|posta kodu|\bzip",  # "e-posta adresi" değil
    "eposta": r"e ?posta|email|e-mail",
    "kullanici": r"kullanici ?ad|username|musteri n|user ?id|uye n",
}
VERI_KALIPLARI = {k: re.compile(v) for k, v in VERI_DESENLERI.items()}
HASSAS = ("sifre", "tckn", "kart", "cvv", "sms_kodu", "iban", "son_kullanma")
ARAMA = re.compile(r"\bsearch|\bara\b|\bara\.\.\.|\barama\b")
ATLANAN_TURLER = {"hidden", "submit", "button", "checkbox", "radio", "image", "reset", "file"}
TELEGRAM = re.compile(r"api\.telegram\.org/bot(\d+):([A-Za-z0-9_-]{20,})")
ANALIZ_ENGELI = re.compile(r"oncontextmenu\s*=\s*[\"']?\s*return false|keyCode\s*==+\s*123|key\s*===?\s*[\"']F12"
                           r"|contextmenu[\"']\s*,\s*(?:function\s*\(\s*\w+\s*\)|\(?\w+\)?\s*=>)\s*\{?\s*\w+\.preventDefault",
                           re.I)
TURKCE = re.compile(r"[çğışöüİ]")
TURKCE_SOZCUK = re.compile(r"\b(?:ve|bir|için|ile|lütfen|giriş|şifre|bilgi|hesabınız|devam)\b", re.I)


@dataclass
class SayfaKaniti:
    yer: str          # baslik | meta | gorsel | resmi_kaynak | resmi_baglanti | metin
    sozcuk: str
    ayrinti: str      # eşleşmenin geçtiği yer (başlık metni, görsel adresi...)
    puan: float


@dataclass
class SayfaMarkaAdayi:
    marka: str
    puan: float
    kanitlar: list[SayfaKaniti] = field(default_factory=list)


@dataclass
class SayfaAnalizi:
    hedef_url: str | None
    son_url: str | None
    baslik: str | None
    icerik_durumu: str | None = None             # bos | park | engel | None (içerik var)
    dil: str = "bilinmiyor"                      # tr | diger | bilinmiyor
    sayfa_markasi: str | None = None
    marka_adaylari: list[SayfaMarkaAdayi] = field(default_factory=list)
    tema: str | None = None
    istenen_veriler: list[str] = field(default_factory=list)
    has_login_form: bool = False
    alan_sayisi: int = 0
    form_hedefleri: list[str] = field(default_factory=list)
    dis_kaynak_alanlari: list[str] = field(default_factory=list)
    bulgular: list[Bulgu] = field(default_factory=list)

    def sozluk(self) -> dict:
        return asdict(self)


def _host(url: str | None) -> str:
    try:
        return (urlsplit(url or "").hostname or "").lower().strip(".")
    except ValueError:
        return ""


def _resmi_marka(host: str, resmi: dict[str, str]) -> str | None:
    for alan, marka in sorted(resmi.items(), key=lambda x: -len(x[0])):
        if host == alan or host.endswith("." + alan):
            return marka
    return None


def _marka_ara(metin: str, dosya: Path, zayif_da: bool = False) -> list[tuple[str, str]]:
    """(marka, sözcük): metinde geçen marka sözcükleri. Zayıf sözcükler yalnızca istenirse."""
    norm = normallestir(metin)
    return [(m, s) for m, s, guc, desen in marka_kaliplari(dosya)
            if (guc == "guclu" or zayif_da) and desen.search(norm)]


def _yol_metni(url: str) -> str:
    """Görsel adresinin dosya/klasör adları: ".../img/ptt-logo.svg" -> "img ptt logo svg"."""
    return re.sub(r"[/._\-?=&]+", " ", urlsplit(url).path)


def _alan_metni(etiket, soup: BeautifulSoup) -> str:
    parcalar = [etiket.get(a) or "" for a in ("type", "name", "id", "placeholder", "autocomplete", "aria-label",
                                              "title", "data-name")]
    if etiket.get("id"):
        etiketler = soup.find_all("label", attrs={"for": etiket["id"]})
        parcalar += [lb.get_text(" ") for lb in etiketler]
    ust = etiket.find_parent("label")
    if ust:
        parcalar.append(ust.get_text(" "))
    if etiket.get("maxlength") == "11" and (etiket.get("inputmode") == "numeric" or etiket.get("type") == "tel"):
        parcalar.append("tckn")
    return normallestir(" ".join(parcalar))


def analiz_et_html(html: str, hedef_url: str | None = None, son_url: str | None = None,
                   dosya: Path = MARKA_DOSYASI) -> SayfaAnalizi:
    soup = BeautifulSoup(html, "html.parser")
    baslik = soup.title.get_text(" ").strip() if soup.title else None
    a = SayfaAnalizi(hedef_url=hedef_url, son_url=son_url, baslik=baslik)
    sayfa_host = _host(son_url or hedef_url)
    temel = son_url or hedef_url or ""

    # 1. İçerik durumu
    if len(html.encode("utf-8", "replace")) < BOS_HTML_BAYT:
        a.icerik_durumu = "bos"
    elif baslik and ENGEL.search(baslik):
        a.icerik_durumu = "engel"
    elif baslik and PARK.search(baslik):
        a.icerik_durumu = "park"

    for gereksiz in soup(["script", "style", "noscript", "template"]):
        betik = gereksiz.string or ""
        if gereksiz.name == "script":
            _betik_bulgulari(betik, a)
        gereksiz.extract()
    _betik_bulgulari(" ".join(str(t.get("oncontextmenu", "")) for t in soup.find_all(oncontextmenu=True)), a)
    if soup.body and soup.body.get("oncontextmenu"):
        _betik_bulgulari(f"oncontextmenu=\"{soup.body['oncontextmenu']}\"", a)
    gorunur = re.sub(r"\s+", " ", soup.get_text(" ")).strip()

    # 2. Marka
    puanlar: dict[str, SayfaMarkaAdayi] = {}

    def ekle(marka: str, yer: str, sozcuk: str, ayrinti: str, puan: float) -> None:
        if marka in SOSYAL:
            if yer in ("gorsel", "resmi_kaynak", "resmi_baglanti") or (yer == "meta" and "description" in ayrinti[:20]):
                return
            puan = min(puan, 2.0) if yer == "metin" else puan  # metin tek başına sosyal marka iddiası olmaz
        aday = puanlar.setdefault(marka, SayfaMarkaAdayi(marka, 0.0))
        if any(k.yer == yer for k in aday.kanitlar) and yer != "metin":
            return  # her yer türü bir kez sayılır
        aday.kanitlar.append(SayfaKaniti(yer, sozcuk, ayrinti[:150], puan))
        aday.puan += puan

    if baslik:
        for m, s in _marka_ara(baslik, dosya, zayif_da=True):
            ekle(m, "baslik", s, baslik, YER_PUANI["baslik"])
    for meta in soup.find_all("meta"):
        ad = (meta.get("property") or meta.get("name") or "").lower()
        if ad in META_ADLARI and meta.get("content"):
            for m, s in _marka_ara(meta["content"], dosya):
                ekle(m, "meta", s, f"{ad}: {meta['content']}", YER_PUANI["meta"])
    resmi = resmi_alanlar(dosya)
    kaynaklar: list[tuple[str, str]] = []   # (tür, mutlak adres)
    for etiket, nitelik in (("img", "src"), ("link", "href"), ("script", "src"), ("iframe", "src"),
                            ("source", "src"), ("image", "href")):
        for e in soup.find_all(etiket):
            if e.get(nitelik):
                kaynaklar.append((etiket, urljoin(temel, e[nitelik])))
    gorsel_metinleri = [(_yol_metni(u), u) for t, u in kaynaklar if t in ("img", "link", "source", "image")]
    gorsel_metinleri += [(img.get("alt", ""), f"alt: {img.get('alt', '')}") for img in soup.find_all("img")]
    gorsel_metinleri += [(svg.get_text(" "), "svg başlığı") for svg in soup.find_all("svg") if svg.title]
    for metin, ayrinti in gorsel_metinleri:
        for m, s in _marka_ara(metin, dosya):
            ekle(m, "gorsel", s, ayrinti, YER_PUANI["gorsel"])
    dis = Counter()
    for t, u in kaynaklar:
        h = _host(u)
        if h and h != sayfa_host:
            dis[h] += 1
        if (m := _resmi_marka(h, resmi)) and h != sayfa_host:
            ekle(m, "resmi_kaynak", h, u, YER_PUANI["resmi_kaynak"])
    for link in soup.find_all("a", href=True):
        h = _host(urljoin(temel, link["href"]))
        if (m := _resmi_marka(h, resmi)) and h != sayfa_host:
            ekle(m, "resmi_baglanti", h, link["href"], YER_PUANI["resmi_baglanti"])
    a.dis_kaynak_alanlari = [h for h, _ in dis.most_common(15)]
    # Görünür metin: marka başına toplam geçiş sayısı (puan: metin_puani)
    norm_gorunur = normallestir(gorunur)
    gecis: dict[str, Counter] = {}
    konumlar: dict[str, set[int]] = {}
    for m, s, guc, desen in marka_kaliplari(dosya):
        if guc != "guclu":
            continue
        for e in desen.finditer(norm_gorunur):
            # "whatsapp" hem "whatsapp" hem "whats app" kalıbına uyar: aynı konum bir kez sayılır
            if not konumlar.setdefault(m, set()) & set(range(e.start(), e.end())):
                konumlar[m] |= set(range(e.start(), e.end()))
                gecis.setdefault(m, Counter())[s] += 1
    for m, sozcukler in gecis.items():
        n = sum(sozcukler.values())
        ekle(m, "metin", ", ".join(sozcukler), f"görünür metinde {n} kez", metin_puani(n))
    a.marka_adaylari = sorted(puanlar.values(), key=lambda x: (-x.puan, x.marka))
    if a.marka_adaylari and a.marka_adaylari[0].puan >= IDDIA_ESIGI:
        a.sayfa_markasi = a.marka_adaylari[0].marka

    # Dil ve tema
    if gorunur:
        tr = len(TURKCE.findall(gorunur)) + 2 * len(TURKCE_SOZCUK.findall(gorunur))
        a.dil = "tr" if tr >= 5 else ("diger" if len(gorunur) > 50 else "bilinmiyor")
    temalar = sozluk_tara(normallestir(f"{baslik or ''} {gorunur}"), TEMA_KALIPLARI)
    if temalar:
        a.tema = max(temalar, key=lambda t: len(temalar[t]))

    # 3. Form alanları (SPA'larda alanlar <form> dışında olabilir; hepsine bakılır)
    istenen: set[str] = set()
    for alan in soup.find_all(["input", "select", "textarea"]):
        tur = (alan.get("type") or "text").lower()
        if alan.name == "input" and tur in ATLANAN_TURLER:
            continue
        metin = _alan_metni(alan, soup)
        if tur == "search" or ARAMA.search(metin):
            continue  # arama kutusu: "ara... (tc, gsm, iban)" yer tutucusu veri talebi değil
        a.alan_sayisi += 1
        if tur == "password":
            istenen.add("sifre")
        if tur == "tel":
            istenen.add("telefon")
        if tur == "email":
            istenen.add("eposta")
        istenen |= {k for k, d in VERI_KALIPLARI.items() if d.search(metin)}
    a.istenen_veriler = sorted(istenen)
    a.has_login_form = "sifre" in istenen
    for form in soup.find_all("form"):
        hedef = urljoin(temel, form.get("action") or "")
        h = _host(hedef)
        if h and h != sayfa_host:
            a.form_hedefleri.append(h)

    # 4. Bulgular
    hassas = [v for v in a.istenen_veriler if v in HASSAS]
    if hassas:
        a.bulgular.append(Bulgu("hassas_veri_talebi", "guclu", f"Sayfa şu verileri istiyor: {', '.join(a.istenen_veriler)}."))
    for h in sorted(set(a.form_hedefleri)):
        a.bulgular.append(Bulgu("form_dis_hedef", "orta", f"Form verileri sayfanın kendi sitesine değil {h} adresine gönderiliyor."))
    resmi_kaynak = sorted({k.sozcuk for ad in a.marka_adaylari for k in ad.kanitlar if k.yer == "resmi_kaynak"})
    if resmi_kaynak and a.sayfa_markasi:
        a.bulgular.append(Bulgu("resmi_kaynak_kullanimi", "orta",
                                f"Sayfa görselleri/betikleri markanın gerçek sitesinden yüklüyor ({', '.join(resmi_kaynak)})."))
    return a


def _betik_bulgulari(betik: str, a: SayfaAnalizi) -> None:
    if not betik:
        return
    if (m := TELEGRAM.search(betik)) and not any(b.kod == "telegram_bot" for b in a.bulgular):
        # Bot kimliği bir tehdit göstergesidir; anahtarın yalnızca başı yazılır
        a.bulgular.append(Bulgu("telegram_bot", "guclu", f"Sayfa girilen verileri bir Telegram botuna gönderiyor "
                                                         f"(bot {m.group(1)}, anahtar {m.group(2)[:4]}…)."))
    if ANALIZ_ENGELI.search(betik) and not any(b.kod == "analiz_engeli" for b in a.bulgular):
        a.bulgular.append(Bulgu("analiz_engeli", "orta", "Sayfa sağ tık menüsünü ya da F12 (geliştirici araçları) "
                                                        "tuşunu engelliyor; incelenmesini zorlaştırıyor."))


def analiz_et(klasor: Path, dosya: Path = MARKA_DOSYASI) -> SayfaAnalizi:
    """Bir yakalama klasörünü (info.json + html.txt) inceler."""
    bilgi = json.loads((klasor / "info.json").read_text(encoding="utf-8"))
    html_yolu = klasor / "html.txt"
    html = html_yolu.read_text(encoding="utf-8", errors="replace") if html_yolu.exists() else ""
    return analiz_et_html(html, bilgi.get("hedef_url"), bilgi.get("son_url"), dosya)


def marka_adi(marka: str | None, dosya: Path = MARKA_DOSYASI) -> str | None:
    return next((m["ad"] for m in markalar(dosya) if m["id"] == marka), None)
