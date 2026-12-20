"""H3 değerlendirmesi: çelişki skoru, tek kaynaklı referans modellerle karşılaştırılır. TASLAK (20.12.2026).

Görev: üçlü düzeyinde oltalama / meşru.
  Oltalama: data/dataset/ucluler.jsonl (A sentetik, C gerçek).  Meşru: data/dataset/mesru_ucluler.jsonl (M).
Değerlendirme kümeleri (ayrı ayrı raporlanır, birleştirilmez):
  gercek    C gerçek oltalama + M meşru
  sentetik  A sentetik oltalama + M meşru (mesaj sayfaya bakılarak yazıldı; iyimser üst sınır)

Modeller:
  celiski      scoring.celiski, eğitimsiz kural. "yetersiz_kanit" = çekimser; F1'de meşru (olumsuz) sayılır,
               çekimser oranı ayrıca verilir.
  metin        karakter 2–5-gram TF-IDF + lojistik regresyon (yalnızca mesaj metni). Bağlantılar <URL>, tüm maske
               etiketleri <MASKE> yapılır: IMC25'te bağlantı maskeli, Bulwark'ta açık; bu fark sınıfı ele vermesin.
  url_kural    analyzers/url.py `supheli` kararı (eğitimsiz).
  url_lr       URL modülünün bulgu kodları + uzantı + resmî alan mı → lojistik regresyon.
  kaynak       K9: yalnızca kaynak_turu (karar ağacı). Metin modeli buna yakınsa metni değil kaynağı öğreniyordur.
  kapsam       Sızıntı kontrolü: yalnızca çelişki skorunun "değerlendirilen ilişki sayısı" (karar ağacı).
               Yüksekse skor sınıfı kanıt yokluğundan tahmin edebiliyor demektir.
Bölme: kampanya_id ile StratifiedGroupKFold (5 kat; eval/kampanya_gruplari.py). Eğitimsiz kurallar bölmeden
etkilenmez ama aynı katlarda raporlanır.
Ölçüler: makro-F1 (+ 1000 örneklemli bootstrap %95 aralığı), sınıf başına kesinlik/duyarlılık, karışıklık matrisi.
Ek: çelişki skoru eşik eğrisi (skor ≥ 1..5) ve ilişki çıkarma (ablation).

Kaynak dışarıda bırakma (LOSO): oltalama ve meşru üçlüler büyük ölçüde farklı kaynaklardan geldiği için (oltalama
IMC25/Şikayetvar, meşru Bulwark) rastgele katlarda eğitilen modeller kaynağı öğrenebilir. LOSO'da her kaynak türü
sırayla test edilir, model yalnızca DİĞER kaynaklarla eğitilir; tahminler birleştirilip tek makro-F1 verilir.
Eğitimsiz çelişki kuralı bölmeden etkilenmez. Bu tablo, "kaynağı tanımadan genelleme" sorusunun cevabıdır.

Birleşik modeller (üç kaynağı birlikte kullanma):
  iliski_lr    çelişki ilişkilerinin durumları (5 ilişki x 3 durum) -> lojistik regresyon (öğrenilmiş ağırlık).
  birlesik     metin TF-IDF + ilişki durumları -> lojistik regresyon.

Kullanım: uv run python -m eval.h3_degerlendirme
Çıktı:    eval/sonuclar/h3_degerlendirme.json
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support
from scipy.sparse import hstack
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.model_selection import LeaveOneGroupOut, StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.tree import DecisionTreeClassifier

from analyzers import url as url_modulu
from scoring import celiski

KOK = Path(__file__).resolve().parent.parent
OLTALAMA = KOK / "data" / "dataset" / "ucluler.jsonl"
MESRU = KOK / "data" / "dataset" / "mesru_ucluler.jsonl"
TEMA = KOK / "data" / "dataset" / "tema_ucluler.jsonl"  # C_tema: ayrı küme, ana sonuca karışmaz
KAMPANYA = Path(__file__).resolve().parent / "sonuclar" / "kampanya_gruplari.json"
SONUC = Path(__file__).resolve().parent / "sonuclar" / "h3_degerlendirme.json"
TOHUM = 0
KAT = 5


def oku(yol: Path) -> list[dict]:
    return [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines() if s.strip()] if yol.exists() else []


def metni_normallestir(t: str) -> str:
    t = re.sub(r"(hxxps?|https?)://\S+|\b[\w.-]+\.(com|net|org|tr|li|im|ly|xyz|top|me|co)(/\S*)?", " <URL> ", t,
               flags=re.I)
    return re.sub(r"<[A-Z_]+(:[^>]*)?>", " <MASKE> ", t)


def url_oznitelik(u: dict) -> dict:
    a = url_modulu.analiz_et(u["url"]["value"])
    o = {f"bulgu={b.kod}": 1 for b in a.bulgular}
    o[f"uzanti={a.uzanti}"] = 1
    o["resmi"] = int(a.resmi_marka is not None)
    o["bilinen_mesru"] = int(a.bilinen_mesru)
    return o


def olcu(y: np.ndarray, p: np.ndarray, rng: np.random.Generator, n_boot: int = 1000) -> dict:
    f1 = f1_score(y, p, average="macro", zero_division=0)
    boot = []
    for _ in range(n_boot):
        i = rng.integers(0, len(y), len(y))
        if len(set(y[i])) == 2:
            boot.append(f1_score(y[i], p[i], average="macro", zero_division=0))
    k, d, _, _ = precision_recall_fscore_support(y, p, labels=[1, 0], average=None, zero_division=0)
    tn, fp, fn, tp = confusion_matrix(y, p, labels=[0, 1]).ravel()
    return {"makro_f1": round(f1, 3), "makro_f1_%95": [round(float(np.percentile(boot, 2.5)), 3),
                                                       round(float(np.percentile(boot, 97.5)), 3)],
            "oltalama": {"kesinlik": round(k[0], 3), "duyarlilik": round(d[0], 3)},
            "mesru": {"kesinlik": round(k[1], 3), "duyarlilik": round(d[1], 3)},
            "karisiklik": {"dogru_oltalama": int(tp), "kacan_oltalama": int(fn), "yanlis_alarm": int(fp),
                           "dogru_mesru": int(tn)}}


def iliski_oznitelik(s) -> dict:
    return {f"{i.ad}={i.durum}": 1 for i in s.iliskiler}


class Birlesik(BaseEstimator, ClassifierMixin):
    """X: (normalleştirilmiş metin, ilişki durumları sözlüğü) çiftleri. Metin TF-IDF + ilişki one-hot -> LR."""

    def fit(self, X, y):
        self.tfidf_ = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)
        self.dv_ = DictVectorizer()
        Z = hstack([self.tfidf_.fit_transform([x[0] for x in X]), self.dv_.fit_transform([x[1] for x in X])])
        self.lr_ = LogisticRegression(max_iter=2000, class_weight="balanced").fit(Z, y)
        return self

    def predict(self, X):
        Z = hstack([self.tfidf_.transform([x[0] for x in X]), self.dv_.transform([x[1] for x in X])])
        return self.lr_.predict(Z)


def tek_sinif_guvenli(model, egitim_y: np.ndarray):
    """LOSO'da eğitim kümesi tek sınıf kalabilir; o zaman o sınıfı sabit tahmin eder."""
    return None if len(set(egitim_y)) > 1 else int(egitim_y[0])


