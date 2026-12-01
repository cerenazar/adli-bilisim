"""Konteyner İÇİNDE çalışan sayfa yakalayıcı. Kişisel makinede doğrudan çalıştırılmaz.

Girdi : /jobs/jobs.json  ->  [{"yakalama_id": "...", "url": "https://alanadi/"}, ...]
Çıktı : /out/<yakalama_id>/
          shot.png        ekran görüntüsü (görünür alan; Phishpedia ile aynı ad)
          html.txt        tarayıcının oluşturduğu son DOM
          ilk_yanit.html  ana belgenin sunucudan gelen ham gövdesi (varsa)
          info.json       meta veri + yukarıdaki dosyaların SHA-256 özetleri

Güvenlik kuralları (CLAUDE.md):
  - Hiçbir forma veri girilmez, hiçbir öğeye tıklanmaz, klavye/fare olayı üretilmez.
  - Dosya indirme kapalı (accept_downloads=False), açılır pencereler hemen kapatılır.
  - Service worker engelli; çerez/depolama kaydedilmez, her site yeni ve boş bir bağlamda açılır.
  - Yalnızca hedef sayfanın kendisi yüklenir; dizin gezinmesi yapılmaz (mağdur verisi riski).

Mobil öykünme: Oltalama SMS'leri telefonda açılır ve birçok oltalama kiti masaüstü
ziyaretçilere farklı içerik gösterir (cloaking). Bu yüzden Türkçe yerel ayarlı bir iPhone
profili kullanılır. Bu bir yöntem tercihidir ve raporda belirtilmelidir.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import socket
import sys
from datetime import UTC, datetime
from pathlib import Path

from playwright.async_api import Error as PWError
from playwright.async_api import async_playwright

GOREV_DOSYASI = Path("/jobs/jobs.json")
CIKTI = Path("/out")
ESZAMANLI = 3
# Tor üzerinden SOCKS5 vekil (run.py verir). Boşsa doğrudan bağlanılır.
PROXY = os.environ.get("PROXY") or None
GIT_ZAMAN_ASIMI_MS = 60_000 if PROXY else 30_000
ISS_ENGEL_ISARETI = "/landpage"  # Türkiye'deki ISS engelleme sayfasına yönlendirme (88.255.216.16/landpage)
SAKIN_BEKLEME_MS = 8_000
CIHAZ = "iPhone 13"
HTTP_DENENECEK_HATALAR = ("ERR_CONNECTION_REFUSED", "ERR_SSL", "ERR_CERT", "ERR_CONNECTION_RESET",
                          "ERR_CONNECTION_CLOSED", "ERR_TIMED_OUT")


def simdi_utc() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha256(yol: Path) -> str | None:
    return hashlib.sha256(yol.read_bytes()).hexdigest() if yol.exists() else None


def tr_erisim_kontrolu(host: str) -> dict:
    """Alan adı Türkiye'deki bağlantıdan engelli mi? Tarayıcı kullanmadan, doğrudan (vekilsiz) tek bir
    düz HTTP isteği atar ve yalnızca durum satırı ile Location başlığına bakar. Sayfa içeriği alınmaz."""
    sonuc: dict = {"zaman_utc": simdi_utc()}
    try:
        with socket.create_connection((host, 80), timeout=10) as s:
            s.sendall(f"HEAD / HTTP/1.1\r\nHost: {host}\r\nUser-Agent: Mozilla/5.0\r\nConnection: close\r\n\r\n".encode())
            basliklar = s.recv(2048).decode("latin-1").split("\r\n")
        sonuc["durum_satiri"] = basliklar[0]
        konum = next((b.split(":", 1)[1].strip() for b in basliklar if b.lower().startswith("location:")), None)
        sonuc["location"] = konum
        sonuc["engelli"] = bool(konum and ISS_ENGEL_ISARETI in konum)
    except OSError as e:
        sonuc["hata"] = f"{type(e).__name__}: {e}"[:200]
        sonuc["engelli"] = None  # bilinmiyor (DNS yok, port kapalı vb.)
    return sonuc


async def yakala(tarayici, cihaz: dict, gorev: dict, cikis_ip: str | None) -> dict:
    klasor = CIKTI / gorev["yakalama_id"]
    klasor.mkdir(parents=True, exist_ok=True)
    bilgi: dict = {
        "yakalama_id": gorev["yakalama_id"],
        "hedef_url": gorev["url"],
        "baslangic_utc": simdi_utc(),
        "cihaz_profili": CIHAZ,
        "vekil": PROXY,
        "cikis_ip": cikis_ip,  # sayfanın görüldüğü IP (Tor çıkışı); delil için "nereden bakıldı"
        "yonlendirme_zinciri": [],
        "cerceve_gezinmeleri": [],
        "acilir_pencere_sayisi": 0,
        "indirme_girisimi": False,
        "hata": None,
    }
    baglam = await tarayici.new_context(
        **cihaz,
        locale="tr-TR",
        timezone_id="Europe/Istanbul",
        accept_downloads=False,
        service_workers="block",
        ignore_https_errors=True,  # sahte sitelerde sertifika hataları yaygın; yine de kaydedilir
    )
    sayfa = await baglam.new_page()

    async def acilir_pencere(p):
        bilgi["acilir_pencere_sayisi"] += 1
        await p.close()

    baglam.on("page", lambda p: asyncio.ensure_future(acilir_pencere(p)))
    sayfa.on("download", lambda d: bilgi.__setitem__("indirme_girisimi", True))
    sayfa.on("framenavigated",
             lambda f: f == sayfa.main_frame and bilgi["cerceve_gezinmeleri"].append(f.url))

    host = gorev["url"].split("://", 1)[-1].split("/", 1)[0].split(":", 1)[0]
    bilgi["tr_erisim"] = await asyncio.to_thread(tr_erisim_kontrolu, host)

    try:
        try:
            yanit = await sayfa.goto(gorev["url"], wait_until="domcontentloaded", timeout=GIT_ZAMAN_ASIMI_MS)
        except PWError as e:
            # https bağlantısı kurulamadıysa aynı adresi http ile bir kez dene
            if gorev["url"].startswith("https://") and any(k in str(e) for k in HTTP_DENENECEK_HATALAR):
                bilgi["https_hatasi"] = str(e).splitlines()[0][:300]
                yanit = await sayfa.goto("http://" + gorev["url"][len("https://"):],
                                         wait_until="domcontentloaded", timeout=GIT_ZAMAN_ASIMI_MS)
            else:
                raise
        try:
            await sayfa.wait_for_load_state("networkidle", timeout=SAKIN_BEKLEME_MS)
        except PWError:
            pass  # sürekli istek atan sayfalarda networkidle gelmeyebilir; sorun değil
        await sayfa.wait_for_timeout(1500)

        if yanit is not None:
            # HTTP yönlendirme zinciri (eskiden yeniye)
            zincir, istek = [], yanit.request
            while istek is not None:
                zincir.append(istek.url)
                istek = istek.redirected_from
            bilgi["yonlendirme_zinciri"] = list(reversed(zincir))
            bilgi["http_durum"] = yanit.status
            bilgi["yanit_basliklari"] = await yanit.all_headers()
            bilgi["sunucu_adresi"] = await yanit.server_addr()
            bilgi["tls"] = await yanit.security_details()
            try:
                govde = await yanit.body()
                (klasor / "ilk_yanit.html").write_bytes(govde)
            except PWError:
                pass

        bilgi["son_url"] = sayfa.url
        bilgi["sayfa_basligi"] = await sayfa.title()
        (klasor / "html.txt").write_text(await sayfa.content(), encoding="utf-8")
        await sayfa.screenshot(path=str(klasor / "shot.png"), full_page=False)
    except PWError as e:
        bilgi["hata"] = str(e).splitlines()[0][:500]
    finally:
        bilgi["yakalama_utc"] = simdi_utc()
        await baglam.close()

    bilgi["sha256"] = {ad: sha256(klasor / ad) for ad in ("shot.png", "html.txt", "ilk_yanit.html")}
    (klasor / "info.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=2), encoding="utf-8")
    return bilgi


async def cikis_ip_ogren(tarayici) -> str | None:
    """Tarayıcının internete hangi IP'den çıktığını öğrenir (Tor kontrol servisi)."""
    baglam = await tarayici.new_context()
    try:
        sayfa = await baglam.new_page()
        await sayfa.goto("https://check.torproject.org/api/ip", timeout=GIT_ZAMAN_ASIMI_MS)
        return json.loads(await sayfa.inner_text("body")).get("IP")
    except (PWError, ValueError) as e:
        print(f"Çıkış IP'si öğrenilemedi: {e}", flush=True)
        return None
    finally:
        await baglam.close()


async def main() -> int:
    gorevler = json.loads(GOREV_DOSYASI.read_text(encoding="utf-8"))
    sinir = asyncio.Semaphore(ESZAMANLI)
    async with async_playwright() as pw:
        cihaz = {k: v for k, v in pw.devices[CIHAZ].items() if k != "default_browser_type"}
        tarayici = await pw.chromium.launch(headless=True, proxy={"server": PROXY} if PROXY else None)
        cikis_ip = await cikis_ip_ogren(tarayici)
        print(f"Vekil: {PROXY or 'yok'} | çıkış IP: {cikis_ip}", flush=True)

        async def sinirli(g):
            async with sinir:
                b = await yakala(tarayici, cihaz, g, cikis_ip)
                durum = b.get("http_durum", "-") if not b["hata"] else b["hata"][:60]
                print(f"{g['yakalama_id']} {g['url']} -> {durum}", flush=True)

        await asyncio.gather(*(sinirli(g) for g in gorevler))
        await tarayici.close()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
