"""Resmî kurum sitelerini gerçek tarayıcıyla açar (logo toplama ve alan adı doğrulama için).

Bazı resmî siteler düz HTTP isteğine boş sayfa (JavaScript'le oluşan) ya da bot koruması döndürüyor. Bu modül
sayfayı sayfa yakalayıcının Docker imajındaki Chromium ile açar. Sitenin kendisi oltalama sayfası olmadığı için
internete açık ağda ve Tor'suz açılır; konteyner yine kısıtlıdır (--cap-drop=ALL, no-new-privileges, --rm).

Bir açılışta yazılanlar (`klasor/`):
  sayfa.html        tarayıcının oluşturduğu son DOM
  shot.png          ekran görüntüsü (1366x900)
  css_logolar.json  class/id'sinde "logo" geçen öğelerin CSS arka plan görselleri
  bilgi.json        HTTP durumu, son adres, sayfa başlığı, TLS sertifikası (konu, veren, geçerlilik)
Dönüş değeri bilgi.json'un içeriği + her dosyanın SHA-256 özeti ve UTC zamanı.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

IMAJ = "adli-oltalama-crawler:1.65.2"
AG = "adli-net"  # internete açık Docker ağı (oltalama sayfaları için kullanılan iç ağ DEĞİL)
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

BETIK = """
import asyncio, json, sys
from playwright.async_api import async_playwright
JS = "() => [...document.querySelectorAll('[class*=logo i],[id*=logo i]')].map(e => getComputedStyle(e).backgroundImage).filter(b => b && b.startsWith('url(')).map(b => b.slice(5, -2))"
async def main():
    bilgi = {}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(headless=True)
        c = await b.new_context(locale="tr-TR", viewport={"width": 1366, "height": 900}, user_agent=sys.argv[2])
        p = await c.new_page()
        try:
            r = await p.goto(sys.argv[1], wait_until="domcontentloaded", timeout=45000)
            await p.wait_for_timeout(6000)
            bilgi["http_durum"] = r.status if r else None
            g = await r.security_details() if r else None
            if g:
                bilgi["sertifika"] = {"konu": g.get("subjectName"), "veren": g.get("issuer"),
                                      "protokol": g.get("protocol"), "gecerlilik_bas": g.get("validFrom"),
                                      "gecerlilik_son": g.get("validTo")}
            bilgi["son_url"] = p.url
            bilgi["baslik"] = await p.title()
            open("/out/sayfa.html", "w", encoding="utf-8").write(await p.content())
            await p.screenshot(path="/out/shot.png")
            css = await p.evaluate(JS)
            open("/out/css_logolar.json", "w").write(json.dumps(sorted(set(css))))
        except Exception as e:
            bilgi["hata"] = (type(e).__name__ + ": " + str(e).splitlines()[0])[:200]
        await b.close()
    open("/out/bilgi.json", "w", encoding="utf-8").write(json.dumps(bilgi, ensure_ascii=False))
asyncio.run(main())
"""


def _sha256(yol: Path) -> str | None:
    return hashlib.sha256(yol.read_bytes()).hexdigest() if yol.exists() else None


def ac(url: str, klasor: Path) -> dict:
    """`url`'yi konteynerdeki tarayıcıyla açar; sonuçlar `klasor`e yazılır (Docker'ın görebildiği bir proje
    klasörü olmalı). Altyapı hatasında {"hata": ...} döner."""
    klasor.mkdir(parents=True, exist_ok=True)
    klasor.chmod(0o777)
    for eski in ("sayfa.html", "shot.png", "css_logolar.json", "bilgi.json"):
        (klasor / eski).unlink(missing_ok=True)
    (klasor / "betik.py").write_text(BETIK, encoding="utf-8")
    zaman = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        c = subprocess.run(["docker", "run", "--rm", "--network", AG, "--cap-drop=ALL",
                            "--security-opt", "no-new-privileges", "-v", f"{klasor}:/out", IMAJ,
                            "python", "/out/betik.py", url, UA], capture_output=True, text=True, timeout=150)
    except subprocess.TimeoutExpired:
        return {"adres": url, "zaman_utc": zaman, "hata": "konteyner zaman aşımı"}
    bilgi_yolu = klasor / "bilgi.json"
    if not bilgi_yolu.exists():
        son = (c.stderr or c.stdout).strip().splitlines()[-1:] or ["?"]
        return {"adres": url, "zaman_utc": zaman, "hata": f"konteyner: {son[0]}"[:200]}
    bilgi = json.loads(bilgi_yolu.read_text(encoding="utf-8"))
    for k in ("gecerlilik_bas", "gecerlilik_son"):  # tarayıcı Unix zamanı veriyor
        if isinstance((bilgi.get("sertifika") or {}).get(k), (int, float)):
            bilgi["sertifika"][k] = datetime.fromtimestamp(bilgi["sertifika"][k], UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"adres": url, "zaman_utc": zaman, **bilgi, "imaj": IMAJ,
            "sha256": {ad: _sha256(klasor / ad) for ad in ("sayfa.html", "shot.png")}}
