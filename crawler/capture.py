"""Konteyner İÇİNDE çalışan sayfa yakalayıcı. Kişisel makinede doğrudan çalıştırılmaz.

İki modda çalışır (run.py iki ayrı konteyner başlatır):
  MOD=tr_erisim : İnternete açık ağda, tarayıcısız. Her alan adına Türkiye'deki bağlantıdan tek bir
                  HEAD isteği atar, ISS engeli var mı bakar -> /out/<yakalama_id>/tr_erisim.json
  MOD=yakala    : İnternete ÇIKIŞI OLMAYAN iç ağda (docker network --internal). Tek çıkış yolu Tor
                  vekilidir; WebRTC/UDP dahil hiçbir trafik vekili atlayamaz.

Girdi : /jobs/jobs.json  ->  [{"yakalama_id": "...", "url": "https://alanadi/"}, ...]
Çıktı : /out/<yakalama_id>/
          shot.png        ekran görüntüsü (görünür alan; Phishpedia ile aynı ad)
          html.txt        tarayıcının oluşturduğu son DOM
          ilk_yanit.html  ana belgenin sunucudan gelen ham gövdesi (varsa)
          tr_erisim.json  Türkiye'den erişim denemesinin sonucu (MOD=tr_erisim üretir)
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
import concurrent.futures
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
MOD = os.environ.get("MOD", "yakala")
CIKTI = Path("/out")
ESZAMANLI = 3
# Tor üzerinden SOCKS5 vekil (run.py verir). Boşsa doğrudan bağlanılır.
PROXY = os.environ.get("PROXY") or None
GIT_ZAMAN_ASIMI_MS = 60_000 if PROXY else 30_000
ISS_ENGEL_ISARETI = "/landpage"  # Türkiye'deki ISS engelleme sayfasına yönlendirme (88.255.216.16/landpage)
SAKIN_BEKLEME_MS = 8_000
# Bir sayfa için en uzun süre (https + http denemesi + bekleme + ekran görüntüsü). Aşılırsa görev
# "süre aşıldı" hatasıyla kaydedilir; tek bir sayfa bütün çalışmayı kilitleyemez.
GOREV_SURESI_SN = 180
# Chromium'un vekili atlayabilecek UDP trafiğini (WebRTC/STUN) kapatır. İç ağda zaten çıkış yok;
# bu ikinci bir güvence.
TARAYICI_ARGUMANLARI = ["--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
                        "--webrtc-ip-handling-policy=disable_non_proxied_udp"]
YAKALANAN_DOSYALAR = ("shot.png", "html.txt", "ilk_yanit.html", "tr_erisim.json")
CIHAZ = "iPhone 13"
HTTP_DENENECEK_HATALAR = ("ERR_CONNECTION_REFUSED", "ERR_SSL", "ERR_CERT", "ERR_CONNECTION_RESET",
                          "ERR_CONNECTION_CLOSED", "ERR_TIMED_OUT")


def simdi_utc() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def sha256(yol: Path) -> str | None:
    return hashlib.sha256(yol.read_bytes()).hexdigest() if yol.exists() else None


def host_al(url: str) -> str:
    from urllib.parse import urlsplit
    return (urlsplit(url).hostname or "").strip(".")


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


def tr_erisim_modu(gorevler: list[dict]) -> int:
    """MOD=tr_erisim: her alan adı için doğrudan bağlantı denemesi (paralel, tarayıcısız)."""
    def tek(g):
        sonuc = tr_erisim_kontrolu(host_al(g["url"]))
        klasor = CIKTI / g["yakalama_id"]
        klasor.mkdir(parents=True, exist_ok=True)
        (klasor / "tr_erisim.json").write_text(json.dumps(sonuc, ensure_ascii=False), encoding="utf-8")
        print(f"{g['yakalama_id']} engelli={sonuc.get('engelli')}", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as havuz:
        list(havuz.map(tek, gorevler))
    return 0


def bilgi_yaz(klasor: Path, bilgi: dict) -> None:
    """info.json'u yazar; özetler diske yazılmış baytların kendisinden alınır."""
    bilgi["sha256"] = {ad: sha256(klasor / ad) for ad in YAKALANAN_DOSYALAR}
    (klasor / "info.json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=2), encoding="utf-8")


def yeni_bilgi(gorev: dict, cikis_ip: str | None) -> dict:
    klasor = CIKTI / gorev["yakalama_id"]
    tr = klasor / "tr_erisim.json"
    return {
        "yakalama_id": gorev["yakalama_id"],
        "hedef_url": gorev["url"],
        "baslangic_utc": simdi_utc(),
        "cihaz_profili": CIHAZ,
        "vekil": PROXY,
        # Tor çıkış IP'si çalışmanın BAŞINDA ölçülür; Tor devreleri ~10 dakikada bir değiştiği için
        # sonraki sayfalar başka bir çıkıştan görülmüş olabilir (raporda sınırlılık olarak yazılır).
        "cikis_ip": cikis_ip,
        "cikis_ip_kapsam": "calisma_basi",
        "tr_erisim": json.loads(tr.read_text(encoding="utf-8")) if tr.exists() else None,
        "yonlendirme_zinciri": [],
        "cerceve_gezinmeleri": [],
        "acilir_pencere_sayisi": 0,
        "indirme_girisimi": False,
        "hata": None,
    }


async def yakala(tarayici, cihaz: dict, gorev: dict, bilgi: dict) -> dict:
    klasor = CIKTI / gorev["yakalama_id"]
    klasor.mkdir(parents=True, exist_ok=True)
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
            # Vekil kullanılırken server_addr() Tor konteynerinin adresini verir; yanıltıcı olmasın
            bilgi["sunucu_adresi"] = None if PROXY else await yanit.server_addr()
            bilgi["tls"] = await yanit.security_details()
            try:
                govde = await yanit.body()
                (klasor / "ilk_yanit.html").write_bytes(govde)
            except PWError:
                pass

        bilgi["son_url"] = sayfa.url
        bilgi["sayfa_basligi"] = await sayfa.title()
        # Bazı sayfalarda geçersiz Unicode (eşlenmemiş vekil karakter) olabiliyor: yerine "?" koy
        (klasor / "html.txt").write_bytes((await sayfa.content()).encode("utf-8", "replace"))
        await sayfa.screenshot(path=str(klasor / "shot.png"), full_page=False)
    except Exception as e:  # noqa: BLE001 - tek sayfanın hatası diğerlerini durdurmamalı
        ilk = (str(e).splitlines() or [""])[0]
        bilgi["hata"] = (ilk if isinstance(e, PWError) else f"{type(e).__name__}: {ilk}")[:500]
    finally:
        bilgi["yakalama_utc"] = simdi_utc()
        try:
            await baglam.close()
        except Exception:  # noqa: BLE001
            pass

    bilgi_yaz(klasor, bilgi)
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
    if MOD == "tr_erisim":
        return tr_erisim_modu(gorevler)
    sinir = asyncio.Semaphore(ESZAMANLI)
    async with async_playwright() as pw:
        cihaz = {k: v for k, v in pw.devices[CIHAZ].items() if k != "default_browser_type"}
        tarayici = await pw.chromium.launch(headless=True, args=TARAYICI_ARGUMANLARI,
                                            proxy={"server": PROXY} if PROXY else None)
        cikis_ip = await cikis_ip_ogren(tarayici)
        print(f"Vekil: {PROXY or 'yok'} | çıkış IP: {cikis_ip}", flush=True)
        if PROXY and cikis_ip is None:
            # Tor çalışmıyor: hiçbir göreve info.json yazılmaz, böylece deneme hakkı harcanmaz
            print("Tor üzerinden çıkış yok; görevler çalıştırılmadı.", flush=True)
            await tarayici.close()
            return 3

        async def sinirli(g):
            async with sinir:
                bilgi = yeni_bilgi(g, cikis_ip)
                try:
                    await asyncio.wait_for(yakala(tarayici, cihaz, g, bilgi), timeout=GOREV_SURESI_SN)
                except TimeoutError:
                    bilgi["hata"] = f"Görev süresi aşıldı ({GOREV_SURESI_SN} sn)"
                    bilgi["yakalama_utc"] = simdi_utc()
                    bilgi_yaz(CIKTI / g["yakalama_id"], bilgi)
                durum = bilgi.get("http_durum", "-") if not bilgi["hata"] else bilgi["hata"][:60]
                print(f"{g['yakalama_id']} {g['url']} -> {durum}", flush=True)

        sonuclar = await asyncio.gather(*(sinirli(g) for g in gorevler), return_exceptions=True)
        for g, s in zip(gorevler, sonuclar):
            if isinstance(s, BaseException):
                print(f"{g['yakalama_id']} beklenmeyen hata: {type(s).__name__}: {s}", flush=True)
        await tarayici.close()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
