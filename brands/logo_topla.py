"""Marka tabanındaki kurumların logolarını resmî sitelerinden toplar (H1: logo kaydı).

Her markanın ilk resmî alan adının ana sayfası açılır ve logo adayları çıkarılır:
  - adında, alt metninde, class/id'sinde "logo" geçen <img> ve satır içi <svg>
  - apple-touch-icon (genelde 180x180 PNG), og:image, favicon
JavaScript'le oluşan ya da düz isteğe boş dönen ana sayfalar için `--tarayici`: sayfa, sayfa yakalayıcının
Docker imajındaki gerçek tarayıcıyla açılır (Tor'suz; resmî site). class/id'sinde "logo" geçen öğelerin CSS arka
plan görselleri de aday sayılır (HGS'nin logosu böyle). Yeniden toplama önceki adayları silmez; aynı içerik iki
kez eklenmez.
Ek kaynak: Wikidata. Kurum, resmî web sitesi (P856) alan adımızla birebir eşleşen öğe olarak bulunur
(adla arama yapılmaz, yanlış eşleşme riski düşük) ve logosu (P154) Wikimedia Commons'tan lisans bilgisiyle
indirilir. Wikidata'da da hata olabilir (02.12.2026: PTT'nin P154 değeri bir fotoğraf); seçimi insan yapar.

Her aday brands/logolar/<marka_id>/ altına yazılır. kaynak.json her dosya için kaynak adresi,
UTC indirme zamanı, SHA-256 özeti, boyutu ve türünü tutar. Resmî siteler oltalama sayfası değildir;
bu yüzden ana makineden açılır (oltalama sayfaları yalnızca izole konteynerde açılır).

Hangi adayın "asıl logo" olduğuna insan karar verir: markalar.yaml'daki `logolar` alanına seçilen
dosya adları yazılır.
Kullanım: uv run python -m brands.logo_topla [--marka ptt ...]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import truststore
import yaml
from bs4 import BeautifulSoup

from analyzers.url import PSL

truststore.inject_into_ssl()

KLASOR = Path(__file__).resolve().parent
LOGOLAR = KLASOR / "logolar"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
EN_FAZLA_ADAY = 6
EN_BUYUK_BAYT = 3_000_000
UZANTI = {"image/png": "png", "image/svg+xml": "svg", "image/jpeg": "jpg", "image/webp": "webp",
          "image/x-icon": "ico", "image/vnd.microsoft.icon": "ico", "image/gif": "gif"}
LOGO = re.compile(r"logo", re.I)
PROJE_UA = "adli-bilisim-ders-projesi/0.1 (akademik, ticari olmayan)"  # Wikimedia API kuralı: tanımlı UA


def _json(url: str) -> dict:
    istek = urllib.request.Request(url, headers={"User-Agent": PROJE_UA})
    with urllib.request.urlopen(istek, timeout=30) as y:
        return json.load(y)


def wikidata_logolari(alan: str) -> list[dict]:
    """Resmî sitesi (P856) tam olarak bu alan adı olan Wikidata öğelerinin logoları (P154)."""
    siteler = " ".join(f"<{s}://{w}{alan}{t}>" for s in ("https", "http") for w in ("www.", "") for t in ("/", ""))
    sorgu = (f"SELECT ?item ?itemLabel ?logo WHERE {{ VALUES ?site {{ {siteler} }} ?item wdt:P856 ?site . "
             f"?item wdt:P154 ?logo . SERVICE wikibase:label {{ bd:serviceParam wikibase:language \"tr,en\". }} }}")
    veri = _json("https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": sorgu, "format": "json"}))
    sonuc = []
    for b in veri["results"]["bindings"]:
        dosya = urllib.parse.unquote(b["logo"]["value"].rsplit("/", 1)[1])
        bilgi = _json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
            {"action": "query", "titles": f"File:{dosya}", "prop": "imageinfo", "iiprop": "url|extmetadata",
             "format": "json"}))
        sayfa = next(iter(bilgi["query"]["pages"].values()))
        ii = (sayfa.get("imageinfo") or [{}])[0]
        sonuc.append({"qid": b["item"]["value"].rsplit("/", 1)[1], "etiket": b["itemLabel"]["value"],
                      "url": ii.get("url"), "commons_dosya": dosya,
                      "lisans": ((ii.get("extmetadata") or {}).get("LicenseShortName") or {}).get("value")})
    return sonuc


def getir(url: str, sinir: int = EN_BUYUK_BAYT) -> tuple[int, str, str, bytes]:
    """(durum, son_url, içerik türü, gövde)"""
    istek = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "tr-TR"})
    try:
        with urllib.request.urlopen(istek, timeout=20) as y:
            return y.status, y.geturl(), y.headers.get_content_type(), y.read(sinir)
    except urllib.error.HTTPError as e:
        return e.code, e.geturl(), e.headers.get_content_type() if e.headers else "", b""


def _katla(s: str) -> str:
    tablo = str.maketrans("ıİşŞğĞüÜöÖçÇ", "iissgguuoocc")
    return re.sub(r"[^a-z0-9]", "", s.translate(tablo).lower())


def _ana_sayfa_baglantisi(oge, taban: str) -> bool:
    """Öğe, sitenin ana sayfasına giden bir bağlantının içinde ya da sayfanın üst başlığında mı?
    Sitenin kendi logosu neredeyse her zaman böyledir; sponsor kulüp, sosyal medya ve uygulama mağazası
    simgeleri ise başka sitelere bağlanır ve çoğunlukla sayfanın altındadır."""
    for ust in oge.parents:
        if ust.name == "header":
            return True
        if ust.name == "a" and ust.get("href") is not None:
            if ust["href"].strip() in ("/", "./", "#", ""):
                return True
            hedef = urlsplit(urljoin(taban, ust["href"]))
            ayni_site = (hedef.hostname or "").removeprefix("www.") == (urlsplit(taban).hostname or "").removeprefix("www.")
            return ayni_site and hedef.path in ("", "/")
    return False


def adaylar(html: bytes, taban: str, marka_sozcukleri: list[str]) -> tuple[list[tuple[str, str]], BeautifulSoup, list[dict]]:
    """(tür, adres) adayları, ayrıştırılmış sayfa ve elenen adaylar (gerekçesiyle).
    Adında "logo" geçen bir görsel ancak (a) dosya adında/alt metninde markanın kendi adı geçiyorsa ya da
    (b) ana sayfa bağlantısının içinde/üst başlıktaysa aday sayılır. 02.12.2026'da bu kural yokken Paribu
    için kulüp logoları (Galatasaray, Fenerbahçe), Migros için Instagram simgesi aday olarak gelmişti."""
    soup = BeautifulSoup(html, "html.parser")
    sozcukler = [k for k in (_katla(s) for s in marka_sozcukleri) if len(k) >= 3]
    sonuc: list[tuple[str, str]] = []
    elenen: list[dict] = []

    def markali(metin: str) -> bool:
        return any(k in _katla(metin) for k in sozcukler)

    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or ""
        nitelik = " ".join([src, img.get("alt", ""), " ".join(img.get("class", [])), img.get("id", "")])
        if not src or src.startswith("data:") or not LOGO.search(nitelik):
            continue
        adres = urljoin(taban, src)
        if markali(Path(urlsplit(src).path).name + " " + img.get("alt", "")) or _ana_sayfa_baglantisi(img, taban):
            sonuc.append(("img_logo", adres))
        else:
            elenen.append({"adres": adres, "neden": "marka adı yok ve ana sayfa bağlantısı/üst başlık içinde değil"})
    for i, svg in enumerate(soup.find_all("svg")):
        # SVG'nin kendisi ve en yakın iki üst öğesi (genelde <a class="logo"><svg>...)
        ogeler = [svg, *list(svg.parents)[:2]]
        nitelik = " ".join(f"{' '.join(o.get('class') or [])} {o.get('id') or ''} {o.get('aria-label') or ''}"
                           for o in ogeler if hasattr(o, "get"))
        if not LOGO.search(nitelik):
            continue
        if markali(nitelik + " " + svg.get_text(" ")) or _ana_sayfa_baglantisi(svg, taban):
            sonuc.append(("svg_logo", f"satir_ici_svg:{i}"))
        else:
            elenen.append({"adres": f"satır içi SVG #{i}", "neden": "marka adı yok ve ana sayfa bağlantısı/üst başlık içinde değil"})
    for link in soup.find_all("link", href=True):
        rel = " ".join(link.get("rel", [])).lower()
        if "apple-touch-icon" in rel:
            sonuc.append(("apple_touch_icon", urljoin(taban, link["href"])))
        elif "icon" in rel:
            sonuc.append(("favicon", urljoin(taban, link["href"])))
    for meta in soup.find_all("meta"):
        if (meta.get("property") or meta.get("name") or "").lower() == "og:image" and meta.get("content"):
            sonuc.append(("og_image", urljoin(taban, meta["content"])))
    gorulen, tekil = set(), []
    for tur, adres in sonuc:
        if adres not in gorulen:
            gorulen.add(adres)
            tekil.append((tur, adres))
    return tekil, soup, elenen


def _commons(url: str) -> tuple[int, str, str, bytes]:
    istek = urllib.request.Request(url, headers={"User-Agent": PROJE_UA})
    with urllib.request.urlopen(istek, timeout=30) as y:
        return y.status, y.geturl(), y.headers.get_content_type(), y.read(EN_BUYUK_BAYT)


def topla(marka: dict) -> dict:
    alan = marka["resmi_alan_adlari"][0]
    hedef = LOGOLAR / marka["id"]
    rapor = {"marka": marka["id"], "alan": alan, "dosyalar": _mevcut(hedef), "hatalar": []}
    sayfa = None
    for aday_url in (f"https://{alan}/", f"https://www.{alan}/"):
        try:
            durum, son, tur, govde = getir(aday_url, 3_000_000)
        except Exception as e:  # noqa: BLE001 - ağ hataları kayda geçer
            rapor["hatalar"].append(f"{aday_url}: {type(e).__name__}: {e}"[:200])
            continue
        if durum < 400 and govde:
            sayfa = (son, govde)
            break
        rapor["hatalar"].append(f"{aday_url}: HTTP {durum}")
    liste, svgler = [], []
    if sayfa:
        taban, html = sayfa
        rapor["ana_sayfa"] = taban
        sozcukler = marka["anahtar_sozcukler"] + [marka["ad"]] + [a.split(".")[0] for a in marka["resmi_alan_adlari"]]
        liste, soup, rapor["elenen_adaylar"] = adaylar(html, taban, sozcukler)
        liste = liste[:EN_FAZLA_ADAY]
        svgler = soup.find_all("svg")
    try:
        wd = wikidata_logolari(alan)
    except Exception as e:  # noqa: BLE001
        wd = []
        rapor["hatalar"].append(f"wikidata: {type(e).__name__}: {e}"[:200])
    rapor["wikidata"] = wd
    liste += [("wikidata_p154", w["url"]) for w in wd if w.get("url")]
    if not liste:
        return rapor
    _indir(liste, svgler, sayfa[0] if sayfa else None, hedef, rapor)
    return rapor


def _indir(liste: list[tuple[str, str]], svgler: list, taban: str | None, hedef: Path, rapor: dict) -> None:
    """Adayları indirip `rapor["dosyalar"]`a ekler ve kaynak.json'u yazar. Numaralandırma mevcut dosyalardan
    devam eder; aynı içerik (SHA-256) zaten kayıtlıysa yeniden eklenmez, böylece önceki seçim kodları korunur."""
    hedef.mkdir(parents=True, exist_ok=True)
    kayitli = {d["sha256"] for d in rapor["dosyalar"]}
    for tur, adres in liste:
        n = len(rapor["dosyalar"]) + 1
        zaman = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        if adres.startswith("satir_ici_svg:"):
            veri, icerik = str(svgler[int(adres.split(":")[1])]).encode("utf-8"), "image/svg+xml"
            kaynak = f"{taban} (satır içi SVG)"
        else:
            try:
                durum, _, icerik, veri = (getir(adres) if tur != "wikidata_p154" else _commons(adres))
            except Exception as e:  # noqa: BLE001
                rapor["hatalar"].append(f"{adres}: {type(e).__name__}"[:200])
                continue
            if durum >= 400 or not veri or not (icerik.startswith("image/") or adres.lower().endswith(".svg")):
                rapor["hatalar"].append(f"{adres}: HTTP {durum} {icerik}"[:200])
                continue
            kaynak = adres
        ozet = hashlib.sha256(veri).hexdigest()
        if ozet in kayitli:
            continue
        kayitli.add(ozet)
        uzanti = UZANTI.get(icerik) or Path(urlsplit(adres).path).suffix.lstrip(".").lower() or "bin"
        ad = f"{n:02d}_{tur}.{uzanti}"
        (hedef / ad).write_bytes(veri)
        rapor["dosyalar"].append({"dosya": ad, "tur": tur, "kaynak": kaynak, "indirme_utc": zaman,
                                  "sha256": ozet, "bayt": len(veri), "icerik_turu": icerik})
        time.sleep(0.5)
    (hedef / "kaynak.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")


def _mevcut(hedef: Path) -> list[dict]:
    """Önceden kayda geçmiş adaylar (Commons, elle, tarayıcı): yeniden toplamada silinmez."""
    yol = hedef / "kaynak.json"
    return json.loads(yol.read_text(encoding="utf-8"))["dosyalar"] if yol.exists() else []


# Resmî sitenin ana sayfasını gerçek tarayıcıyla açan betik. Sayfa yakalayıcının Docker imajında çalışır,
# internete açık ağda ve Tor'suz (resmî site oltalama sayfası değildir). Yalnızca HTML yazılır.
TARAYICI_BETIGI = """
import asyncio, json, sys
from playwright.async_api import async_playwright
JS = "() => [...document.querySelectorAll('[class*=logo i],[id*=logo i]')].map(e => getComputedStyle(e).backgroundImage).filter(b => b && b.startsWith('url(')).map(b => b.slice(5, -2))"
async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(headless=True)
        c = await b.new_context(locale="tr-TR", viewport={"width": 1366, "height": 900}, user_agent=sys.argv[2])
        p = await c.new_page()
        r = await p.goto(sys.argv[1], wait_until="domcontentloaded", timeout=45000)
        await p.wait_for_timeout(6000)
        open("/out/sayfa.html", "w", encoding="utf-8").write(await p.content())
        # class/id'sinde "logo" geçen öğelerin CSS arka plan görselleri (logo <img> değil CSS'te olabilir)
        css = await p.evaluate(JS)
        open("/out/css_logolar.json", "w").write(json.dumps(sorted(set(css))))
        print(r.status if r else 0, p.url)
        await b.close()
