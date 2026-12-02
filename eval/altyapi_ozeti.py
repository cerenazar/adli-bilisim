"""Otomatik toplama altyapısının günlük çalışma kanıtı (H1: "listenin her gün otomatik taranması").

Gün gün (UTC): toplayıcı çalışma sayısı, SGB'den gelen yeni kayıt, sayfa yakalama denemesi ve canlı sayfa,
delil bütünlüğü doğrulanan yakalama. Kaynak: data/sgb.sqlite (calisma, sgb_kayit, sayfa_yakalama tabloları).
Kullanım: uv run python -m eval.altyapi_ozeti
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent


def main() -> None:
    db = sqlite3.connect(KOK / "data" / "sgb.sqlite")
    calisma = dict(((g, (n, y)) for g, n, y in db.execute(
        "SELECT substr(baslangic_utc,1,10), COUNT(*), SUM(yeni_kayit) FROM calisma GROUP BY 1")))
    yakalama = {g: (n, c, b) for g, n, c, b in db.execute(
        "SELECT substr(baslangic_utc,1,10), COUNT(*), SUM(canli_mi), SUM(butunluk_ok) FROM sayfa_yakalama GROUP BY 1")}
    print("| Gün (UTC) | Toplayıcı çalışması | Yeni SGB kaydı | Yakalama denemesi | Canlı sayfa | Bütünlüğü doğrulanan |")
    print("|---|---|---|---|---|---|")
    for g in sorted(set(calisma) | set(yakalama)):
        n, y = calisma.get(g, (0, 0))
        d, c, b = yakalama.get(g, (0, 0, 0))
        print(f"| {g} | {n} | {y or 0} | {d} | {c or 0} | {b or 0}/{d} |")
    (toplam,) = db.execute("SELECT COUNT(*) FROM sgb_kayit").fetchone()
    print(f"\nToplam SGB kaydı: {toplam}")


if __name__ == "__main__":
    main()
