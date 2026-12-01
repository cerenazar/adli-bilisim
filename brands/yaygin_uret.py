"""Bozuk marka yazımı aramasında yanlış alarmı önlemek için "gerçek Türkçe sözcük" listesi üretir.

Fikir: "pazarlama" Pazarama'ya, "sahibinde" sahibinden'e 1 harf uzak; ama bunlar gerçek sözcükler,
bozuk yazılmış marka değil. Mesaj derlemlerinde (TurkishSMSCollection, akuysal) en az 2 kez geçen ve
bir marka sözcüğüne 1 harf uzak olan sözcükler listeye alınır. Liste küçüktür ve elle okunabilir.

Kullanım: uv run python -m brands.yaygin_uret   ->  brands/yaygin_sozcukler.txt
"""

from __future__ import annotations

import collections
from pathlib import Path

import pandas as pd

from analyzers.metin import SOZCUK, bulanik_sozcukler, normallestir, tek_harf_farki

KOK = Path(__file__).resolve().parent.parent
EK = KOK / "data" / "external"
# Derlemde 2 kez geçmeyen ama açıkça gerçek sözcük olanlar (stres testinde bulundu, 02.12.2026)
ELLE = ["sahibinde", "sahibine", "para", "devlet", "pazarlama", "market", "arasi", "yapin", "microsoft"]


def main() -> None:
    metinler = list(pd.read_csv(EK / "turkishsms" / "TurkishSMSCollection.csv", sep=";",
                                on_bad_lines="skip").Message.astype(str))
    for f in (EK / "akuysal" / "data").glob("*.parquet"):
        df = pd.read_parquet(f)
        metinler += list(df[df.columns[0]].astype(str))
    sayac = collections.Counter(t for m in metinler for t in SOZCUK.findall(normallestir(m)))
    hedefler = {h for _, _, h, cok in bulanik_sozcukler() if not cok}
    parcalar = {p for _, s, _, cok in bulanik_sozcukler() if cok for p in normallestir(s).split() if len(p) >= 5}
    hedefler |= parcalar
    # Markanın kendisi (+ek) ya da markanın yaygın bozuk yazımı ("vodafon") listeye girmemeli:
    # bunlar oltalamada da kullanılır ve yakalanmaları istenir.
    tam_hedefler = {h for _, _, h, _ in bulanik_sozcukler()}
    marka_gibi = {s for s in sayac if any(s.startswith(h) or tek_harf_farki(s, h) for h in tam_hedefler)}
    secilen = sorted({s for s, n in sayac.items() if n >= 2 and s not in hedefler and s not in marka_gibi
                      and any(s[0] == h[0] and (tek_harf_farki(s, h) or tek_harf_farki(s[:len(h)], h)
                                                or tek_harf_farki(s[:len(h) - 1], h)) for h in hedefler)}
                     | set(ELLE))
    yol = KOK / "brands" / "yaygin_sozcukler.txt"
    yol.write_text("# brands/yaygin_uret.py ile üretildi; bozuk marka yazımı sayılmayacak gerçek sözcükler\n"
                   + "\n".join(secilen) + "\n", encoding="utf-8")
    print(len(secilen), "sözcük ->", yol.relative_to(KOK))
    print(" ".join(secilen))


if __name__ == "__main__":
    main()
