"""Meşru mesajlardaki alan adlarının bugünkü sayfasını yakalar (K5: meşru üçlü). Ana makinede çalışır, sayfa AÇMAZ.

Neden: Çelişki skorunun makro-F1'i için negatif sınıf gerekir: meşru mesaj + bağlantısı + o bağlantının sayfası.
Bulwark'ta bağlantıların yol kısmı maskeli (`?token=xxxx`) olduğu için mesajın gösterdiği sayfa değil, alan adının
ana sayfası yakalanır ("alan adının bugünkü sayfası", eşleşme düzeyi M). Bu ayrı raporlanır.

Oltalama yakalamasıyla AYNI hat kullanılır (crawler/run.py): görev dosyası, Docker'da capture.py, Tor üzerinden
çıkış, ana makinede SHA-256 yeniden doğrulama. Böylece iki sınıfın sayfaları aynı koşulda alınır (Tor çıkışında
görülen engel sayfası gibi farklar sınıfa göre değişmez). SGB kaydı olmadığı için sonuçlar ayrı tabloya
(`resmi_yakalama`) ve `data/pages_resmi/` altına yazılır.

Yakalanmayanlar: kısaltıcılar (ana sayfası mesajın gittiği yer değil), mesajlaşma bağlantıları, riskli uzantılar.

Kullanım: uv run python -m crawler.resmi_yakala [--limit 100] [--dogrudan]
"""

from __future__ import annotations

import argparse
import fcntl
import json
import logging
import sqlite3
import time
from pathlib import Path

from analyzers import url as url_modulu
from collector.sgb import VARSAYILAN_DB, db_ac
from crawler.run import (GOREV_KLASORU, PROJE_KOKU, TOR_CIKISI_YOK, _docker, docker_calistir, icerik_durumu,
                         riskli_url, sha256, simdi, tor_hazirla)
from messages.ekle import MESAJLAR, kayitlari_oku

SAYFA_KLASORU = PROJE_KOKU / "data" / "pages_resmi"
log = logging.getLogger("resmi_yakala")

SEMA = """
CREATE TABLE IF NOT EXISTS resmi_yakalama (
    yakalama_id   TEXT PRIMARY KEY,               -- RS-<çalışma>-<sıra>
    host          TEXT NOT NULL,
    hedef_url     TEXT NOT NULL,
    mesaj_idleri  TEXT NOT NULL,                  -- JSON liste: bu alan adını içeren meşru mesajlar
    baslangic_utc TEXT,
    yakalama_utc  TEXT,
    canli_mi      INTEGER NOT NULL,
    http_durum    INTEGER,
    son_url       TEXT,
    yonlendirme_zinciri TEXT,
    sayfa_basligi TEXT,
    hata          TEXT,
    klasor        TEXT NOT NULL,
    sha256_shot   TEXT,
    sha256_html   TEXT,
    sha256_info   TEXT,
    butunluk_ok   INTEGER NOT NULL,
    cikis_ip      TEXT,
    icerik_durumu TEXT
);
CREATE INDEX IF NOT EXISTS ix_resmi_host ON resmi_yakalama(host);
"""


def yakalanabilir(a: url_modulu.UrlAnalizi) -> bool:
    kodlar = {b.kod for b in a.bulgular}
    return bool(a.host) and not kodlar & {"kisaltici", "mesajlasma", "gecersiz", "ip_adresi"}


def adaylar(mesajlar: list[dict]) -> dict[str, list[str]]:
    """host -> o host'u içeren meşru mesajlar (gerçek, maskesiz bağlantı)."""
    sonuc: dict[str, list[str]] = {}
    for m in mesajlar:
        if m.get("sinif") != "mesru" or m.get("sentetik"):
            continue
        for u in m["urller"]:
            if u.lower() == "<url>":
                continue
            a = url_modulu.analiz_et(u)
            if yakalanabilir(a) and not riskli_url(f"https://{a.host}/"):
                sonuc.setdefault(a.host, [])
                if m["mesaj_id"] not in sonuc[a.host]:
                    sonuc[a.host].append(m["mesaj_id"])
    return sonuc


def yakalanmislar(con: sqlite3.Connection) -> set[str]:
    return {r[0] for r in con.execute("SELECT host FROM resmi_yakalama WHERE canli_mi = 1")}


