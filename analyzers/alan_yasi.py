"""Alan adı yaşı: RDAP ile alan adının kayıt tarihini sorgular.

RDAP, WHOIS'in yerini alan, kayıt kuruluşlarının JSON döndüren resmî sorgu protokolüdür. Hangi
uzantının hangi sunucuda sorgulanacağı IANA'nın önyükleme dosyasında yazar
(https://data.iana.org/rdap/dns.json). Sunucuya yalnızca alan adının kendisi gönderilir.

Sınırlılıklar:
  - .tr (ayrıca .de, .ph, .se gibi bazı ülke uzantıları) IANA dosyasında yok (02.12.2026 kontrol
    edildi); bunlar "rdap_yok" kalır.
  - duckdns.org, vercel.app gibi paylaşımlı hizmetlerdeki adreslerin yaşı ölçülemez: kayıt tarihi
    hizmetin kendi alan adına aittir. Bunlar "paylasimli" olarak işaretlenir, sorgulanmaz.
  - Kaldırılmış (silinmiş) alan adları 404 döner: "bulunamadi".

Delil zinciri: Her ham yanıt data/rdap/<alan>.json dosyasına yazılır; SHA-256 özeti ve UTC sorgu
zamanı veritabanına (alan_kayit tablosu) kaydedilir.
Kullanım: uv run python -m analyzers.alan_yasi --limit 100
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sqlite3
import time
import urllib.error
import urllib.request
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import tldextract
import truststore

from analyzers.url import EK_PAYLASIMLI, PSL, refang
from collector.sgb import USER_AGENT

truststore.inject_into_ssl()

KOK = Path(__file__).resolve().parent.parent
DB = KOK / "data" / "sgb.sqlite"
KLASOR = KOK / "data" / "rdap"
IANA_DNS = "https://data.iana.org/rdap/dns.json"
ICANN = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None, include_psl_private_domains=False)
ISTEKLER_ARASI_SN = 1.5
log = logging.getLogger("alan_yasi")

SEMA = """
CREATE TABLE IF NOT EXISTS alan_kayit (
    alan TEXT PRIMARY KEY,          -- sorgulanan kayıtlı alan adı (ICANN düzeyi)
    sorgu_utc TEXT NOT NULL,
    durum TEXT NOT NULL,            -- tamam | bulunamadi | rdap_yok | paylasimli | hata
    kayit_tarihi TEXT,              -- registration olayı (YYYY-MM-DD)
    son_degisiklik TEXT,
    bitis_tarihi TEXT,
    kayit_kurulusu TEXT,            -- registrar
    rdap_sunucu TEXT,
    ham_dosya TEXT,
    ham_sha256 TEXT,
    hata TEXT
);
"""


def http_get(url: str, zaman_asimi: float = 20) -> tuple[int, bytes]:
    istek = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rdap+json"})
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as y:
            return y.status, y.read(2_000_000)
    except urllib.error.HTTPError as e:
        return e.code, e.read(200_000)


def onyukleme(getter=http_get) -> dict[str, str]:
    """uzantı -> RDAP sunucu adresi. IANA dosyası 7 günde bir yenilenir."""
    yol = KLASOR / "iana_dns.json"
    if not yol.exists() or datetime.now(UTC).timestamp() - yol.stat().st_mtime > 7 * 86400:
        durum, govde = getter(IANA_DNS)
        if durum != 200:
            raise RuntimeError(f"IANA önyükleme dosyası alınamadı: HTTP {durum}")
        KLASOR.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(govde)
    veri = json.loads(yol.read_text(encoding="utf-8"))
    return {tld.lower(): sunucular[0].rstrip("/") + "/" for tldler, sunucular in veri["services"] for tld in tldler}


def sorgu_alani(adres: str) -> tuple[str | None, str | None]:
    """(sorgulanacak alan, atlama nedeni). Paylaşımlı hizmetlerde yaş anlamsızdır."""
    host = PSL(refang(adres)).fqdn
    ozel = PSL(host)
    if ozel.is_private or ozel.top_domain_under_public_suffix in EK_PAYLASIMLI:
        return None, "paylasimli"
    alan = ICANN(host).top_domain_under_public_suffix
    return (alan or None), (None if alan else "gecersiz")


def olaylari_coz(veri: dict) -> dict:
    sonuc: dict = {}
    for olay in veri.get("events") or []:
        tarih = (olay.get("eventDate") or "")[:10] or None
        eylem = olay.get("eventAction")
        if eylem == "registration":
            sonuc["kayit_tarihi"] = tarih
        elif eylem == "last changed":
            sonuc["son_degisiklik"] = tarih
        elif eylem == "expiration":
            sonuc["bitis_tarihi"] = tarih
    for ent in veri.get("entities") or []:
        if "registrar" in (ent.get("roles") or []):
            for alan in (ent.get("vcardArray") or [None, []])[1]:
                if alan and alan[0] == "fn":
                    sonuc["kayit_kurulusu"] = alan[3]
    return sonuc


def sorgula(alan: str, sunucular: dict[str, str], getter=http_get) -> dict:
    zaman = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    kayit = {"alan": alan, "sorgu_utc": zaman}
    tld = alan.rsplit(".", 1)[-1]
    if tld not in sunucular:
        return kayit | {"durum": "rdap_yok"}
    sunucu = sunucular[tld]
    kayit["rdap_sunucu"] = sunucu
    try:
        durum, govde = getter(f"{sunucu}domain/{alan}")
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
        return kayit | {"durum": "hata", "hata": f"{type(e).__name__}: {e}"[:300]}
    KLASOR.mkdir(parents=True, exist_ok=True)
    ham = KLASOR / f"{alan}.json"
    ham.write_bytes(govde)
    kayit |= {"ham_dosya": str(ham.relative_to(KOK)), "ham_sha256": hashlib.sha256(govde).hexdigest()}
    if durum == 404:
        return kayit | {"durum": "bulunamadi"}
    if durum != 200:
        return kayit | {"durum": "hata", "hata": f"HTTP {durum}"}
    try:
        return kayit | {"durum": "tamam"} | olaylari_coz(json.loads(govde))
    except (json.JSONDecodeError, AttributeError, IndexError, TypeError) as e:
        return kayit | {"durum": "hata", "hata": f"çözümlenemedi: {e}"[:300]}


def kaydet(db: sqlite3.Connection, k: dict) -> None:
    sutunlar = ["alan", "sorgu_utc", "durum", "kayit_tarihi", "son_degisiklik", "bitis_tarihi",
                "kayit_kurulusu", "rdap_sunucu", "ham_dosya", "ham_sha256", "hata"]
    db.execute(f"INSERT OR REPLACE INTO alan_kayit ({','.join(sutunlar)}) VALUES ({','.join('?' * len(sutunlar))})",
               [k.get(s) for s in sutunlar])
    db.commit()


def kayit_tarihi(db: sqlite3.Connection, adres: str) -> date | None:
    """Çelişki/rapor modülleri için: veritabanında varsa alan adının kayıt tarihi."""
    alan, _ = sorgu_alani(adres)
    if not alan:
        return None
    satir = db.execute("SELECT kayit_tarihi FROM alan_kayit WHERE alan=? AND durum='tamam'", (alan,)).fetchone()
    return date.fromisoformat(satir[0]) if satir and satir[0] else None


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, default=100)
    p.add_argument("--hata-tekrar-saat", type=int, default=24, help="hatalı sorgular bu kadar saat sonra yinelenir")
    a = p.parse_args()
    logging.Formatter.converter = time.gmtime
    logging.basicConfig(level=logging.INFO, format="%(asctime)sZ %(levelname)s %(message)s")
    db = sqlite3.connect(DB)
    db.executescript(SEMA)
    sinir = (datetime.now(UTC) - timedelta(hours=a.hata_tekrar_saat)).strftime("%Y-%m-%dT%H:%M:%SZ")
    bilinen = {r[0]: (r[1], r[2]) for r in db.execute("SELECT alan, durum, sorgu_utc FROM alan_kayit")}
    sunucular = onyukleme()
    sayac: dict[str, int] = {}
    yapilan = 0
    for (url,) in db.execute("SELECT url FROM sgb_kayit ORDER BY id DESC").fetchall():
        alan, neden = sorgu_alani(url)
        if not alan:
            continue
        onceki = bilinen.get(alan)
        if onceki and not (onceki[0] == "hata" and onceki[1] < sinir):
            continue
        if yapilan >= a.limit:
            break
        k = sorgula(alan, sunucular)
        kaydet(db, k)
        bilinen[alan] = (k["durum"], k["sorgu_utc"])
        sayac[k["durum"]] = sayac.get(k["durum"], 0) + 1
        yapilan += 1
        if k.get("rdap_sunucu"):
            time.sleep(ISTEKLER_ARASI_SN)  # aynı kayıt kuruluşuna art arda yüklenmemek için
    log.info("RDAP: %d alan sorgulandı %s", yapilan, sayac)


if __name__ == "__main__":
    main()