def katlarda(model_kur, X, y: np.ndarray, gruplar: np.ndarray, bolucu=None) -> np.ndarray:
    tahmin = np.zeros_like(y)
    bolucu = bolucu or StratifiedGroupKFold(n_splits=KAT, shuffle=True, random_state=TOHUM)
    for egitim, test in bolucu.split(X, y, gruplar):
        if (sabit := tek_sinif_guvenli(None, y[egitim])) is not None:
            tahmin[test] = sabit
            continue
        model = model_kur()
        model.fit([X[i] for i in egitim] if isinstance(X, list) else X[egitim], y[egitim])
        tahmin[test] = model.predict([X[i] for i in test] if isinstance(X, list) else X[test])
    return tahmin


def kume_degerlendir(ucluler: list[dict], kampanya: dict[str, str], rng) -> dict:
    y = np.array([int(u["labels"]["is_phishing"]) for u in ucluler])
    gruplar = np.array([kampanya.get(u["message"]["mesaj_id"], u["message"]["mesaj_id"]) for u in ucluler])
    sonuclar = [celiski.skorla(u) for u in ucluler]
    tahminler: dict[str, np.ndarray] = {}

    tahminler["celiski"] = np.array([int(s.karar == "celiski_var") for s in sonuclar])
    metinler = [metni_normallestir(u["message"]["text"]) for u in ucluler]
    tahminler["metin"] = katlarda(lambda: make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True),
        LogisticRegression(max_iter=2000, class_weight="balanced")), metinler, y, gruplar)
    tahminler["url_kural"] = np.array([int(url_modulu.analiz_et(u["url"]["value"]).supheli) for u in ucluler])
    tahminler["url_lr"] = katlarda(lambda: make_pipeline(DictVectorizer(), LogisticRegression(
        max_iter=2000, class_weight="balanced")), [url_oznitelik(u) for u in ucluler], y, gruplar)
    tahminler["kaynak"] = katlarda(lambda: make_pipeline(DictVectorizer(), DecisionTreeClassifier(
        random_state=TOHUM)), [{"k=" + u["message"]["source_type"]: 1} for u in ucluler], y, gruplar)
    tahminler["kapsam"] = katlarda(lambda: DecisionTreeClassifier(random_state=TOHUM),
                                   np.array([[s.degerlendirilen] for s in sonuclar]), y, gruplar)
    iliskiler = [iliski_oznitelik(s) for s in sonuclar]
    lr_kur = lambda: make_pipeline(DictVectorizer(), LogisticRegression(max_iter=2000, class_weight="balanced"))
    tahminler["iliski_lr"] = katlarda(lr_kur, iliskiler, y, gruplar)
    birlesik_X = list(zip(metinler, iliskiler))
    tahminler["birlesik"] = katlarda(Birlesik, birlesik_X, y, gruplar)

    # Kaynak dışarıda bırakma: grup = kaynak türü
    kaynaklar = np.array([u["message"]["source_type"] for u in ucluler])
    logo = LeaveOneGroupOut()
    metin_kur = lambda: make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2,
                                                      sublinear_tf=True),
                                      LogisticRegression(max_iter=2000, class_weight="balanced"))
    loso = {
        "celiski": tahminler["celiski"],
        "metin": katlarda(metin_kur, metinler, y, kaynaklar, logo),
        "url_lr": katlarda(lr_kur, [url_oznitelik(u) for u in ucluler], y, kaynaklar, logo),
        "kaynak": katlarda(lambda: make_pipeline(DictVectorizer(), DecisionTreeClassifier(random_state=TOHUM)),
                           [{"k=" + k: 1} for k in kaynaklar], y, kaynaklar, logo),
        "iliski_lr": katlarda(lr_kur, iliskiler, y, kaynaklar, logo),
        "birlesik": katlarda(Birlesik, birlesik_X, y, kaynaklar, logo),
    }
    kaynak_dokumu = {k: {"oltalama": int(((kaynaklar == k) & (y == 1)).sum()),
                         "mesru": int(((kaynaklar == k) & (y == 0)).sum())} for k in sorted(set(kaynaklar))}
    # Kaynak başına doğruluk: hangi kaynakta kim çöküyor
    kaynak_basina = {ad: {k: round(float((p[kaynaklar == k] == y[kaynaklar == k]).mean()), 3)
                          for k in sorted(set(kaynaklar))} for ad, p in loso.items()}

    esik_egrisi = []
    for t in range(1, 6):
        p = np.array([int(s.degerlendirilen >= celiski.EN_AZ_ILISKI and s.skor >= t) for s in sonuclar])
        esik_egrisi.append({"esik": t, "yanlis_alarm_orani": round(float(((p == 1) & (y == 0)).sum() / max((y == 0).sum(), 1)), 3),
                            "kacan_oltalama_orani": round(float(((p == 0) & (y == 1)).sum() / max((y == 1).sum(), 1)), 3),
                            "makro_f1": round(f1_score(y, p, average="macro", zero_division=0), 3)})
    ablation = {}
    for ad in celiski.ILISKILER:
        p = []
        for s in sonuclar:
            kalan = [i for i in s.iliskiler if i.ad != ad]
            n = sum(i.durum != celiski.BILINMIYOR for i in kalan)
            c = sum(i.durum == celiski.CELISIR for i in kalan)
            p.append(int(n >= celiski.EN_AZ_ILISKI and c >= celiski.VARSAYILAN_ESIK))
        ablation[f"{ad}_cikarilinca"] = round(f1_score(y, np.array(p), average="macro", zero_division=0), 3)

    return {
        "n": {"oltalama": int(y.sum()), "mesru": int((y == 0).sum()), "kampanya_grubu": len(set(gruplar))},
        "modeller": {ad: olcu(y, p, rng) for ad, p in tahminler.items()},
        "kaynak_disarida": {"kaynaklar": kaynak_dokumu,
                            "modeller": {ad: olcu(y, p, rng) for ad, p in loso.items()},
                            "kaynak_basina_dogruluk": kaynak_basina},
        "celiski_cekimser": {"oltalama": sum(s.karar == "yetersiz_kanit" for s, t in zip(sonuclar, y) if t == 1),
                             "mesru": sum(s.karar == "yetersiz_kanit" for s, t in zip(sonuclar, y) if t == 0)},
        "iliski_durumlari": {sinif: {ad: dict(Counter(next(i.durum for i in s.iliskiler if i.ad == ad)
                                                      for s, t in zip(sonuclar, y) if t == deger))
                                     for ad in celiski.ILISKILER}
                             for sinif, deger in (("oltalama", 1), ("mesru", 0))},
        "esik_egrisi": esik_egrisi,
        "ablation_makro_f1": ablation,
        "yanlis_alarmlar": [{"id": u["id"], "mesaj_id": u["message"]["mesaj_id"], "host": u["url"].get("host"),
                             "gerekceler": [i.gerekce for i in s.iliskiler if i.durum == celiski.CELISIR]}
                            for u, s, t in zip(ucluler, sonuclar, y) if t == 0 and s.karar == "celiski_var"],
    }


