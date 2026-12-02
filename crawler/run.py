"""Sayfa yakalama yöneticisi (ana makinede çalışır, sayfaları kendisi AÇMAZ).

Akış:
  1. SGB'den yeni gelen ve henüz yakalanmamış alan adlarını seçer.
  2. Görev dosyasını yazar, capture.py'yi kısıtlı Docker konteynerlerinde iki adımda çalıştırır:
     a) MOD=tr_erisim, internete açık ağda (adli-net): Türkiye'den erişim engeli var mı (tarayıcısız).
     b) MOD=yakala, internete çıkışı OLMAYAN iç ağda (adli-ic): sayfaya yalnızca Tor üzerinden gidilir.
        Tor konteyneri iki ağa birden bağlıdır; iç ağdan dışarı çıkmanın tek yolu odur.
  3. Konteynerden çıkan her dosyanın SHA-256 özetini ana makinede YENİDEN hesaplar ve
     konteynerin bildirdiğiyle karşılaştırır (delil bütünlüğü), sonucu SQLite'a yazar.

Kullanım:
    uv run python -m crawler.run                    # varsayılan: son 72 saatte görülen, en çok 150 alan adı
    uv run python -m crawler.run --limit 5          # deneme
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import logging
import re
import sqlite3
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from collector.sgb import VARSAYILAN_DB, db_ac

PROJE_KOKU = Path(__file__).resolve().parent.parent
SAYFA_KLASORU = PROJE_KOKU / "data" / "pages"
GOREV_KLASORU = PROJE_KOKU / "data" / "crawl_jobs"
IMAJ = "adli-oltalama-crawler:1.65.2"  # crawler/Dockerfile ile derlenir
TOR_IMAJ = "adli-oltalama-tor"  # crawler/tor/Dockerfile ile derlenir
TOR_KONTEYNER = "adli-tor"
DOCKER_AGI = "adli-net"  # internete açık: Tor ve erişim denemesi
IC_AG = "adli-ic"  # --internal: dışarı çıkışı yok; tarayıcı konteyneri burada
# Bu uzantılarla biten URL'ler açılmaz: oltalama kitinin log/sonuç dosyası olabilir (mağdur verisi riski)
RISKLI_UZANTILAR = (".txt", ".log", ".json", ".csv", ".sql", ".zip", ".rar", ".7z", ".tar", ".gz",
                    ".apk", ".exe", ".msi", ".dmg", ".bak")
TOR_CIKISI_YOK = 3  # capture.py'nin "Tor üzerinden çıkış yok" çıkış kodu
EN_FAZLA_DENEME = 3
DENEMELER_ARASI = timedelta(hours=6)

log = logging.getLogger("crawler")

SEMA = """
CREATE TABLE IF NOT EXISTS sayfa_yakalama (
    yakalama_id        TEXT PRIMARY KEY,          -- PG-<çalışma>-<sgb_id>
    sgb_id             INTEGER NOT NULL REFERENCES sgb_kayit(id),
    hedef_url          TEXT NOT NULL,
    deneme_no          INTEGER NOT NULL,
    baslangic_utc      TEXT,
    yakalama_utc       TEXT,
    canli_mi           INTEGER NOT NULL,          -- 1: sayfa yüklendi ve HTTP < 400
    http_durum         INTEGER,
    son_url            TEXT,
    yonlendirme_zinciri TEXT,                      -- JSON liste
    sayfa_basligi      TEXT,
    sunucu_ip          TEXT,
    hata               TEXT,
    klasor             TEXT NOT NULL,             -- proje köküne göre
    sha256_shot        TEXT,
    sha256_html        TEXT,
    sha256_ilk_yanit   TEXT,
    sha256_info        TEXT,                      -- info.json'un ana makinede alınan özeti
    butunluk_ok        INTEGER NOT NULL,          -- konteyner ve ana makine özetleri aynı mı
    cikis_ip           TEXT,                      -- sayfanın görüldüğü IP (Tor çıkışı)
    tr_engelli         INTEGER,                   -- Türkiye'den ISS engeli var mı (1/0, NULL: bilinmiyor)
    site_disi          INTEGER,                   -- son adres başka bir siteye mi yönlendi (1/0)
    icerik_durumu      TEXT                       -- NULL: içerik var | park | bos | engel (bkz. icerik_durumu())
);
CREATE INDEX IF NOT EXISTS ix_yakalama_sgb ON sayfa_yakalama(sgb_id);
"""


def tablo_hazirla(con: sqlite3.Connection) -> None:
    con.executescript(SEMA)
    # Eski şemayla oluşmuş tabloya yeni sütunları ekle
    var = {r[1] for r in con.execute("PRAGMA table_info(sayfa_yakalama)")}
    for sutun, tip in (("cikis_ip", "TEXT"), ("tr_engelli", "INTEGER"), ("site_disi", "INTEGER"),
                       ("icerik_durumu", "TEXT")):
        if sutun not in var:
            con.execute(f"ALTER TABLE sayfa_yakalama ADD COLUMN {sutun} {tip}")
    con.commit()


def simdi() -> datetime:
    return datetime.now(UTC)


def sha256(yol: Path) -> str | None:
    return hashlib.sha256(yol.read_bytes()).hexdigest() if yol.exists() else None


def adaylari_sec(con: sqlite3.Connection, saat: int, limit: int) -> list[sqlite3.Row]:
    """Son `saat` içinde ilk kez görülen, başarılı yakalaması olmayan ve deneme hakkı kalan kayıtlar.
    En yeniler önce: oltalama sayfaları hızlı kapandığı için taze kayıtlar öncelikli."""
    con.row_factory = sqlite3.Row
    esik = (simdi() - timedelta(hours=saat)).strftime("%Y-%m-%dT%H:%M:%S")
    tekrar_esigi = (simdi() - DENEMELER_ARASI).strftime("%Y-%m-%dT%H:%M:%S")
    satirlar = con.execute(
        """
        SELECT k.id, k.url, k.type,
               COUNT(y.yakalama_id) AS deneme
        FROM sgb_kayit k
        LEFT JOIN sayfa_yakalama y ON y.sgb_id = k.id
        WHERE k.ilk_gorulme_utc >= ?
          AND k.type IN ('domain', 'url')
        GROUP BY k.id
        HAVING COALESCE(MAX(y.canli_mi), 0) = 0
           AND deneme < ?
           AND (MAX(y.baslangic_utc) IS NULL OR MAX(y.baslangic_utc) < ?)
        ORDER BY k.id DESC
        LIMIT ?
        """,
        (esik, EN_FAZLA_DENEME, tekrar_esigi, limit * 2),
    ).fetchall()
    return [k for k in satirlar if not riskli_url(hedef_url(k))][:limit]


def riskli_url(url: str) -> bool:
    """Dosya gibi görünen ya da dizin listesi olabilecek adresler açılmaz."""
    from urllib.parse import urlsplit
    yol = urlsplit(url).path.lower()
    return yol.endswith(RISKLI_UZANTILAR)


def host_al(url: str | None) -> str:
    from urllib.parse import urlsplit
    return (urlsplit(url or "").hostname or "").lower().strip(".")


# Gizleme (cloaking) yapan kitler istenmeyen ziyaretçiyi genelde zararsız, bilinen bir siteye gönderir.
GENEL_MESRU_ALANLAR = ("google.com", "google.com.tr", "bing.com", "yahoo.com", "youtube.com", "wikipedia.org",
                       "facebook.com", "microsoft.com", "apple.com", "example.com", "cloudflare.com")


def mesru_alanlar() -> set[str]:
    """Marka tabanındaki resmî alan adları + genel bilinen siteler."""
    import yaml
    markalar = yaml.safe_load((PROJE_KOKU / "brands" / "markalar.yaml").read_text(encoding="utf-8"))["markalar"]
    return {a for m in markalar for a in m["resmi_alan_adlari"]} | set(GENEL_MESRU_ALANLAR)


def mesru_siteye_mi(son: str | None, mesru: set[str]) -> bool:
    s = host_al(son)
    return any(s == a or s.endswith("." + a) for a in mesru)


# Alan adı alınmış ama oltalama kiti henüz kurulmamış (ya da kaldırılmış) sayfaların başlıkları.
# 02.12.2026'da 134 canlı yakalamanın taslak etiketlerinden çıkarıldı (data/etiketler/sayfa_taslak.jsonl).
PARK_BASLIKLARI = re.compile(
    r"plesk|default (web site |web )?page|web server's default page|servers\.guru|^404 not found|"
    r"^index of /|account suspended|domain (is )?for sale|bu alan ad[ıi] sat[ıi]l[ıi]k|^redirecting\.\.\.$",
    re.I)
ENGEL_BASLIKLARI = re.compile(r"security check required|bir dakika l[üu]tfen|just a moment|attention required", re.I)
BOS_HTML_BAYT = 600  # bundan küçük DOM: içerik yok


def icerik_durumu(baslik: str | None, html_boyutu: int | None) -> str | None:
    """Sayfa yüklendi ama ortada oltalama içeriği yoksa nedenini döner. Bu sayfalar canlı sayılmaz ve
    6 saat sonra yeniden denenir: kit sonradan kurulabilir ya da engel aşılabilir."""
    if html_boyutu is not None and html_boyutu < BOS_HTML_BAYT:
        return "bos"
    if baslik and ENGEL_BASLIKLARI.search(baslik.strip()):
        return "engel"
    if baslik and PARK_BASLIKLARI.search(baslik.strip()):
        return "park"
    return None


def site_disi_mi(hedef: str, son: str | None) -> bool:
    """Son adres hedef siteden başka bir siteye mi gitti? (alt alan adları aynı site sayılır)
    Örn. hedef kitin yurt dışı/Tor ziyaretçisini google.com'a göndermesi -> gizleme (cloaking)."""
    h, s = host_al(hedef), host_al(son)
    if not s or not h or s.startswith("chrome-error"):
        return False
    h, s = h.removeprefix("www."), s.removeprefix("www.")
    return not (s == h or s.endswith("." + h) or h.endswith("." + s))


