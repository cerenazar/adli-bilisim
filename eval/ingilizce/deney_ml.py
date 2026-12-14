"""İngilizce smishing setlerinde klasik ML deneyleri.

Deneyler
  D1  SmishX içinde çapraz doğrulama (makalenin Tablo 1'iyle aynı biçim). Şablonlar (aynı anahtar) aynı katta.
  D2  Köken denetimi: SmishX mesajlarının hangi büyük setten geldiği.
  D3  Setler arası: SmishX'in tamamıyla eğit, SmishX'te geçmeyen mesajlarla test et
      (SP24-İngilizce, UCI, Mendeley'in UCI dışı kısmı).
  D4  Kaynak dışı test: SmishX'in büyük setlerde de geçen 973 mesajıyla eğit, hiçbir büyük sette geçmeyen
      mesajlarla (tekrarlar teke indirilince 179) test et. Rastgele bölmeyle (D1) aradaki fark, köken kestirmesinin büyüklüğünü ölçer.

Modeller (hiperparametreler sabit, test verisine bakılarak ayarlanmadı)
  url_kurali    URL varsa zararlı (öğrenme yok)
  bicim         Yalnızca biçim özellikleri (uzunluk, büyük harf, rakam, URL/telefon/e-posta var mı...),
                sözcük yok. Gradyan artırmalı ağaç.
  nb            Sözcük sayıları + çok terimli Naive Bayes
  lr            TF-IDF (sözcük 1–2 + harf 2–5) + lojistik regresyon
  svm           Aynı özellikler + doğrusal SVM
  lr_maskeli    URL'ler <url>, rakamlar 0 yapılarak; kampanyaya özgü alan adı ve kodları ezberlemeyi engeller

Çıktılar: eval/sonuclar/ingilizce/*.json, *.csv (toplu ölçümler; ham metin yok)
          data/sonuclar_ingilizce/*.csv (mesaj başına tahminler; ham metin içerir, git dışı)
Kullanım: uv run python -m eval.ingilizce.deney_ml
"""

from __future__ import annotations

import json
import re
import warnings

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin, clone
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import LinearSVC

from eval.ingilizce import veri

warnings.filterwarnings("ignore")
SONUC = veri.KOK / "eval" / "sonuclar" / "ingilizce"
HAM_SONUC = veri.KOK / "data" / "sonuclar_ingilizce"
TOHUM = 20261213


# ---------------------------------------------------------------- modeller
class UrlKurali(BaseEstimator, ClassifierMixin):
    def fit(self, X, y):
        self.classes_ = np.array([0, 1])
        return self

    def predict(self, X):
        return np.array([int(veri.url_var(m)) for m in X])


class Bicim(BaseEstimator, TransformerMixin):
    """Anlamdan bağımsız biçim özellikleri."""

    ADLAR = [
        "uzunluk", "sozcuk", "ort_sozcuk", "buyuk_oran", "rakam_oran", "noktalama_oran", "ascii_disi_oran",
        "url_var", "telefon_var", "eposta_var", "para_simgesi", "unlem", "tamamen_buyuk_sozcuk",
    ]

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        satirlar = []
        for m in X:
            n = max(1, len(m))
            s = m.split()
            satirlar.append([
                len(m), len(s), np.mean([len(w) for w in s]) if s else 0,
                sum(c.isupper() for c in m) / n, sum(c.isdigit() for c in m) / n,
                sum((not c.isalnum()) and (not c.isspace()) for c in m) / n, sum(not c.isascii() for c in m) / n,
                int(veri.url_var(m)), int(bool(re.search(r"(\+?\d[\d\s-]{7,}\d)", m))),
                int(bool(re.search(r"\S+@\S+\.\S+", m))), int(bool(re.search(r"[£$€₹]", m))), m.count("!"),
                sum(w.isupper() and len(w) > 2 for w in s),
            ])
        return np.array(satirlar, dtype=float)


def maskele(m: str) -> str:
    m = veri.URL_RE.sub(" urltoken ", m.lower())
    return re.sub(r"\d+", "0", m)


def _tfidf(on_isleme=None):
    return make_union(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, preprocessor=on_isleme),
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True, preprocessor=on_isleme),
    )