asyncio.run(main())
"""
TARAYICI_IMAJI = "adli-oltalama-crawler:1.65.2"
TARAYICI_AGI = "adli-net"


def tarayici_ile_topla(marka: dict) -> dict:
    """Düz istekle boş ya da JavaScript'le oluşan ana sayfalar için: sayfa gerçek tarayıcıda açılır, oluşan
    HTML'den aynı kurallarla logo adayları çıkarılır. Adaylar mevcut kayda eklenir; oluşturulan HTML'nin
    SHA-256 özeti ve UTC zamanı kaynak.json'a yazılır."""
    alan = marka["resmi_alan_adlari"][0]
    hedef = LOGOLAR / marka["id"]
    rapor = {"marka": marka["id"], "alan": alan, "dosyalar": _mevcut(hedef), "hatalar": []}
    yol = hedef / "kaynak.json"
    if yol.exists():
        eski = json.loads(yol.read_text(encoding="utf-8"))
        rapor = {**eski, "dosyalar": rapor["dosyalar"], "hatalar": eski.get("hatalar", [])}
    gecici = KLASOR.parent / "data" / "resmi_sayfa" / marka["id"]  # Docker'ın görebildiği proje klasörü
    gecici.mkdir(parents=True, exist_ok=True)
    gecici.chmod(0o777)
    (gecici / "betik.py").write_text(TARAYICI_BETIGI, encoding="utf-8")
    url = f"https://{alan}/" if PSL(alan).subdomain else f"https://www.{alan}/"  # hgs.ptt.gov.tr olduğu gibi
    zaman = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    c = subprocess.run(["docker", "run", "--rm", "--network", TARAYICI_AGI, "--cap-drop=ALL",
                        "--security-opt", "no-new-privileges", "-v", f"{gecici}:/out", TARAYICI_IMAJI,
                        "python", "/out/betik.py", url, UA], capture_output=True, text=True, timeout=120)
    html_yolu = gecici / "sayfa.html"
    if c.returncode != 0 or not html_yolu.exists():
        rapor["hatalar"].append(f"tarayici {url}: {(c.stderr or c.stdout).strip().splitlines()[-1:]}"[:200])
        return rapor
    durum, son = c.stdout.strip().split(" ", 1)
    html = html_yolu.read_bytes()
    rapor["tarayici_sayfasi"] = {"adres": url, "son_adres": son, "http_durum": int(durum), "zaman_utc": zaman,
                                 "html_sha256": hashlib.sha256(html).hexdigest(), "html_bayt": len(html),
                                 "imaj": TARAYICI_IMAJI}
    if int(durum) >= 400:
        rapor["hatalar"].append(f"tarayici {url}: HTTP {durum}")
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
        return rapor
    sozcukler = marka["anahtar_sozcukler"] + [marka["ad"]] + [a.split(".")[0] for a in marka["resmi_alan_adlari"]]
    liste, soup, rapor["tarayici_elenen_adaylar"] = adaylar(html, son, sozcukler)
    css_yolu = gecici / "css_logolar.json"
    css = json.loads(css_yolu.read_text(encoding="utf-8")) if css_yolu.exists() else []
    liste = [(f"tarayici_{t}", a) for t, a in liste[:EN_FAZLA_ADAY]]
    liste += [("tarayici_css_logo", a) for a in css[:EN_FAZLA_ADAY] if a.startswith("http")]
    _indir(liste, soup.find_all("svg"), son, hedef, rapor)
    return rapor


