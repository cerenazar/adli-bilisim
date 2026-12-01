"""T.C. Siber Güvenlik Başkanlığı (SGB, eski USOM) zararlı bağlantılar API'sinden artımlı veri çekme.

Resmî şema: collector/raw_samples/*_openapi.yaml (01.12.2026'da indirildi).
  - GET https://siberguvenlik.gov.tr/api/address/index  (anahtar gerekmez)
  - desc: PH = Oltalama (finans dışı), BP = Bankacılık - Oltalama
  - criticality_level: 1 en yüksek, 10 en düşük
  - per-page: 1..9999
  - İstekteki `page` 1'den başlar, yanıttaki `page` 0'dan sayar.
  - Kayıtlar en yeniden eskiye gelir; tarama sırasında yeni kayıt eklenirse sayfalar kayar,
    bu yüzden kayıtlar `id` ile tekilleştirilir.

Delil zinciri: Her ham API yanıtı olduğu gibi dosyaya yazılır, SHA-256 özeti ve UTC alınma
zamanı veritabanına kaydedilir. Analizler veritabanındaki kopyalar üzerinde yapılır.

Kullanım:
    uv run python -m collector.sgb                 # son kayıttan bu yana (ilk çalıştırmada 3 gün)
    uv run python -m collector.sgb --gun 7         # ilk çalıştırmada 7 gün geriye git
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import logging
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

API_URL = "https://siberguvenlik.gov.tr/api/address/index"
USER_AGENT = "adli-bilisim-ders-projesi/0.1 (akademik, ticari olmayan)"

PROJE_KOKU = Path(__file__).resolve().parent.parent
VARSAYILAN_DB = PROJE_KOKU / "data" / "sgb.sqlite"
VARSAYILAN_HAM_KLASOR = PROJE_KOKU / "data" / "sgb_raw"

KATEGORILER = ("PH", "BP")
TURLER = ("domain", "url")

log = logging.getLogger("sgb")

SEMA = """
CREATE TABLE IF NOT EXISTS calisma (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    baslangic_utc TEXT NOT NULL,
    bitis_utc     TEXT,
    durum         TEXT NOT NULL DEFAULT 'basladi',   -- basladi | tamam | hata
    yeni_kayit    INTEGER NOT NULL DEFAULT 0,
    hata          TEXT
);

-- Her ham API yanıtı: delil zinciri için dosya yolu + SHA-256 + alınma zamanı
CREATE TABLE IF NOT EXISTS ham_yanit (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    calisma_id  INTEGER NOT NULL REFERENCES calisma(id),
    istek_url   TEXT NOT NULL,
    alinma_utc  TEXT NOT NULL,
    http_durum  INTEGER NOT NULL,
    dosya_yolu  TEXT NOT NULL,
    sha256      TEXT NOT NULL,
    kayit_sayisi INTEGER NOT NULL
);