def modeller() -> dict:
    return {
        "url_kurali": UrlKurali(),
        "bicim": make_pipeline(Bicim(), HistGradientBoostingClassifier(random_state=TOHUM)),
        "nb": make_pipeline(CountVectorizer(ngram_range=(1, 2)), MultinomialNB()),
        "lr": make_pipeline(_tfidf(), LogisticRegression(C=10, max_iter=5000, class_weight="balanced")),
        "svm": make_pipeline(_tfidf(), LinearSVC(C=1, class_weight="balanced")),
        "lr_maskeli": make_pipeline(_tfidf(maskele), LogisticRegression(C=10, max_iter=5000, class_weight="balanced")),
    }


MODEL_ADI = {
    "url_kurali": "URL varsa zararlı (kural)",
    "bicim": "Yalnızca biçim özellikleri",
    "nb": "Naive Bayes",
    "lr": "TF-IDF + lojistik regresyon",
    "svm": "TF-IDF + doğrusal SVM",
    "lr_maskeli": "TF-IDF (URL/rakam maskeli) + LR",
}


# ---------------------------------------------------------------- ölçütler
def olc(df: pd.DataFrame, tahmin: np.ndarray) -> dict:
    """Makaledeki gibi sınıf başına doğruluk + ikili ölçütler."""
    y = df["zararli"].to_numpy()
    p = np.asarray(tahmin).astype(int)
    out = {"n": int(len(y))}
    for s in ("smishing", "spam", "legitimate", "malicious"):
        m = (df["sinif"] == s).to_numpy()
        if m.any():
            out[f"dogru_{s}"] = float((p[m] == y[m]).mean())
            out[f"n_{s}"] = int(m.sum())
    out["genel_dogruluk"] = float((p == y).mean())
    if 0 < y.sum() < len(y):
        tpr = float(p[y == 1].mean())
        tnr = float(1 - p[y == 0].mean())
        tp, fp, fn = int(((p == 1) & (y == 1)).sum()), int(((p == 1) & (y == 0)).sum()), int(((p == 0) & (y == 1)).sum())
        kes = tp / (tp + fp) if tp + fp else 0.0
        f1_poz = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
        tn = int(((p == 0) & (y == 0)).sum())
        f1_neg = 2 * tn / (2 * tn + fn + fp) if tn else 0.0
        out.update({
            "duyarlilik_zararli": tpr, "ozgulluk_mesru": tnr, "kesinlik_zararli": kes,
            "dengeli_dogruluk": (tpr + tnr) / 2, "makro_f1": (f1_poz + f1_neg) / 2,
            "yanlis_alarm_orani": 1 - tnr,
        })
    else:
        out["duyarlilik_zararli" if y.sum() else "ozgulluk_mesru"] = float((p == y).mean())
    return out


def bootstrap(df: pd.DataFrame, tahmin: np.ndarray, olcut: str, tekrar: int = 1000) -> tuple[float, float]:
    """Sınıf oranları korunarak (tabakalı) yeniden örnekleme ile %95 güven aralığı."""
    rng = np.random.default_rng(TOHUM)
    idx_s = [np.flatnonzero(df["zararli"].to_numpy() == k) for k in (0, 1)]
    degerler = []
    for _ in range(tekrar):
        idx = np.concatenate([rng.choice(i, size=len(i), replace=True) for i in idx_s if len(i)])
        v = olc(df.iloc[idx].reset_index(drop=True), np.asarray(tahmin)[idx]).get(olcut)
        if v is not None:
            degerler.append(v)
    if not degerler:  # ölçüt hesaplanamıyorsa (ör. tek sınıflı küçük küme) aralık yok
        return float("nan"), float("nan")
    return float(np.percentile(degerler, 2.5)), float(np.percentile(degerler, 97.5))


