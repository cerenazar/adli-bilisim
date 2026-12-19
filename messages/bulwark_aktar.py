"""Bulwark Bench TR'nin gerçek SMS'lerini (real_sms) mesaj kayıtlarına aktarır.

Kaynak: Hugging Face `SavienWalker/bulwark-bench-tr`, CC BY 4.0 (data/external/bulwark, SHA-256 KAYNAK.sha256).
Tek bir kişinin telefonundan 2024–2026 arası 434 SMS; kişisel veriler setin kendisinde maskeli, alan adları
korunmuş, bağlantıların yol kısmı kısmen maskeli. Tarih ay düzeyinde.

Sınıf eşlemesi (Bulwark etiketi → bizim sınıfımız):
  legitimate                → mesru
  spam (gerçek işletme reklamı) → reklam
  fraud + kategori "bahis"  → bahis   (Bulwark bunları "ambiguous" işaretliyor: yasa dışı bahis tanıtımı)
  fraud (diğer)             → oltalama

Bulwark'ın yer tutucuları bizim jetonlarımıza çevrilir ("Ad Soyad" → <AD>, "0500 000 00 00" → <TEL>).
Böylece maskeleme aracımız yer tutucu numarayı gerçek numara sanıp takma ada çevirmez (yoksa hepsi aynı
takma adı alır ve sahte bir "kampanya" bağı oluşurdu). Sonra kayıt aracımızın kendi maskelemesi de uygulanır.

Etiketlerin çoğu (345/434) Bulwark'ta Claude tarafından önerilip kutu sahibince onaylanmış; bu bilgi
`bulwark.labeled_by` alanında korunur. Etiketler bizim tarafımızdan da gözden geçirilecek.

Sentetik alt kümeler (hard_synthetic_v1/v2) aktarılmaz.
Kullanım: uv run python -m messages.bulwark_aktar
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from messages.ekle import KOK, ekle, kayit_olustur

KAYNAK = KOK / "data" / "external" / "bulwark" / "real_sms.jsonl"
KANAL = {"sms": "sms", "imessage": "imessage"}
GONDEREN_TURU = {"alfanumerik": "alfanumerik", "kisa_kod": "kisa_kod", "numara": "gsm"}
YER_TUTUCU = [(re.compile(r"\bAd Soyad\b"), "<AD>"), (re.compile(r"\b0500 000 00 00\b"), "<TEL>"),
              (re.compile(r"\bTR00[\s\d…*.]*"), "<IBAN> ")]


# Kaynak setteki açık etiket hataları: id -> (doğru sınıf, gerekçe). Her düzeltme kayda `etiket_duzeltmesi` olarak yazılır.
ETIKET_DUZELTMELERI = {
    "r-0f37796412": ("bahis", "Bulwark 'devlet' kategorisi ve açıklaması yalnızca 'e'; metin ve bağlantı (t.ly/pusulaco) "
                              "Bulwark'ın kendi bahis olarak etiketlediği r-766cc81f01 ve r-10c42ed982 ile aynı kampanya "
                              "(kampanya gruplaması, 15.12.2026)"),
}


def sinif_esle(r: dict) -> str:
    if r.get("id") in ETIKET_DUZELTMELERI:
        return ETIKET_DUZELTMELERI[r["id"]][0]
    if r["label"] == "legitimate":
        return "mesru"
    if r["label"] == "spam":
        return "reklam"
    return "bahis" if r.get("category") == "bahis" else "oltalama"


def yer_tutuculari_cevir(metin: str) -> str:
    for desen, jeton in YER_TUTUCU:
        metin = desen.sub(jeton, metin)
    return metin.replace("  ", " ").strip()


def main(yol: Path = KAYNAK) -> None:
    satirlar = [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()]
    sayac: Counter = Counter()
    for r in satirlar:
        sinif = sinif_esle(r)
        ek = {"alinti": "tam", "kaynak_ozeti": "Bulwark Bench TR (SavienWalker), CC BY 4.0",
              "bulwark": {k: r.get(k) for k in ("id", "label", "category", "difficulty", "hard_tags", "labeled_by",
                                                "eval_split", "ambiguous", "explanation")}}
        if r.get("id") in ETIKET_DUZELTMELERI:
            ek["etiket_duzeltmesi"] = {"kaynak_etiketi": r.get("category") or r["label"], "yeni_sinif": sinif,
                                       "gerekce": ETIKET_DUZELTMELERI[r["id"]][1]}
        gonderen = r.get("sender") if r.get("sender_type") == "alfanumerik" else None
        kayit = kayit_olustur(yer_tutuculari_cevir(r["text"]), "bulwark", KANAL.get(r.get("channel"), "bilinmiyor"),
                              str(r.get("date"))[:7] if r.get("date") else None,
                              GONDEREN_TURU.get(r.get("sender_type"), "bilinmiyor"), ek=ek, sinif=sinif,
                              gonderen_no=gonderen)
        _, yeni = ekle(kayit)
        sayac[(sinif, "yeni" if yeni else "zaten_var")] += 1
    print(f"Bulwark: {len(satirlar)} satır")
    for (sinif, durum), n in sorted(sayac.items()):
        print(f"  {sinif:9s} {durum:10s} {n}")


if __name__ == "__main__":
    main()
