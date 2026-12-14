"""Deney sonuçlarından sunum/rapor görselleri üretir (PNG, açık tema).

Renkler dataviz rehberinin doğrulanmış kategorik paletinden, sabit sırayla (mavi, turuncu, su yeşili,
sarı). Her grafikte değerler doğrudan yazılı; renk tek başına anlam taşımaz.
Kullanım: uv run python -m eval.ingilizce.cizim
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from eval.ingilizce.deney_ml import MODEL_ADI, SONUC

GORSEL = SONUC / "gorseller"
RENK = ["#257de0", "#f47230", "#00b894", "#f2a600"]
YAZI, YAZI2, IZGARA = "#191919", "#666666", "#e6e6e6"
MAVI_RAMPA = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": YAZI, "axes.labelcolor": YAZI2,
    "axes.edgecolor": IZGARA, "xtick.color": YAZI2, "ytick.color": YAZI2, "axes.spines.top": False,
    "axes.spines.right": False, "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight",
})
LLM_ADI = "Yerel LLM, eğitimsiz (qwen3:8b, SmishX talimatı)"
KISA = {"url_kurali": "URL kuralı", "bicim": "Biçim\nözellikleri", "nb": "Naive\nBayes", "lr": "TF-IDF\n+ LR",
        "svm": "TF-IDF\n+ SVM", "lr_maskeli": "Maskeli\nTF-IDF + LR", "llm": "Yerel LLM\n(eğitimsiz)"}


def _yz(v: float, ondalik: int = 0) -> str:
    """Türkçe yüzde yazımı: %62,5 (işaret önde, ondalık virgül)."""
    return "%" + f"{v * 100:.{ondalik}f}".replace(".", ",")


YUZDE_EKSEN = matplotlib.ticker.FuncFormatter(lambda v, _: _yz(v))
VIRGUL_EKSEN = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.1f}".replace(".", ","))


def _kaydet(fig, ad: str) -> None:
    GORSEL.mkdir(parents=True, exist_ok=True)
    fig.savefig(GORSEL / ad, facecolor="white")
    plt.close(fig)
    print("yazıldı:", GORSEL / ad)


def _llm() -> pd.DataFrame | None:
    yol = SONUC / "d5_llm_qwen3_8b.csv"
    return pd.read_csv(yol) if yol.exists() else None


def f1_koken() -> None:
    k = pd.read_csv(SONUC / "d2_koken.csv", index_col=0)
    sira = ["SP24 (2022–23)", "UCI (2011)", "Mendeley (yalnız)", "Hiçbirinde yok"]
    k = k.reindex(columns=sira).fillna(0)
    etiket = {"smishing": "Smishing (259)", "spam": "Spam (319)", "legitimate": "Meşru (622)"}
    fig, ax = plt.subplots(figsize=(9, 3.2))
    y = np.arange(len(k))[::-1]
    sol = np.zeros(len(k))
    for i, s in enumerate(sira):
        v = k[s].to_numpy()
        ax.barh(y, v, left=sol, color=RENK[i], height=0.6, edgecolor="white", linewidth=2, label=s)
        for yy, vv, ll in zip(y, v, sol):
            if vv >= 30:
                ax.text(ll + vv / 2, yy, f"{int(vv)}", ha="center", va="center", color="white" if i in (0, 1) else YAZI,
                        fontsize=9, fontweight="bold")
        sol += v
    ax.set_yticks(y, [etiket[i] for i in k.index])
    ax.set_xlabel("Mesaj sayısı")
    ax.legend(ncol=4, loc="lower left", bbox_to_anchor=(0, 1.02), frameon=False, fontsize=9)
    ax.set_title("SmishX veri setinin kökeni: sınıflar farklı dönemlerden geliyor", loc="left", pad=28, fontsize=12)
    ax.grid(axis="x", color=IZGARA, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.text(0, -0.06, "Bir mesaj, URL ve rakamlar çıkarıldıktan sonra metni o sette birebir geçiyorsa o kökene atandı "
             "(öncelik: SP24 > UCI > Mendeley).", fontsize=8, color=YAZI2)
    _kaydet(fig, "f1_smishx_koken.png")


def _d1_d4() -> pd.DataFrame:
    d1 = pd.read_csv(SONUC / "d1_smishx_cv_ozet.csv", index_col=0)
    d34 = pd.read_csv(SONUC / "d3_d4_setler_arasi.csv")
    d4 = d34[d34["deney"] == "D4"].set_index("model")
    satir = []
    for m in ["url_kurali", "bicim", "nb", "lr", "svm", "lr_maskeli"]:
        satir.append({"model": MODEL_ADI[m], "ic": d1.loc[m, "dengeli_dogruluk_mean"], "dis": d4.loc[m, "dengeli_dogruluk"],
                      "dis_alt": d4.loc[m, "ga95_alt"], "dis_ust": d4.loc[m, "ga95_ust"]})
    llm = _llm()
    if llm is not None and {"smishx_diger", "smishx_kaynak_disi"} <= set(llm["kume"]):
        a = llm.set_index("kume")
        satir.append({"model": LLM_ADI, "ic": a.loc["smishx_diger", "dengeli_dogruluk"],
                      "dis": a.loc["smishx_kaynak_disi", "dengeli_dogruluk"],
                      "dis_alt": a.loc["smishx_kaynak_disi", "ga95_alt"], "dis_ust": a.loc["smishx_kaynak_disi", "ga95_ust"]})
    return pd.DataFrame(satir)


def _d4_n() -> int:
    d34 = pd.read_csv(SONUC / "d3_d4_setler_arasi.csv")
    return int(d34[d34["test"].str.startswith("SmishX kaynak dışı")]["n"].iloc[0])


def _d4_mesru_n() -> int:
    import json
    return int(json.loads((SONUC / "ozet.json").read_text(encoding="utf-8"))["d4_boyut"]["test"]["legitimate"])


def f2_rastgele_vs_kaynak_disi() -> None:
    d = _d1_d4()
    fig, ax = plt.subplots(figsize=(9, 0.62 * len(d) + 1.6))
    y = np.arange(len(d))[::-1]
    for yy, r in zip(y, d.itertuples()):
        ax.plot([r.dis, r.ic], [yy, yy], color="#c9c9c9", linewidth=2, zorder=1)
        ax.plot([r.dis_alt, r.dis_ust], [yy - 0.18, yy - 0.18], color=RENK[1], linewidth=1.2, alpha=0.7)
        ax.scatter(r.ic, yy, s=70, color=RENK[0], zorder=3, edgecolor="white", linewidth=1.5)
        ax.scatter(r.dis, yy, s=70, color=RENK[1], zorder=3, edgecolor="white", linewidth=1.5)
        ax.text(r.ic + 0.008, yy + 0.12, _yz(r.ic, 1), fontsize=8.5, color=YAZI, va="bottom")
        ax.text(r.dis - 0.008, yy + 0.12, _yz(r.dis, 1), fontsize=8.5, color=YAZI, va="bottom", ha="right")
    ax.axvline(0.5, color=YAZI2, linestyle=":", linewidth=1)
    ax.text(0.505, -0.5, "yazı-tura (0,5)", fontsize=8, color=YAZI2, va="center")
    ax.set_yticks(y, d["model"])
    ax.set_xlim(0.45, 1.04)
    ax.xaxis.set_major_formatter(VIRGUL_EKSEN)
    ax.set_xlabel("Dengeli doğruluk (meşru ve zararlı doğruluğunun ortalaması)")
    ax.scatter([], [], color=RENK[0], s=50, label="SmishX içinde, rastgele bölme (makaledeki gibi)")
    ax.scatter([], [], color=RENK[1], s=50, label=f"SmishX'in kaynak dışı {_d4_n()} tekil mesajı (%95 GA çizgisi)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=1, frameon=False, fontsize=9)
    ax.set_title("Aynı modeller, aynı veri seti: test mesajları başka kaynaktan gelince başarı çöküyor",
                 loc="left", pad=44, fontsize=12)
    ax.grid(axis="x", color=IZGARA, linewidth=0.8)
    ax.set_axisbelow(True)
    _kaydet(fig, "f2_rastgele_vs_kaynak_disi.png")


def f3_sinif_bazinda() -> None:
    d34 = pd.read_csv(SONUC / "d3_d4_setler_arasi.csv")
    d4 = d34[d34["deney"] == "D4"].set_index("model")
    satir = [(KISA[m], d4.loc[m, "dogru_smishing"], d4.loc[m, "dogru_spam"], d4.loc[m, "dogru_legitimate"])
             for m in ["url_kurali", "bicim", "nb", "lr", "svm", "lr_maskeli"]]
    llm = _llm()
    if llm is not None and "smishx_kaynak_disi" in set(llm["kume"]):
        a = llm.set_index("kume").loc["smishx_kaynak_disi"]
        satir.append((KISA["llm"], a["dogru_smishing"], a["dogru_spam"], a["dogru_legitimate"]))
    d = pd.DataFrame(satir, columns=["model", "Smishing", "Spam", "Meşru"])
    fig, ax = plt.subplots(figsize=(10, 4.4))
    x = np.arange(len(d))
    g = 0.26
    for i, c in enumerate(["Smishing", "Spam", "Meşru"]):
        ax.bar(x + (i - 1) * g, d[c], width=g - 0.03, color=RENK[i], label=c, edgecolor="white", linewidth=1)
        if c == "Meşru":
            for xx, v in zip(x, d[c]):
                ax.text(xx + g, v + 0.02, _yz(v), ha="center", fontsize=8.5, color=YAZI, fontweight="bold")
    ax.set_xticks(x, d["model"], fontsize=9)
    ax.set_ylim(0, 1.1)
    ax.set_ylabel("Sınıf içi doğruluk")
    ax.yaxis.set_major_formatter(YUZDE_EKSEN)
    ax.legend(ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False)
    ax.set_title(f"Kaynak dışı testte hata neredeyse tamamen meşru mesajlarda ({_d4_mesru_n()} güncel bildirim)", loc="left", pad=26, fontsize=12)
    ax.grid(axis="y", color=IZGARA, linewidth=0.8)
    ax.set_axisbelow(True)
    _kaydet(fig, "f3_kaynak_disi_sinif_bazinda.png")


def f4_isi_haritasi() -> None:
    d34 = pd.read_csv(SONUC / "d3_d4_setler_arasi.csv")
    d1 = pd.read_csv(SONUC / "d1_smishx_cv_ozet.csv", index_col=0)
    modeller = ["url_kurali", "bicim", "nb", "lr", "svm", "lr_maskeli"]
    sut = {
        "SmishX içi\nrastgele bölme": ("d1", None),
        "SmishX\nkaynak dışı": ("D4", "SmishX kaynak dışı"),
        "UCI 2011\n(SmishX'te yok)": ("D3", "UCI (SmishX'te yok)"),
        "Mendeley\n(UCI dışı)": ("D3", "Mendeley (SmishX ve UCI'de yok)"),
        "SP24 2022–23\n(yalnız zararlı)*": ("D3", "SP24 (İngilizce, SmishX'te yok)"),
    }
    M = np.full((len(modeller), len(sut)), np.nan)
    for j, (ad, (dn, t)) in enumerate(sut.items()):
        for i, m in enumerate(modeller):
            if dn == "d1":
                M[i, j] = d1.loc[m, "dengeli_dogruluk_mean"]
            else:
                r = d34[(d34["model"] == m) & d34["test"].str.startswith(t)].iloc[0]
                M[i, j] = r["dengeli_dogruluk"] if pd.notna(r.get("dengeli_dogruluk")) else r["duyarlilik_zararli"]
    satir_adlari = [MODEL_ADI[m] for m in modeller]
    llm = _llm()
    if llm is not None:
        a = llm.set_index("kume")
        esle = {"smishx_diger": 0, "smishx_kaynak_disi": 1, "uci_orneklem": 2, "mendeley_orneklem": 3, "sp24_orneklem": 4}
        satir = np.full(len(sut), np.nan)
        for k, j in esle.items():
            if k in a.index:
                satir[j] = a.loc[k, "dengeli_dogruluk"] if pd.notna(a.loc[k].get("dengeli_dogruluk")) else a.loc[k, "duyarlilik_zararli"]
        M = np.vstack([M, satir])
        satir_adlari.append(LLM_ADI.replace(", SmishX talimatı", ""))
    cmap = LinearSegmentedColormap.from_list("mavi", MAVI_RAMPA)
    fig, ax = plt.subplots(figsize=(10, 0.55 * len(satir_adlari) + 1.8))
    ax.imshow(M, cmap=cmap, vmin=0.5, vmax=1.0, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if np.isnan(M[i, j]):
                ax.text(j, i, "—", ha="center", va="center", color=YAZI2)
            else:
                ax.text(j, i, _yz(M[i, j]), ha="center", va="center", fontsize=9.5,
                        color="white" if M[i, j] > 0.7 else YAZI)
    ax.set_xticks(range(len(sut)), list(sut), fontsize=8.5)
    ax.set_yticks(range(len(satir_adlari)), satir_adlari, fontsize=9)
    ax.xaxis.tick_top()
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(sut)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(satir_adlari)), minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="both", length=0)
    ax.set_title("SmishX ile eğitilen modeller başka setlerde (dengeli doğruluk)", loc="left", pad=40, fontsize=12)
    dipnot = ("* SP24'te meşru mesaj yok; o sütunda yalnızca zararlıları yakalama oranı (duyarlılık). "
              "Her test kümesinden SmishX'te geçen mesajlar çıkarıldı.")
    if llm is not None:
        dipnot += ("\nLLM satırı eğitimsizdir; UCI, Mendeley ve SP24 sütunlarında rastgele örneklem "
                   "(400 / 300 / 300), SmishX içi sütununda SmishX'in kaynak dışı olmayan kısmı.")
    fig.text(0, -0.02, dipnot, fontsize=8, color=YAZI2)
    _kaydet(fig, "f4_setler_arasi_isi_haritasi.png")


def f5_turkce() -> None:
    d = pd.read_csv(SONUC / "d6_turkce.csv")
    d = d[d["model"] == "lr"]
    testler = ["Kendi içinde 5 katlı ÇD", "Oltanom test: meşru (güncel, zor negatif)",
               "Oltanom test: oltalama (yeni şablonlar)", "IMC25 Türkçe: gerçek bildirimler"]
    etiket = ["Kendi içinde\n5 katlı ÇD", "Güncel meşru\n(Oltanom test)", "Yeni şablon oltalama\n(Oltanom test)",
              "Gerçek Türkçe\nbildirimler (IMC25)"]
    egitimler = sorted(d["egitim"].unique(), key=lambda s: not s.startswith("Karışık"))
    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    x = np.arange(len(testler))
    g = 0.36
    for i, e in enumerate(egitimler):
        v = [d[(d["egitim"] == e) & (d["test"] == t)]["genel_dogruluk"].iloc[0] for t in testler]
        ax.bar(x + (i - 0.5) * g, v, width=g - 0.04, color=RENK[i + 1 if i == 0 else 0], label=e, edgecolor="white")
        for xx, vv in zip(x, v):
            ax.text(xx + (i - 0.5) * g, vv + 0.02, _yz(vv), ha="center", fontsize=9, color=YAZI)
    ax.set_xticks(x, etiket, fontsize=9)
    ax.set_ylim(0, 1.12)
    ax.yaxis.set_major_formatter(YUZDE_EKSEN)
    ax.set_ylabel("Doğruluk (TF-IDF + LR)")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, fontsize=9)
    ax.set_title("Türkçede de aynı tuzak: kendi içinde %100, dışarıda değil", loc="left", pad=44, fontsize=12)
    ax.grid(axis="y", color=IZGARA, linewidth=0.8)
    ax.set_axisbelow(True)
    _kaydet(fig, "f5_turkce_koken.png")


def main() -> None:
    f1_koken()
    f2_rastgele_vs_kaynak_disi()
    f3_sinif_bazinda()
    f4_isi_haritasi()
    f5_turkce()


if __name__ == "__main__":
    main()