# ---------------------------------------------------------------- deneyler
def d1_capraz_dogrulama(sx: pd.DataFrame, tekrar: int = 5) -> tuple[pd.DataFrame, pd.DataFrame]:
    X, y = sx["metin"].to_numpy(), sx["zararli"].to_numpy()
    gruplar = sx["anahtar"].factorize()[0]
    tabaka = sx["sinif"].to_numpy()  # 3 sınıfla tabakala, ikili eğit
    satirlar, tahminler = [], []
    for ad, model in modeller().items():
        for t in range(tekrar):
            p = np.zeros(len(y), dtype=int)
            cv = StratifiedGroupKFold(5, shuffle=True, random_state=TOHUM + t)
            for tr, te in cv.split(X, tabaka, gruplar):
                m = clone(model).fit(X[tr], y[tr])
                p[te] = m.predict(X[te])
            r = olc(sx, p)
            zor = (sx["url_var"] & (sx["zararli"] == 0)) | (~sx["url_var"] & (sx["zararli"] == 1))
            r["dogru_zor_altkume"] = float((p[zor] == y[zor]).mean())
            r["n_zor_altkume"] = int(zor.sum())
            satirlar.append({"model": ad, "tekrar": t, **r})
            if t == 0:
                tahminler.append(pd.Series(p, name=ad))
    df = pd.DataFrame(satirlar)
    return df, pd.concat([sx[["metin", "sinif", "koken", "url_var"]], *tahminler], axis=1)


def egit_test(egitim: pd.DataFrame, test: pd.DataFrame) -> dict[str, np.ndarray]:
    X, y = egitim["metin"].to_numpy(), egitim["zararli"].to_numpy()
    return {ad: clone(m).fit(X, y).predict(test["metin"].to_numpy()) for ad, m in modeller().items()}