def hedef_url(kayit: sqlite3.Row) -> str:
    deger = kayit["url"].strip()
    if kayit["type"] == "url" and "://" in deger:
        return deger
    return f"https://{deger}/"


def _docker(*arg: str, kontrol: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", *arg], capture_output=True, text=True, check=kontrol)


def tor_hazirla(bekleme_sn: int = 180) -> None:
    """Docker ağlarını ve Tor konteynerini hazırlar; Tor devresi kurulana kadar bekler."""
    if _docker("network", "inspect", DOCKER_AGI).returncode != 0:
        _docker("network", "create", DOCKER_AGI, kontrol=True)
    if _docker("network", "inspect", IC_AG).returncode != 0:
        _docker("network", "create", "--internal", IC_AG, kontrol=True)
    calisiyor = _docker("inspect", "-f", "{{.State.Running}}", TOR_KONTEYNER).stdout.strip() == "true"
    if not calisiyor:
        _docker("rm", "-f", TOR_KONTEYNER)
        _docker("run", "-d", "--name", TOR_KONTEYNER, "--network", DOCKER_AGI, "--restart", "unless-stopped",
                "--cap-drop=ALL", "--security-opt=no-new-privileges", "--memory=256m", TOR_IMAJ, kontrol=True)
        log.info("Tor konteyneri başlatıldı, devre kurulması bekleniyor...")
    aglar = _docker("inspect", "-f", "{{json .NetworkSettings.Networks}}", TOR_KONTEYNER).stdout
    if f'"{IC_AG}"' not in aglar:
        _docker("network", "connect", IC_AG, TOR_KONTEYNER, kontrol=True)
    # Yalnızca konteynerin SON başlatılmasından sonraki günlüklere bak (yeniden başlatmada eski
    # "Bootstrapped 100%" satırı yanıltmasın). Tor'un gerçekten çıkış verdiğini capture.py ayrıca sınar.
    basladi = _docker("inspect", "-f", "{{.State.StartedAt}}", TOR_KONTEYNER).stdout.strip()
    for _ in range(bekleme_sn // 3):
        if "Bootstrapped 100%" in _docker("logs", "--since", basladi, TOR_KONTEYNER).stdout:
            log.info("Tor hazır")
            return
        time.sleep(3)
    raise RuntimeError("Tor %d saniyede hazır olmadı; 'docker logs adli-tor' ile bakın" % bekleme_sn)


def docker_calistir(gorev_dosyasi: Path, cikti: Path, zaman_asimi: int, mod: str, ad: str,
                    tor: bool = True) -> int | None:
    """Konteyneri izole ve kısıtlı çalıştırır. Ana makineden yalnızca görev dosyası, betik ve çıktı
    klasörü bağlanır. Süre aşılırsa konteyner öldürülür ve None döner (o ana kadarki sonuçlar işlenir)."""
    capture = PROJE_KOKU / "crawler" / "capture.py"
    if mod == "tr_erisim":
        ag = ["--network", DOCKER_AGI]  # vekilsiz, Türkiye'deki bağlantıdan
    elif tor:
        ag = ["--network", IC_AG, "-e", f"PROXY=socks5://{TOR_KONTEYNER}:9050"]
    else:
        ag = ["--network", DOCKER_AGI]  # --dogrudan: Tor'suz deneme
    komut = [
        "docker", "run", "--rm", "--init", "--name", ad,
        "--cap-drop=ALL", "--security-opt=no-new-privileges",
        "--memory=2g", "--cpus=2", "--pids-limit=512", "--shm-size=1g",
        "-e", "HOME=/tmp", "-e", f"MOD={mod}", *ag,
        "-v", f"{gorev_dosyasi}:/jobs/jobs.json:ro",
        "-v", f"{capture}:/app/capture.py:ro",
        "-v", f"{cikti}:/out",
        IMAJ,
        "python3", "/app/capture.py",  # imajda Playwright ve Chromium hazır geliyor
    ]
    log.info("Konteyner başlatılıyor (%s, ağ: %s)", mod, ag[1])
    try:
        return subprocess.run(komut, timeout=zaman_asimi).returncode
    except subprocess.TimeoutExpired:
        # docker istemcisini öldürmek konteyneri durdurmaz; konteyneri adıyla öldür
        log.error("%s %d sn'de bitmedi, konteyner durduruluyor", ad, zaman_asimi)
        _docker("kill", ad)
        _docker("rm", "-f", ad)
        return None


def sonuclari_isle(con: sqlite3.Connection, cikti: Path, gorevler: list[dict]) -> tuple[int, int]:
    """(işlenen, canlı) sayılarını döner."""
    islenen = canli = 0
    mesru = mesru_alanlar()
    for g in gorevler:
        klasor = cikti / g["yakalama_id"]
        info_yolu = klasor / "info.json"
        if not info_yolu.exists():
            # Konteyner bu göreve hiç ulaşamadı (altyapı hatası): deneme sayılmaz, sonra tekrar denenir
            log.warning("%s için info.json yok, kayıt yapılmadı", g["yakalama_id"])
            continue
        bilgi = json.loads(info_yolu.read_text(encoding="utf-8"))
        # Bütünlük: konteynerin bildirdiği özetler ile ana makinede hesaplanan aynı mı?
        yerel = {ad: sha256(klasor / ad) for ad in ("shot.png", "html.txt", "ilk_yanit.html", "tr_erisim.json")}
        butunluk = all(bilgi.get("sha256", {}).get(ad) == oz for ad, oz in yerel.items())
        durum = bilgi.get("http_durum")
        site_disi = site_disi_mi(g["url"], bilgi.get("son_url"))
        # Bilinen meşru bir siteye (google.com, markanın resmî sitesi) yönlendirilen ziyaret oltalama
        # sayfası göstermemiştir (gizleme): canlı sayılmaz, deneme hakkı kaldıysa tekrar denenir.
        # Başka bir şüpheli alan adına yönlendirme ise oltalama zincirinin parçasıdır; canlı sayılır.
        gizleme = site_disi and mesru_siteye_mi(bilgi.get("son_url"), mesru)
        html_yolu = klasor / "html.txt"
        icerik = icerik_durumu(bilgi.get("sayfa_basligi"), html_yolu.stat().st_size if html_yolu.exists() else None)
        canli_mi = int(bilgi.get("hata") is None and durum is not None and durum < 400
                       and yerel["html.txt"] is not None and not gizleme and icerik is None)
        canli += canli_mi
        con.execute(
            "INSERT INTO sayfa_yakalama (yakalama_id, sgb_id, hedef_url, deneme_no, baslangic_utc, yakalama_utc,"
            " canli_mi, http_durum, son_url, yonlendirme_zinciri, sayfa_basligi, sunucu_ip, hata, klasor,"
            " sha256_shot, sha256_html, sha256_ilk_yanit, sha256_info, butunluk_ok, cikis_ip, tr_engelli, site_disi,"
            " icerik_durumu) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                g["yakalama_id"], g["sgb_id"], g["url"], g["deneme_no"],
                bilgi.get("baslangic_utc"), bilgi.get("yakalama_utc"), canli_mi, durum,
                bilgi.get("son_url"), json.dumps(bilgi.get("yonlendirme_zinciri", []), ensure_ascii=False),
                bilgi.get("sayfa_basligi"), (bilgi.get("sunucu_adresi") or {}).get("ipAddress"),
                bilgi.get("hata"), str(klasor.relative_to(PROJE_KOKU)),
                yerel["shot.png"], yerel["html.txt"], yerel["ilk_yanit.html"], sha256(info_yolu),
                int(butunluk), bilgi.get("cikis_ip"),
                None if (bilgi.get("tr_erisim") or {}).get("engelli") is None else int(bilgi["tr_erisim"]["engelli"]),
                int(site_disi), icerik,
            ),
        )
        islenen += 1
    con.commit()
    return islenen, canli


def main() -> None:
    p = argparse.ArgumentParser(description="Yeni SGB alan adlarının sayfalarını izole konteynerde yakala")
    p.add_argument("--db", type=Path, default=VARSAYILAN_DB)
    p.add_argument("--saat", type=int, default=72, help="Son kaç saatte görülen kayıtlar")
    p.add_argument("--limit", type=int, default=150)
    p.add_argument("--zaman-asimi", type=int, default=3600, help="Konteyner için en uzun süre (sn)")
    p.add_argument("--dogrudan", action="store_true", help="Tor kullanma (Türkiye'den doğrudan bağlan)")
    a = p.parse_args()
    logging.Formatter.converter = time.gmtime  # günlükler de UTC
    logging.basicConfig(level=logging.INFO, format="%(asctime)sZ %(levelname)s %(message)s")

    # Aynı anda iki yakalama çalışırsa aynı alan adlarını seçerler: dosya kilidiyle tek çalıştırma
    kilit_yolu = a.db.parent / ".crawler.lock"
    kilit_yolu.parent.mkdir(parents=True, exist_ok=True)
    kilit = open(kilit_yolu, "w")
    try:
        fcntl.flock(kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log.info("Başka bir yakalama zaten çalışıyor, çıkılıyor.")
        return

    con = db_ac(a.db)
    tablo_hazirla(con)
    adaylar = adaylari_sec(con, a.saat, a.limit)
    if not adaylar:
        log.info("Yakalanacak yeni alan adı yok.")
        return

    calisma = simdi().strftime("%Y%m%dT%H%M%SZ")
    cikti = SAYFA_KLASORU / calisma
    cikti.mkdir(parents=True, exist_ok=True)
    GOREV_KLASORU.mkdir(parents=True, exist_ok=True)
    gorevler = [
        {"yakalama_id": f"PG-{calisma}-{k['id']}", "sgb_id": k["id"], "url": hedef_url(k),
         "deneme_no": k["deneme"] + 1}
        for k in adaylar
    ]
    gorev_dosyasi = GOREV_KLASORU / f"{calisma}.json"
    gorev_dosyasi.write_text(json.dumps(gorevler, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("%d alan adı yakalanacak -> %s", len(gorevler), cikti.relative_to(PROJE_KOKU))

    if not a.dogrudan:
        tor_hazirla()
    docker_calistir(gorev_dosyasi, cikti, 900, "tr_erisim", f"adli-tr-{calisma}")
    kod = docker_calistir(gorev_dosyasi, cikti, a.zaman_asimi, "yakala", f"adli-yakala-{calisma}",
                          tor=not a.dogrudan)
    if kod == TOR_CIKISI_YOK and not a.dogrudan:
        # Mac uykudan uyanınca Tor konteyneri "çalışıyor" görünür ama devresi kopmuş olabilir (02.12.2026,
        # 07:59 çalışması). Güvenlik gereği Tor'suz sayfa açılmaz; Tor'u yeniden başlatıp bir kez daha dene.
        log.warning("Tor üzerinden çıkış yok; Tor konteyneri yeniden başlatılıp bir kez daha denenecek")
        _docker("restart", TOR_KONTEYNER)
        tor_hazirla()
        kod = docker_calistir(gorev_dosyasi, cikti, a.zaman_asimi, "yakala", f"adli-yakala-{calisma}-2", tor=True)
    if kod != 0:
        log.warning("Konteyner %s koduyla çıktı; üretilen sonuçlar yine de işleniyor", kod)
    toplam, canli = sonuclari_isle(con, cikti, gorevler)
    log.info("Bitti: %d denendi, %d canlı sayfa yakalandı", toplam, canli)


if __name__ == "__main__":
    main()