-- SGB kayıtları; alan adları API ile aynı tutuldu
CREATE TABLE IF NOT EXISTS sgb_kayit (
    id                INTEGER PRIMARY KEY,           -- SGB kayıt kimliği (tekilleştirme anahtarı)
    url               TEXT NOT NULL,
    type              TEXT NOT NULL,
    desc              TEXT,
    source            TEXT,
    date              TEXT,                          -- SGB'nin kayıt tarihi (yerel saat, olduğu gibi)
    criticality_level INTEGER,
    connectiontype    TEXT,
    ilk_gorulme_utc   TEXT NOT NULL,                 -- bizim ilk gördüğümüz an
    son_gorulme_utc   TEXT NOT NULL,
    ham_yanit_id      INTEGER REFERENCES ham_yanit(id)
);
CREATE INDEX IF NOT EXISTS ix_sgb_desc_type_date ON sgb_kayit(desc, type, date);
"""


def simdi_utc() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def db_ac(yol: Path) -> sqlite3.Connection:
    yol.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(yol)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SEMA)
    return con


# --------------------------------------------------------------------------- HTTP


HttpGetter = Callable[[str], tuple[int, bytes]]


def http_get(url: str, zaman_asimi: float = 60) -> tuple[int, bytes]:
    """Tek bir GET isteği. (durum_kodu, gövde) döner; HTTP hatalarını da gövdesiyle döndürür."""
    istek = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(istek, timeout=zaman_asimi) as yanit:
            return yanit.status, yanit.read()  # okuma sırasında kopma -> saygili_get yeniden dener
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def saygili_get(
    url: str,
    getter: HttpGetter = http_get,
    uyku: Callable[[float], None] = time.sleep,
    deneme: int = 5,
    taban_bekleme: float = 10.0,
) -> tuple[int, bytes]:
    """429 ve 5xx yanıtlarında üstel geri çekilmeyle yeniden dener."""
    for i in range(deneme):
        try:
            durum, govde = getter(url)
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as e:
            durum, govde = -1, f"{type(e).__name__}: {e}".encode()
        if durum == 200:
            return durum, govde
        if durum == 429 or durum >= 500 or durum == -1:
            if i == deneme - 1:
                break  # son denemeden sonra boşuna bekleme
            bekle = taban_bekleme * (2**i)
            log.warning("HTTP %s, %.0f sn bekleniyor (deneme %d/%d)", durum, bekle, i + 1, deneme)
            uyku(bekle)
            continue
        raise RuntimeError(f"Beklenmeyen HTTP {durum}: {govde[:200]!r}")
    raise RuntimeError(f"{deneme} denemede başarısız (son durum {durum}): {url}")


def istek_url(desc: str, tur: str, date_gte: str, sayfa: int, sayfa_boyutu: int) -> str:
    parametreler = {
        "type": tur,
        "desc": desc,
        "date_gte": date_gte,
        "per-page": sayfa_boyutu,
        "page": sayfa,  # 1 tabanlı
    }
    return f"{API_URL}?{urllib.parse.urlencode(parametreler)}"


# --------------------------------------------------------------------------- Çekme


def ham_kaydet(con: sqlite3.Connection, klasor: Path, calisma_id: int, url: str,
               durum: int, govde: bytes, kayit_sayisi: int, etiket: str) -> int:
    """Ham yanıtı değiştirmeden diske yazar, özetini veritabanına kaydeder."""
    alinma = simdi_utc()
    gun_klasoru = klasor / alinma[:10]
    gun_klasoru.mkdir(parents=True, exist_ok=True)
    dosya = gun_klasoru / f"{alinma.replace(':', '').replace('-', '')}_{etiket}.json"
    dosya.write_bytes(govde)
    ozet = hashlib.sha256(govde).hexdigest()
    # Proje içindeyse göreli yol tut (klasör taşınsa da kayıt geçerli kalsın)
    yol = dosya.relative_to(PROJE_KOKU) if dosya.is_relative_to(PROJE_KOKU) else dosya
    cur = con.execute(
        "INSERT INTO ham_yanit (calisma_id, istek_url, alinma_utc, http_durum, dosya_yolu, sha256, kayit_sayisi)"
        " VALUES (?,?,?,?,?,?,?)",
        (calisma_id, url, alinma, durum, str(yol), ozet, kayit_sayisi),
    )
    return cur.lastrowid


def kayitlari_yaz(con: sqlite3.Connection, modeller: list[dict], ham_id: int) -> int:
    """Kayıtları id ile tekilleştirerek yazar. Yeni eklenen kayıt sayısını döner."""
    an = simdi_utc()
    yeni = 0
    for m in modeller:
        zaten_var = con.execute("SELECT 1 FROM sgb_kayit WHERE id = ?", (m["id"],)).fetchone()
        if zaten_var:
            con.execute("UPDATE sgb_kayit SET son_gorulme_utc = ? WHERE id = ?", (an, m["id"]))
            continue
        con.execute(
            "INSERT INTO sgb_kayit (id, url, type, desc, source, date, criticality_level, connectiontype,"
            " ilk_gorulme_utc, son_gorulme_utc, ham_yanit_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (m["id"], m["url"], m["type"], m.get("desc"), m.get("source"), m.get("date"),
             m.get("criticality_level"), m.get("connectiontype"), an, an, ham_id),
        )
        yeni += 1
    return yeni


def baslangic_tarihi(con: sqlite3.Connection, desc: str, tur: str, varsayilan_gun: int) -> str:
    """Bu kategori/tür için en son kayıt tarihinden 1 gün öncesi (örtüşme güvenliği için)."""
    son = con.execute("SELECT MAX(date) FROM sgb_kayit WHERE desc = ? AND type = ?", (desc, tur)).fetchone()[0]
    if son:
        gun = datetime.strptime(son[:10], "%Y-%m-%d") - timedelta(days=1)
    else:
        gun = datetime.now(UTC) - timedelta(days=varsayilan_gun)
    return gun.strftime("%Y-%m-%d")


class BozukYanit(RuntimeError):
    """API 200 döndü ama gövde beklenen JSON değil. Gövde delil olarak saklanabilsin diye taşınır."""

    def __init__(self, mesaj: str, url: str, durum: int, govde: bytes):
        super().__init__(mesaj)
        self.url, self.durum, self.govde = url, durum, govde


def sayfalari_cek(desc: str, tur: str, date_gte: str, sayfa_boyutu: int,
                  getter: HttpGetter, uyku: Callable[[float], None], istek_arasi: float
                  ) -> Iterator[tuple[str, int, bytes, list[dict]]]:
    """Tüm sayfaları sırayla çeker. (url, durum, ham_gövde, modeller) üretir."""
    sayfa = 1
    while True:
        url = istek_url(desc, tur, date_gte, sayfa, sayfa_boyutu)
        durum, govde = saygili_get(url, getter=getter, uyku=uyku)
        try:
            veri = json.loads(govde)
        except ValueError as e:  # ör. araya giren bir güvenlik duvarının HTML sayfası
            raise BozukYanit(f"Yanıt JSON değil: {e}", url, durum, govde) from e
        for alan in ("totalCount", "models", "page", "pageCount"):
            if not isinstance(veri, dict) or alan not in veri:
                raise BozukYanit(f"Yanıt şeması değişmiş: '{alan}' alanı yok", url, durum, govde)
        modeller = veri["models"]
        yield url, durum, govde, modeller
        sayfa_sayisi = veri["pageCount"]
        if not modeller or sayfa >= sayfa_sayisi:
            return
        sayfa += 1
        uyku(istek_arasi)


def topla(con: sqlite3.Connection, ham_klasor: Path, varsayilan_gun: int = 3, sayfa_boyutu: int = 1000,
          getter: HttpGetter = http_get, uyku: Callable[[float], None] = time.sleep,
          istek_arasi: float = 5.0) -> int:
    """Tüm kategori/tür çiftleri için artımlı çekim yapar. Toplam yeni kayıt sayısını döner."""
    calisma_id = con.execute("INSERT INTO calisma (baslangic_utc) VALUES (?)", (simdi_utc(),)).lastrowid
    con.commit()
    toplam_yeni = 0
    ciftler = [(desc, tur) for desc in KATEGORILER for tur in TURLER]
    try:
        for i, (desc, tur) in enumerate(ciftler):
            if i > 0:
                uyku(istek_arasi)  # kategori/tür değişirken de sunucuya nefes aldır
            date_gte = baslangic_tarihi(con, desc, tur, varsayilan_gun)
            sayfalar = sayfalari_cek(desc, tur, date_gte, sayfa_boyutu, getter, uyku, istek_arasi)
            for url, durum, govde, modeller in sayfalar:
                ham_id = ham_kaydet(con, ham_klasor, calisma_id, url, durum, govde, len(modeller),
                                    f"{desc}_{tur}")
                yeni = kayitlari_yaz(con, modeller, ham_id)
                toplam_yeni += yeni
                con.commit()
                log.info("%s/%s date_gte=%s: %d kayıt, %d yeni", desc, tur, date_gte, len(modeller), yeni)
        con.execute("UPDATE calisma SET bitis_utc=?, durum='tamam', yeni_kayit=? WHERE id=?",
                    (simdi_utc(), toplam_yeni, calisma_id))
    except Exception as e:
        if isinstance(e, BozukYanit):  # beklenmeyen gövdeyi de delil olarak sakla
            ham_kaydet(con, ham_klasor, calisma_id, e.url, e.durum, e.govde, 0, "bozuk")
        con.execute("UPDATE calisma SET bitis_utc=?, durum='hata', yeni_kayit=?, hata=? WHERE id=?",
                    (simdi_utc(), toplam_yeni, repr(e), calisma_id))
        con.commit()
        raise
    con.commit()
    return toplam_yeni


def main() -> None:
    p = argparse.ArgumentParser(description="SGB zararlı bağlantılar API'sinden artımlı çekim")
    p.add_argument("--db", type=Path, default=VARSAYILAN_DB)
    p.add_argument("--ham", type=Path, default=VARSAYILAN_HAM_KLASOR, help="Ham yanıtların klasörü")
    p.add_argument("--gun", type=int, default=3, help="İlk çalıştırmada kaç gün geriye gidilsin")
    p.add_argument("--sayfa-boyutu", type=int, default=1000)
    p.add_argument("--istek-arasi", type=float, default=5.0, help="İstekler arası bekleme (sn)")
    a = p.parse_args()
    logging.Formatter.converter = time.gmtime  # günlükler UTC
    logging.basicConfig(level=logging.INFO, format="%(asctime)sZ %(levelname)s %(message)s")
    con = db_ac(a.db)
    yeni = topla(con, a.ham, a.gun, a.sayfa_boyutu, istek_arasi=a.istek_arasi)
    toplam = con.execute("SELECT COUNT(*) FROM sgb_kayit").fetchone()[0]
    log.info("Bitti: %d yeni kayıt, veritabanında toplam %d kayıt", yeni, toplam)


if __name__ == "__main__":
    main()