def main() -> None:
    SONUC.mkdir(parents=True, exist_ok=True)
    HAM_SONUC.mkdir(parents=True, exist_ok=True)
    setler = veri.hepsi()
    sx = veri.koken_isaretle(setler["smishx"], setler)

    # D2 köken
    koken = pd.crosstab(sx["sinif"], sx["koken"]).reindex(["smishing", "spam", "legitimate"])
    koken.to_csv(SONUC / "d2_koken.csv")
    ortusme = {
        s: {ad: int(sx.loc[sx["sinif"] == s, f"var_{ad}"].sum()) for ad in ("uci", "mendeley", "sp24")}
        for s in ("smishing", "spam", "legitimate")
    }
    md, uc = setler["mendeley"], setler["uci"]
    ortusme["mendeley_ici_uci"] = {
        "mendeley_tekil": int(md["anahtar"].nunique()),
        "uci_de_de_var": int(md["anahtar"].drop_duplicates().isin(set(uc["anahtar"])).sum()),
    }
    print("D2 köken\n", koken)

    # D1
    d1, d1_tahmin = d1_capraz_dogrulama(sx)
    d1.to_csv(SONUC / "d1_smishx_cv_tum_tekrarlar.csv", index=False)
    d1_ozet = d1.drop(columns="tekrar").groupby("model").agg(["mean", "std"])
    d1_ozet.columns = [f"{a}_{b}" for a, b in d1_ozet.columns]
    d1_ozet.to_csv(SONUC / "d1_smishx_cv_ozet.csv")
    d1_tahmin.to_csv(HAM_SONUC / "d1_tahminler.csv", index=False)
    print("D1\n", d1_ozet[["genel_dogruluk_mean", "makro_f1_mean", "dogru_legitimate_mean", "dogru_zor_altkume_mean"]])

    # D3 setler arası
    sp_en = setler["sp24"][setler["sp24"]["metin"].map(veri.ingilizce_mi)]
    testler = {
        "SP24 (İngilizce, SmishX'te yok)": veri.ayikla(sp_en, sx),
        "UCI (SmishX'te yok)": veri.ayikla(uc, sx),
        "Mendeley (SmishX ve UCI'de yok)": veri.ayikla(md, sx, uc),
    }
    # D4 kaynak dışı
    ozgun = sx["koken"] == "Hiçbirinde yok"
    # Test kümesi kendi içinde tekilleştirilir (D3'teki ayikla ile aynı kural); eğitimle anahtar ortaklığı
    # tanım gereği yok, çünkü "Hiçbirinde yok" mesajlarının anahtarı hiçbir büyük sette geçmiyor.
    d4_test = sx[ozgun].drop_duplicates("anahtar").reset_index(drop=True)
    testler_d4 = {f"SmishX kaynak dışı ({len(d4_test)})": (sx[~ozgun], d4_test)}

    d3_satir, tum_tahmin = [], {}
    for test_adi, test in testler.items():
        tahm = egit_test(sx, test)
        for ad, p in tahm.items():
            r = olc(test, p)
            olcut = "dengeli_dogruluk" if "dengeli_dogruluk" in r else "duyarlilik_zararli"
            alt, ust = bootstrap(test, p, olcut)
            d3_satir.append({"deney": "D3", "egitim": "SmishX (1.200)", "test": test_adi, "model": ad,
                             "ana_olcut": olcut, "ga95_alt": alt, "ga95_ust": ust, **r})
        tum_tahmin[test_adi] = pd.concat([test[["metin", "sinif"]], pd.DataFrame(tahm)], axis=1)
    for test_adi, (egitim, test) in testler_d4.items():
        tahm = egit_test(egitim, test)
        for ad, p in tahm.items():
            r = olc(test, p)
            alt, ust = bootstrap(test, p, "dengeli_dogruluk")
            d3_satir.append({"deney": "D4", "egitim": f"SmishX, büyük setlerde de geçen ({int((~ozgun).sum())})", "test": test_adi,
                             "model": ad, "ana_olcut": "dengeli_dogruluk", "ga95_alt": alt, "ga95_ust": ust, **r})
        tum_tahmin[test_adi] = pd.concat([test[["metin", "sinif"]], pd.DataFrame(tahm)], axis=1)
    d3 = pd.DataFrame(d3_satir)
    d3.to_csv(SONUC / "d3_d4_setler_arasi.csv", index=False)
    for ad, df in tum_tahmin.items():
        df.to_csv(HAM_SONUC / f"tahmin_{re.sub(r'\W+', '_', ad).strip('_')}.csv", index=False)
    print(d3[["deney", "test", "model", "n", "genel_dogruluk", "ana_olcut", "ga95_alt", "ga95_ust"]].to_string())

    # LR'nin en etkili özellikleri (SmishX'in tamamıyla eğitilmiş, yalnızca sözcük TF-IDF'i, okunabilirlik için)
    v = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=3)
    Xv = v.fit_transform(sx["metin"])
    lr = LogisticRegression(C=10, max_iter=5000, class_weight="balanced").fit(Xv, sx["zararli"])
    adlar, w = np.array(v.get_feature_names_out()), lr.coef_[0]
    o = np.argsort(w)
    ozellik = {"zararli_yonunde": [[adlar[i], round(float(w[i]), 3)] for i in o[::-1][:30]],
               "mesru_yonunde": [[adlar[i], round(float(w[i]), 3)] for i in o[:30]]}

    ozet = {
        "tarih": pd.Timestamp.now(tz="UTC").isoformat(),
        "set_boyutlari": {k: {"satir": int(len(d)), "tekil": int(d["anahtar"].nunique()),
                              "url_orani": round(float(d["url_var"].mean()), 4),
                              "siniflar": d["sinif"].value_counts().to_dict()} for k, d in setler.items()},
        "sp24_ingilizce": {"satir": int(len(sp_en)), "tekil": int(sp_en["anahtar"].nunique())},
        "test_boyutlari": {k: {"n": int(len(t)), "siniflar": t["sinif"].value_counts().to_dict()} for k, t in testler.items()},
        "d4_boyut": {"egitim": int((~ozgun).sum()), "test_satir": int(ozgun.sum()),
                     "test": d4_test["sinif"].value_counts().to_dict()},
        "smishx_ortusme": ortusme,
        "url_regex_if_URL_uyumu": round(float((sx["url_var"] == sx["if_URL"]).mean()), 4),
        # Kökeni bilinen (UCI veya SP24) mesajlarda "UCI ise meşru, SP24 ise zararlı" tahmininin doğruluğu
        "koken_etiket_saflik": (lambda b: {"n": int(len(b)), "dogruluk": round(float(
            ((b["koken"] == "UCI (2011)") == (b["zararli"] == 0)).mean()), 4)})(
            sx[sx["koken"].isin(["UCI (2011)", "SP24 (2022–23)"])]),
        "kaynak_disi_mesru_url_orani": round(float(d4_test[d4_test["zararli"] == 0]["url_var"].mean()), 4),
        "smishx_url_orani_sinif": sx.groupby("sinif")["url_var"].mean().round(4).to_dict(),
        "lr_ozellikleri": ozellik,
    }
    (SONUC / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