def sonuclari_isle(con: sqlite3.Connection, cikti: Path, gorevler: list[dict]) -> tuple[int, int]:
    islenen = canli = 0
    for g in gorevler:
        klasor = cikti / g["yakalama_id"]
        info_yolu = klasor / "info.json"
        if not info_yolu.exists():
            log.warning("%s için info.json yok", g["yakalama_id"])
            continue
        bilgi = json.loads(info_yolu.read_text(encoding="utf-8"))
        yerel = {ad: sha256(klasor / ad) for ad in ("shot.png", "html.txt", "ilk_yanit.html", "tr_erisim.json")}
        butunluk = all(bilgi.get("sha256", {}).get(ad) == oz for ad, oz in yerel.items())
        html_yolu = klasor / "html.txt"
        icerik = icerik_durumu(bilgi.get("sayfa_basligi"), html_yolu.stat().st_size if html_yolu.exists() else None)
        durum = bilgi.get("http_durum")
        canli_mi = int(bilgi.get("hata") is None and durum is not None and durum < 400
                       and yerel["html.txt"] is not None and icerik is None)
        canli += canli_mi
        con.execute(
            "INSERT INTO resmi_yakalama VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (g["yakalama_id"], g["host"], g["url"], json.dumps(g["mesaj_idleri"]), bilgi.get("baslangic_utc"),
             bilgi.get("yakalama_utc"), canli_mi, durum, bilgi.get("son_url"),
             json.dumps(bilgi.get("yonlendirme_zinciri", []), ensure_ascii=False), bilgi.get("sayfa_basligi"),
             bilgi.get("hata"), str(klasor.relative_to(PROJE_KOKU)), yerel["shot.png"], yerel["html.txt"],
             sha256(info_yolu), int(butunluk), bilgi.get("cikis_ip"), icerik))
        islenen += 1
    con.commit()
    return islenen, canli


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--db", type=Path, default=VARSAYILAN_DB)
    p.add_argument("--limit", type=int, default=100)
    p.add_argument("--zaman-asimi", type=int, default=3600)
    p.add_argument("--dogrudan", action="store_true", help="Tor kullanma")
    a = p.parse_args()
    logging.Formatter.converter = time.gmtime
    logging.basicConfig(level=logging.INFO, format="%(asctime)sZ %(levelname)s %(message)s")
    kilit = open(a.db.parent / ".crawler.lock", "w")   # oltalama yakalamasıyla aynı anda çalışmasın
    try:
        fcntl.flock(kilit, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log.info("Başka bir yakalama çalışıyor, çıkılıyor.")
        return
    con = db_ac(a.db)
    con.executescript(SEMA)
    hostlar = adaylar(kayitlari_oku(MESAJLAR))
    bekleyen = [h for h in sorted(hostlar) if h not in yakalanmislar(con)][:a.limit]
    log.info("%d meşru alan adı, %d yakalanacak", len(hostlar), len(bekleyen))
    if not bekleyen:
        return
    calisma = simdi().strftime("%Y%m%dT%H%M%SZ")
    cikti = SAYFA_KLASORU / calisma
    cikti.mkdir(parents=True, exist_ok=True)
    GOREV_KLASORU.mkdir(parents=True, exist_ok=True)
    gorevler = [{"yakalama_id": f"RS-{calisma}-{i:03d}", "sgb_id": None, "host": h, "url": f"https://{h}/",
                 "mesaj_idleri": hostlar[h], "deneme_no": 1} for i, h in enumerate(bekleyen, 1)]
    gorev_dosyasi = GOREV_KLASORU / f"resmi-{calisma}.json"
    gorev_dosyasi.write_text(json.dumps(gorevler, ensure_ascii=False, indent=2), encoding="utf-8")
    if not a.dogrudan:
        tor_hazirla()
    docker_calistir(gorev_dosyasi, cikti, 900, "tr_erisim", f"adli-rtr-{calisma}")
    kod = docker_calistir(gorev_dosyasi, cikti, a.zaman_asimi, "yakala", f"adli-ryakala-{calisma}",
                          tor=not a.dogrudan)
    if kod == TOR_CIKISI_YOK and not a.dogrudan:
        _docker("restart", "adli-tor")
        tor_hazirla()
        kod = docker_calistir(gorev_dosyasi, cikti, a.zaman_asimi, "yakala", f"adli-ryakala-{calisma}-2")
    toplam, canli = sonuclari_isle(con, cikti, gorevler)
    log.info("Bitti: %d denendi, %d canlı resmî sayfa", toplam, canli)


if __name__ == "__main__":
    main()
