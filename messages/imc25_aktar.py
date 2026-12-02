"""IMC25 "Fishing for Smishing" setindeki Türkçe satırları mesaj kayıtlarına aktarır.

Kaynak: Agarwal vd., IMC 2025, CC BY 4.0 (data/external/imc25). Gerçek mesajlardır; marka adları ve
URL'ler veri setinin kendisinde maskelidir (<NAMED_ENTITY>, <URL>). Bu yüzden bu mesajlar yalnızca
C düzeyinde (aynı marka + tema) sayfalarla eşleşebilir.
`scam_type == spam` satırları (düz reklam) alınmaz. Mesajın adına konuştuğu kurum `named_entity`
sütunundan gelir ve `etiket_kaynagi: imc25` olarak işaretlenir.
Kullanım: uv run python -m messages.imc25_aktar
"""

from __future__ import annotations

import re

import pandas as pd

from eval.metin_marka import IMC25, IMC25_ESLEME
from messages.ekle import ekle, kayit_olustur


def main() -> None:
    df = pd.read_csv(IMC25, low_memory=False)
    df = df[df.language.astype(str).str.lower().isin(["tr", "turkish"]) & (df.scam_type != "spam")]
    yeni = eski = 0
    for r in df.itertuples():
        varlik = str(r.named_entity).strip().lower() if isinstance(r.named_entity, str) else None
        # `time` sütunu serbest metin ("Bugün 14:02", "7:28 PM"); yalnızca YYYY-AA biçimindeyse ay alınır
        ay = str(r.time)[:7] if isinstance(r.time, str) and re.match(r"\d{4}-\d{2}", str(r.time)) else None
        ek = {"alinti": "tam", "imc25_zaman": r.time if isinstance(r.time, str) else None, "kaynak_ozeti": "IMC25 (Agarwal vd. 2025), CC BY 4.0",
              "imc25": {"scam_type": r.scam_type, "named_entity": r.named_entity if isinstance(r.named_entity, str) else None,
                        "url_shortener": r.url_shortener if isinstance(r.url_shortener, str) else None},
              "etiket": {"iddia_edilen_marka": IMC25_ESLEME.get(varlik) if varlik else None,
                         "etiket_kaynagi": "imc25"}}
        _, y = ekle(kayit_olustur(str(r.text), "imc25", "sms", ay, ek=ek))
        yeni += y
        eski += not y
    print(f"IMC25: {len(df)} satır, {yeni} yeni kayıt, {eski} zaten vardı ya da yineleniyordu")


if __name__ == "__main__":
    main()
