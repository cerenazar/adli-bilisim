"""K9: Kaynak kestirmesi testi. Sınıf, mesaj metnine hiç bakmadan yalnızca kaynak ve ay bilgisinden
tahmin edilebiliyor mu?

Neden: İngilizce deneyde (SmishX içi) gördüğümüz tuzak: sınıflar farklı kaynaklardan ve farklı yıllardan
geliyorsa bir model metni değil kaynağı öğrenir. Dengeli doğruluk şans düzeyine (ikili sınıfta 0,50)
yakınsa set bu tuzaktan uzaktır; 1'e yakınsa kaynak sınıfı ele veriyordur ve test kaynağa göre ayrılmalıdır.

Öznitelik takımları (hiçbiri metnin içeriğine bakmaz; bicim yalnızca uzunluğuna ve bağlantı varlığına):
  kaynak       : kaynak_turu (bulwark, imc25, sikayetvar, forum, haber)
  ay           : mesajın görüldüğü ay, bilinmiyorsa "bilinmiyor" (Bulwark: toplama_ayi gerçek mesaj ayıdır;
                 arama motoru dizini: gorulme_tarihi; IMC25/forum/haber: bilinmiyor)
  kaynak+ay
  toplama_ayi  : ham toplama_ayi alanı. Bulwark dışında aktarım günü yazıldığı için bir boru hattı izidir;
                 "bu alan modele verilirse ne olur" sorusunun cevabı.
  bicim        : metnin içeriğine değil kabuğuna bakar: uzunluk kovası (<60, 60-119, 120-199, ≥200 karakter),
                 bağlantı var mı, alıntı tam mı kısmi mi. Soru: "Şikayetvar'dan alınan kısa, bağlantısız meşru
                 alıntılar yeni bir kestirme yarattı mı?"
  kaynak+bicim
Sentetik mesajlar hariç tutulur. Sınıf alanı boşsa oltalama sayılır (dataset/olustur.py ile aynı kural).

Yöntem: tek-sıcak kodlama + karar ağacı, 5 katlı tabakalı çapraz doğrulama, dengeli doğruluk.
Kullanım: uv run python -m eval.kaynak_kestirmesi
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

from messages.ekle import MESAJLAR, kayitlari_oku

SONUC = Path(__file__).resolve().parent / "sonuclar" / "kaynak_kestirmesi.json"
TAKIMLAR = {"kaynak": ["kaynak"], "ay": ["ay"], "kaynak+ay": ["kaynak", "ay"], "toplama_ayi": ["toplama_ayi"],
            "bicim": ["uzunluk", "link", "alinti"], "kaynak+bicim": ["kaynak", "uzunluk", "link", "alinti"]}


def uzunluk_kovasi(metin: str) -> str:
    n = len(metin or "")
    return "<60" if n < 60 else "60-119" if n < 120 else "120-199" if n < 200 else ">=200"


def link_var(k: dict) -> str:
    if k.get("urller"):
        return "evet"
    return {True: "evet", False: "hayir"}.get(k.get("link_var"), "hayir")


def mesaj_ayi(k: dict) -> str:
    if k.get("kaynak_turu") == "bulwark" and k.get("toplama_ayi"):
        return k["toplama_ayi"]
    tarih = str(k.get("gorulme_tarihi") or "")
    return tarih[:7] if len(tarih) >= 7 else "bilinmiyor"


def satirlar(kayitlar: list[dict]) -> list[dict]:
    return [{"sinif": k.get("sinif") or "oltalama", "kaynak": k.get("kaynak_turu") or "?", "ay": mesaj_ayi(k),
             "toplama_ayi": k.get("toplama_ayi") or "?", "uzunluk": uzunluk_kovasi(k.get("metin", "")),
             "link": link_var(k), "alinti": k.get("alinti") or "?"}
            for k in kayitlar if not k.get("sentetik")]


def dengeli_dogruluk(veri: list[dict], ozellikler: list[str], kat: int = 5, tohum: int = 0) -> float:
    y = np.array([v["sinif"] for v in veri])
    x = OneHotEncoder(handle_unknown="ignore").fit_transform([[v[o] for o in ozellikler] for v in veri])
    kat = min(kat, min(Counter(y).values()))
    tahmin = np.empty_like(y)
    for egit, test in StratifiedKFold(kat, shuffle=True, random_state=tohum).split(x, y):
        model = DecisionTreeClassifier(random_state=tohum, class_weight="balanced").fit(x[egit], y[egit])
        tahmin[test] = model.predict(x[test])
    return round(float(balanced_accuracy_score(y, tahmin)), 3)


def olc(veri: list[dict]) -> dict:
    return {ad: dengeli_dogruluk(veri, oz) for ad, oz in TAKIMLAR.items()}


def main(mesajlar: Path = MESAJLAR, cikti: Path = SONUC) -> dict:
    veri = satirlar(kayitlari_oku(mesajlar))
    ikili = [v for v in veri if v["sinif"] in ("oltalama", "mesru")]
    sonuc = {
        "aciklama": "Dengeli doğruluk; metnin içeriğine bakılmadan (bicim yalnızca uzunluk/bağlantı/alıntı türü). Şans düzeyi: ikili 0,50, dört sınıf 0,25.",
        "sinif_x_kaynak": {s: dict(Counter(v["kaynak"] for v in veri if v["sinif"] == s))
                           for s in sorted({v["sinif"] for v in veri})},
        "ikili_oltalama_mesru": {"n": len(ikili), **olc(ikili)},
        "dort_sinif": {"n": len(veri), **olc(veri)},
    }
    cikti.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    return sonuc


if __name__ == "__main__":
    main()