def main() -> None:
    oltalama, mesru = oku(OLTALAMA), oku(MESRU)
    if not mesru:
        raise SystemExit("Meşru üçlü yok: önce crawler.resmi_yakala ve dataset.olustur çalıştırılmalı.")
    kampanya = json.loads(KAMPANYA.read_text(encoding="utf-8"))["eslesme"]
    rng = np.random.default_rng(TOHUM)
    sonuc = {
        "aciklama": "Taslak. Oltalama ve meşru üçlüler farklı kaynaklardan (IMC25/Şikayetvar/sentetik ve Bulwark); "
                    "'kaynak' satırı bu sızıntının boyutunu gösterir. Meşru sayfalar alan adının ana sayfasıdır.",
        "gercek": kume_degerlendir([u for u in oltalama if not u["synthetic"]] + mesru, kampanya, rng),
        "sentetik": kume_degerlendir([u for u in oltalama if u["synthetic"]] + mesru, kampanya, rng),
    }
    if (tema := oku(TEMA) if TEMA.exists() else []):
        # Ek analiz: markasız mesajlar aynı temadaki sayfayla (C_tema) eklenince gerçek küme ne oluyor?
        sonuc["gercek_arti_tema"] = kume_degerlendir([u for u in oltalama if not u["synthetic"]] + tema + mesru,
                                                     kampanya, rng)
    SONUC.write_text(json.dumps(sonuc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for kume in [k for k in ("gercek", "sentetik", "gercek_arti_tema") if k in sonuc]:
        s = sonuc[kume]
        print(f"== {kume}: {s['n']}")
        for ad, o in s["modeller"].items():
            print(f"  {ad:10s} makro-F1 {o['makro_f1']:.3f} {o['makro_f1_%95']}  {o['karisiklik']}")
        print("  -- kaynak dışarıda bırakma:", s["kaynak_disarida"]["kaynaklar"])
        for ad, o in s["kaynak_disarida"]["modeller"].items():
            print(f"  {ad:10s} makro-F1 {o['makro_f1']:.3f} {o['makro_f1_%95']}  {o['karisiklik']}")
        print("  kaynak başına doğruluk:", s["kaynak_disarida"]["kaynak_basina_dogruluk"])
        print("  çekimser:", s["celiski_cekimser"], " yanlış alarm:", len(s["yanlis_alarmlar"]))
        print("  eşik:", s["esik_egrisi"])
        print("  ablation:", s["ablation_makro_f1"])


if __name__ == "__main__":
    main()
