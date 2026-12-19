"""SGB zararlı bağlantılar API'sinde terim araması (belgelenmiş `q` parametresi, parça eşleşmesi yapar).

Amaç: Mesajlarda geçen alan adlarının ve marka sözcüklerinin (kgm, ptt, edevlet…) resmî listede olup
olmadığını, hangi kategoride (PH/BP) ve hangi tarihte listelendiğini bulmak. Bulunan kayıtlar
`sgb_kayit` tablosuna da eklenir (yerel veritabanı 28.11.2026 öncesini kapsamıyordu).

Delil zinciri collector.sgb ile aynıdır: her ham yanıt dosyaya yazılır, SHA-256 ve UTC zamanı
`ham_yanit` tablosuna; arama ile yanıt arasındaki bağ `sgb_arama` tablosuna kaydedilir.
İstekler arasında bekleme vardır; 429/5xx yanıtlarında saygili_get geri çekilir.

Kullanım:
    uv run python -m collector.sgb_ara ngpmit.cc btlym.xyz
    uv run python -m collector.sgb_ara --dosya messages/raw/aday_alanlar.txt
    uv run python -m collector.sgb_ara --en-fazla-sayfa 5 kgm
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import time
import urllib.parse
from collections.abc import Callable
from pathlib import Path

from collector.sgb import (API_URL, VARSAYILAN_DB, VARSAYILAN_HAM_KLASOR, HttpGetter, db_ac, ham_kaydet,
                           http_get, kayitlari_yaz, saygili_get, simdi_utc)

SEMA_ARAMA = """
CREATE TABLE IF NOT EXISTS sgb_arama (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    terim        TEXT NOT NULL,
    ham_yanit_id INTEGER NOT NULL REFERENCES ham_yanit(id),
    toplam       INTEGER NOT NULL,      -- API'nin bildirdiği totalCount
    aranma_utc   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_sgb_arama_terim ON sgb_arama(terim);
"""


def arama_url(terim: str, sayfa: int, sayfa_boyutu: int) -> str:
    return f"{API_URL}?{urllib.parse.urlencode({'q': terim, 'per-page': sayfa_boyutu, 'page': sayfa})}"


def terim_ara(con: sqlite3.Connection, ham_klasor: Path, calisma_id: int, terim: str,
              sayfa_boyutu: int = 1000, en_fazla_sayfa: int = 3,
              getter: HttpGetter = http_get, uyku: Callable[[float], None] = time.sleep,
              bekleme: float = 3.0) -> dict:
    """Bir terimi arar, sonuçları kaydeder. {terim, toplam, cekilen, yeni, kayitlar} döner."""
    toplam, cekilen, yeni, kayitlar = 0, 0, 0, []
    sayfa = 1
    while sayfa <= en_fazla_sayfa:
        url = arama_url(terim, sayfa, sayfa_boyutu)
        durum, govde = saygili_get(url, getter=getter, uyku=uyku)
        veri = json.loads(govde)
        modeller = veri.get("models", [])
        etiket = "ara_" + "".join(c if c.isalnum() else "_" for c in terim)[:40] + f"_s{sayfa}"
        ham_id = ham_kaydet(con, ham_klasor, calisma_id, url, durum, govde, len(modeller), etiket)
        toplam = int(veri.get("totalCount", 0))
        con.execute("INSERT INTO sgb_arama (terim, ham_yanit_id, toplam, aranma_utc) VALUES (?,?,?,?)",
                    (terim, ham_id, toplam, simdi_utc()))
        yeni += kayitlari_yaz(con, modeller, ham_id)
        cekilen += len(modeller)
        kayitlar += modeller
        con.commit()
        if cekilen >= toplam or not modeller:
            break
        sayfa += 1
        uyku(bekleme)
    return {"terim": terim, "toplam": toplam, "cekilen": cekilen, "yeni": yeni, "kayitlar": kayitlar}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("terimler", nargs="*")
    p.add_argument("--dosya", type=Path, help="her satırda bir terim; # ile başlayanlar atlanır")
    p.add_argument("--en-fazla-sayfa", type=int, default=3)
    p.add_argument("--bekleme", type=float, default=3.0)
    p.add_argument("--db", type=Path, default=VARSAYILAN_DB)
    a = p.parse_args()

    terimler = list(a.terimler)
    if a.dosya:
        for satir in a.dosya.read_text(encoding="utf-8").splitlines():
            satir = satir.split("#", 1)[0].strip()
            if satir:
                terimler.append(satir)
    if not terimler:
        p.error("en az bir terim gerekli")

    con = db_ac(a.db)
    con.executescript(SEMA_ARAMA)
    calisma_id = con.execute("INSERT INTO calisma (baslangic_utc, durum) VALUES (?, 'basladi')",
                             (simdi_utc(),)).lastrowid
    con.commit()
    toplam_yeni = 0
    try:
        for i, terim in enumerate(terimler):
            if i:
                time.sleep(a.bekleme)
            s = terim_ara(con, VARSAYILAN_HAM_KLASOR, calisma_id, terim, en_fazla_sayfa=a.en_fazla_sayfa,
                          bekleme=a.bekleme)
            toplam_yeni += s["yeni"]
            ornek = ", ".join(f"{k['url']} ({k.get('desc')}, {str(k.get('date'))[:10]})" for k in s["kayitlar"][:4])
            print(f"{terim:28s} toplam={s['toplam']:<6d} çekilen={s['cekilen']:<5d} yeni={s['yeni']:<5d} {ornek}")
        con.execute("UPDATE calisma SET bitis_utc=?, durum='tamam', yeni_kayit=? WHERE id=?",
                    (simdi_utc(), toplam_yeni, calisma_id))
    except Exception as e:
        con.execute("UPDATE calisma SET bitis_utc=?, durum='hata', hata=? WHERE id=?", (simdi_utc(), str(e), calisma_id))
        raise
    finally:
        con.commit()
        con.close()


if __name__ == "__main__":
    main()
