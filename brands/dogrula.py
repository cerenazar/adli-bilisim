"""Marka tabanındaki resmî alan adlarını otomatik ön kontrolden geçirir.

Her alan adı için: DNS çözümleniyor mu, https://alan_adi/ hangi adrese yönleniyor, HTTP durumu
ve sayfa başlığı ne, başlıkta markanın anahtar sözcüklerinden biri geçiyor mu.
Sonuç brands/dogrulama/<tarih>.json dosyasına yazılır. Bu bir ön kontrol; "resmî" kararını
insan verir (markalar.yaml'da insan_onayi).

Kullanım: uv run python -m brands.dogrula
"""

from __future__ import annotations

import html
import http.client
import json
import re
import socket
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import truststore
import yaml

# Python'un kendi sertifika deposu bazı Türk kurum sitelerinin zincirini doğrulayamıyor;
# tarayıcıların da kullandığı macOS sistem güven deposunu kullan.
truststore.inject_into_ssl()

KLASOR = Path(__file__).resolve().parent
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")
BASLIK = re.compile(rb"<title[^>]*>(.*?)</title>", re.I | re.S)


def katla(s: str) -> str:
    """Türkçe karakterleri ASCII'ye indirip küçük harfe çevirir (karşılaştırma için)."""
    tablo = str.maketrans("ıİşŞğĞüÜöÖçÇ", "iissgguuoocc")
    return s.translate(tablo).lower()


def kontrol(alan_adi: str) -> dict:
    sonuc: dict = {"alan_adi": alan_adi}
    try:
        sonuc["ip"] = sorted({a[4][0] for a in socket.getaddrinfo(alan_adi, 443)})[:4]
    except socket.gaierror as e:
        sonuc["hata"] = f"DNS: {e}"
        return sonuc
    sonuc = _getir(alan_adi, sonuc)
    # Kök alan adı yanıt vermiyorsa www. ile bir kez dene (ör. toki.gov.tr kökte 404 veriyor)
    if (sonuc.get("hata") or sonuc.get("http_durum", 200) >= 400) and not alan_adi.startswith("www."):
        www = _getir(f"www.{alan_adi}", {"alan_adi": alan_adi, "ip": sonuc.get("ip")})
        if not www.get("hata") and www.get("http_durum", 500) < 400:
            www["not"] = f"kök başarısız ({sonuc.get('hata') or sonuc.get('http_durum')}), www. ile denendi"
            sonuc = www
    return sonuc


def _getir(host: str, sonuc: dict) -> dict:
    istek = urllib.request.Request(f"https://{host}/", headers={"User-Agent": UA, "Accept-Language": "tr-TR"})
    try:
        with urllib.request.urlopen(istek, timeout=20) as y:
            sonuc["http_durum"] = y.status
            sonuc["son_url"] = y.geturl()
            try:
                govde = y.read(500_000)
            except http.client.IncompleteRead as e:  # sunucu bağlantıyı erken kapattı; gelen kısım yeter
                govde = e.partial
    except urllib.error.HTTPError as e:
        sonuc["http_durum"], sonuc["son_url"], govde = e.code, e.geturl(), e.read(500_000)
    except Exception as e:  # noqa: BLE001 - ağ hataları çeşitli; hepsini kayda geçiriyoruz
        sonuc["hata"] = f"{type(e).__name__}: {e}"
        return sonuc
    m = BASLIK.search(govde)
    sonuc["baslik"] = html.unescape(m.group(1).decode("utf-8", "replace")).strip()[:200] if m else None
    return sonuc


def main() -> None:
    markalar = yaml.safe_load((KLASOR / "markalar.yaml").read_text(encoding="utf-8"))["markalar"]
    zaman = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    rapor = {"kontrol_utc": zaman, "sonuclar": []}
    for m in markalar:
        sozcukler = [katla(s) for s in m["anahtar_sozcukler"]] + [katla(m["ad"])]
        for alan in m["resmi_alan_adlari"]:
            s = kontrol(alan)
            s["marka"] = m["id"]
            baslik = katla(s.get("baslik") or "")
            s["baslikta_marka_var"] = any(k in baslik for k in sozcukler)
            rapor["sonuclar"].append(s)
            durum = s.get("hata") or f"{s['http_durum']} {s['son_url']}"
            isaret = "OK " if s.get("baslikta_marka_var") and not s.get("hata") else "?? "
            print(f"{isaret}{m['id']:<12} {alan:<22} {durum[:60]:<60} | {s.get('baslik')}")
    cikti = KLASOR / "dogrulama" / f"{zaman[:10]}.json"
    cikti.parent.mkdir(exist_ok=True)
    cikti.write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRapor: {cikti.relative_to(KLASOR.parent)}")


if __name__ == "__main__":
    main()