def commons_ekle(marka_id: str, baslik: str) -> dict:
    """Wikimedia Commons'taki bir dosyayı (ör. "File:Amazon logo.svg") lisans bilgisiyle aday olarak ekler.
    Resmî sitesi bot korumalı ve Wikidata'da logosu olmayan kurumlar için."""
    bilgi = _json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "query", "titles": baslik, "prop": "imageinfo", "iiprop": "url|extmetadata", "format": "json"}))
    ii = (next(iter(bilgi["query"]["pages"].values())).get("imageinfo") or [None])[0]
    if not ii:
        raise ValueError(f"Commons'ta bulunamadı: {baslik}")
    _, _, icerik, veri = _commons(ii["url"])
    hedef = LOGOLAR / marka_id
    hedef.mkdir(parents=True, exist_ok=True)
    kayit_yolu = hedef / "kaynak.json"
    rapor = (json.loads(kayit_yolu.read_text(encoding="utf-8")) if kayit_yolu.exists()
             else {"marka": marka_id, "dosyalar": [], "hatalar": []})
    uzanti = UZANTI.get(icerik) or Path(urlsplit(ii["url"]).path).suffix.lstrip(".").lower() or "bin"
    ad = f"{len(rapor['dosyalar']) + 1:02d}_commons.{uzanti}"
    (hedef / ad).write_bytes(veri)
    kayit = {"dosya": ad, "tur": "commons_arama", "kaynak": ii["url"], "commons_dosya": baslik,
             "lisans": ((ii.get("extmetadata") or {}).get("LicenseShortName") or {}).get("value"),
             "indirme_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "sha256": hashlib.sha256(veri).hexdigest(), "bayt": len(veri), "icerik_turu": icerik}
    rapor["dosyalar"].append(kayit)
    kayit_yolu.write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    return kayit


def elle_ekle(marka_id: str, dosya: Path, kaynak: str) -> dict:
    """Bot korumalı sitelerden tarayıcıyla kaydedilen logoyu kayda geçirir (SHA-256 + UTC + kaynak)."""
    hedef = LOGOLAR / marka_id
    hedef.mkdir(parents=True, exist_ok=True)
    kayit_yolu = hedef / "kaynak.json"
    rapor = (json.loads(kayit_yolu.read_text(encoding="utf-8")) if kayit_yolu.exists()
             else {"marka": marka_id, "dosyalar": [], "hatalar": []})
    veri = dosya.read_bytes()
    ad = f"{len(rapor['dosyalar']) + 1:02d}_elle{dosya.suffix.lower()}"
    (hedef / ad).write_bytes(veri)
    kayit = {"dosya": ad, "tur": "elle", "kaynak": kaynak,
             "indirme_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "sha256": hashlib.sha256(veri).hexdigest(), "bayt": len(veri), "icerik_turu": None}
    rapor["dosyalar"].append(kayit)
    kayit_yolu.write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    return kayit


def secim_sayfasi(markalar: list[dict]) -> Path:
    """Tüm adayları marka marka gösteren yerel HTML (seçimi kolaylaştırmak için; yayımlanmaz).
    Her aday, içeriğinin SHA-256 özetinin ilk 8 karakteriyle anılır: logolar yeniden toplansa da kod değişmez
    (dosya numaraları değişebilir). Görsele tıklamak onu seçer; alttaki düğme seçimleri metin olarak verir.
    Görseller <img> ile gösterilir: SVG içindeki betikler bu yolla çalışmaz. Beyaz logolar görünsün diye
    her görsel açık ve koyu zeminde iki kez gösterilir."""
    satirlar = []
    for m in markalar:
        kayit_yolu = LOGOLAR / m["id"] / "kaynak.json"
        dosyalar = json.loads(kayit_yolu.read_text(encoding="utf-8"))["dosyalar"] if kayit_yolu.exists() else []
        secili = set(m.get("logolar") or [])
        kutular = "".join(
            f'<figure data-marka="{m["id"]}" data-kod="{d["sha256"][:8]}" '
            f'class="{"secili" if d["sha256"][:8] in secili else ""}">'
            f'<div class="ikili"><img src="{m["id"]}/{d["dosya"]}" alt=""><img class="koyu" src="{m["id"]}/{d["dosya"]}" alt=""></div>'
            f'<figcaption><b>{d["sha256"][:8]}</b> · {d["tur"]}<br><small title="{d["kaynak"]}">'
            f'{d["kaynak"][-48:]}</small></figcaption></figure>' for d in dosyalar) \
            or "<p class='yok'>aday yok: elle eklenmeli</p>"
        satirlar.append(f"<section><h2>{m['id']} <small>{m['ad']}</small></h2><div class='kutular'>{kutular}</div></section>")
    yol = LOGOLAR / "secim.html"
    yol.write_text(
        "<!doctype html><meta charset='utf-8'><title>Logo adayları</title><style>"
        "body{font:14px system-ui;margin:2rem;background:#f4f4f4}section{background:#fff;margin:1rem 0;padding:1rem}"
        ".kutular{display:flex;flex-wrap:wrap;gap:1rem}figure{margin:0;width:230px;cursor:pointer;padding:6px;"
        "border:2px solid transparent;border-radius:6px}figure:hover{border-color:#999}"
        ".ikili{display:flex;gap:4px}.ikili img{width:110px;height:70px;object-fit:contain;background:#fff;"
        "border:1px solid #ddd}.ikili img.koyu{background:#222}figcaption{font-size:12px;word-break:break-all}"
        "figure.secili{border-color:#1a7f37;background:#e9f7ee}.yok{color:#b00}"
        "#cikti{position:sticky;bottom:0;background:#fff;padding:1rem;border-top:2px solid #333}"
        "textarea{width:100%;height:8rem;font:12px monospace}</style>"
        "<h1>Logo adayları</h1><p>Her marka için <b>kurumun asıl logosunu</b> tıklayarak seçin (birden fazla "
        "seçilebilir; alt marka, kampanya görseli, sosyal medya simgesi seçmeyin). Her görsel açık ve koyu zeminde "
        "gösteriliyor. Kod (kalın yazı) dosyanın içeriğinden üretilir, yeniden toplamada değişmez.</p>"
        + "".join(satirlar) +
        "<div id='cikti'><button onclick='ver()'>Seçimleri metin olarak ver</button> "
        "<span id='sayi'></span><textarea id='metin' readonly></textarea></div>"
        "<script>"
        "document.querySelectorAll('figure').forEach(f=>f.addEventListener('click',()=>{f.classList.toggle('secili');ver();}));"
        "function ver(){const s={};document.querySelectorAll('figure.secili').forEach(f=>{"
        "(s[f.dataset.marka]=s[f.dataset.marka]||[]).push(f.dataset.kod)});"
        "document.getElementById('metin').value=Object.entries(s).map(([m,k])=>m+': '+k.join(', ')).join('\\n');"
        "document.getElementById('sayi').textContent=Object.keys(s).length+' marka seçildi';}"
        "</script>",
        encoding="utf-8")
    return yol


def gitignore_yaz(markalar: list[dict]) -> Path:
    """Git'e yalnızca insanın seçtiği logolar ve tüm kaynak.json dosyaları girer; seçilmeyen adaylar
    (~12 MB) yerelde kalır. Liste markalar.yaml'daki `logolar` kodlarından üretilir."""
    satirlar = ["# Otomatik üretilir: uv run python -m brands.logo_topla --sayfa", "*/*", "!*/kaynak.json"]
    for m in markalar:
        kayit_yolu = LOGOLAR / m["id"] / "kaynak.json"
        if not kayit_yolu.exists():
            continue
        secili = set(m.get("logolar") or [])
        for d in json.loads(kayit_yolu.read_text(encoding="utf-8"))["dosyalar"]:
            if d["sha256"][:8] in secili:
                satirlar.append(f"!{m['id']}/{d['dosya']}")
    yol = LOGOLAR / ".gitignore"
    yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    return yol


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--marka", nargs="*", help="yalnızca bu markalar (varsayılan: hepsi)")
    p.add_argument("--elle", nargs=3, metavar=("MARKA", "DOSYA", "KAYNAK_URL"),
                   help="tarayıcıyla kaydedilmiş bir logoyu kayda geçir")
    p.add_argument("--sayfa", action="store_true", help="yalnızca seçim sayfasını yeniden üret")
    p.add_argument("--tarayici", action="store_true",
                   help="ana sayfayı gerçek tarayıcıda (Docker) aç; JavaScript'le oluşan sayfalar için")
    p.add_argument("--commons", nargs=2, metavar=("MARKA", "DOSYA_BASLIGI"),
                   help='Wikimedia Commons dosyasını aday olarak ekle, ör. amazon "File:Amazon logo.svg"')
    a = p.parse_args()
    markalar = yaml.safe_load((KLASOR / "markalar.yaml").read_text(encoding="utf-8"))["markalar"]
    if a.commons:
        k = commons_ekle(*a.commons)
        print(f"Eklendi: {a.commons[0]}/{k['dosya']} kod={k['sha256'][:8]} lisans={k['lisans']}")
    elif a.elle:
        k = elle_ekle(a.elle[0], Path(a.elle[1]), a.elle[2])
        print(f"Eklendi: {a.elle[0]}/{k['dosya']} sha256={k['sha256']}")
    elif not a.sayfa:
        hedefler = [m for m in markalar if not a.marka or m["id"] in a.marka]
        basarili = 0
        for m in hedefler:
            r = tarayici_ile_topla(m) if a.tarayici else topla(m)
            logolu = [d for d in r["dosyalar"] if d["tur"].removeprefix("tarayici_") in ("img_logo", "svg_logo", "wikidata_p154")]
            basarili += bool(r["dosyalar"])
            print(f"{m['id']:<12} {len(r['dosyalar'])} dosya ({len(logolu)} logo adayı)"
                  + (f"  HATA: {r['hatalar'][0]}" if not r["dosyalar"] and r["hatalar"] else ""))
            time.sleep(1)
        print(f"\n{basarili}/{len(hedefler)} marka için en az bir dosya indirildi")
    print(f"Seçim sayfası: {secim_sayfasi(markalar).relative_to(KLASOR.parent)}")
    gitignore_yaz(markalar)


if __name__ == "__main__":
    main()
