"""Yerel LLM ile sıfır atış (eğitimsiz) tespit: SmishX'in "bağlamsız" koşulunun (Baseline 1) yerel karşılığı.

SmishX'in tespit talimatı (yizhu-joy/SmishX, main.py, _get_detection_prompt_template) aynen kullanılır.
Makaleden sapmalar (raporda belirtilir):
  - Model GPT-4o değil, yerel qwen3:8b (Ollama, Q4_K_M nicemleme). Düşünme kipi kapalı, sıcaklık 0.
  - Dış bağlam (yönlendirme, WHOIS, sayfa, ekran görüntüsü, marka araması) yok: makaledeki Baseline 1.
  - SmishX kodu bağlam yokken talimatın sonuna "- No URL in the SMS." ekliyor; mesajda URL varken bu
    yanlış bilgi olacağı için eklenmedi. Yalnızca mesaj metni verilir.
Hiçbir URL açılmaz; model yalnızca metni görür.

Sonuçlar mesaj başına önbelleğe yazılır (data/sonuclar_ingilizce/llm_<model>.jsonl); yarıda kalırsa kaldığı
yerden devam eder.
Kullanım:
  uv run python -m eval.ingilizce.deney_llm calistir [--sinir N]
  uv run python -m eval.ingilizce.deney_llm olc
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
import urllib.request

import numpy as np
import pandas as pd

from eval.ingilizce import veri
from eval.ingilizce.deney_ml import HAM_SONUC, SONUC, TOHUM, bootstrap, olc

MODEL = "qwen3:8b"
ONBELLEK = HAM_SONUC / f"llm_{MODEL.replace(':', '_')}.jsonl"

TALIMAT = """I want you to act as a spam detector to determine whether a given SMS is phishing, spam, or legitimate. Your analysis should be thorough and evidence-based. Analyze the SMS by following these steps:
        1. If the SMS is promoting any of the following categories: Online gambling, bets, spins, adult content, digital currency, lottery, it is either spam or phishing.
        2. The SMS is legitimate if it is from known organizations, such as appointment reminders,  OTP (One-Time Password) verification, delivery notifications, account updates, tracking information, or other expected messages.
        3. The SMS is considered legitimate if it involves a conversation between friends, family members, or colleagues.
        4. Promotions and advertisements are considered spam. The SMS is spam if it is promotion from legitimate companies and is not impersonating any brand, but it is advertisements, app download promotions, sales promotions, donation requests, event promotions, online loan services, or other irrelevant information.
        5. The SMS is phishing if it is fraudulent and attempts to deceive recipients into providing sensitive information or clicking malicious links. Phishing SMS may exhibit the following characteristics:
        Promotions or Rewards: Some phishing SMS offer fake prizes, rewards, or other incentives to lure recipients into clicking links or providing personal information.
        Urgent or Alarming Language: Phishing messages often create a sense of urgency or fear, such as threats of account suspension, missed payments, or urgent security alerts.
        Suspicious Links: Phishing messages may contain links to fake websites designed to steal personal information.
        Requests for Personal Information: Phishing SMS may ask for sensitive information like passwords, credit card numbers, social security numbers, or other personal details.
        Grammatical and Spelling Errors: Many phishing messages contain grammatical mistakes or unusual wording, which can be a red flag for recipients.
        Expired Domain: Phishing websites often use domains that expire quickly or are already listed for sale.
        Inconsistency: The URL may be irrelevant to the message content.
        6. Please be aware that: It is common to see shortened URLs in SMS. You can get the expanded URL from the provided redirection chain. Both phishing and legitimate URLs can be shortened. And both phishing and legitimate websites may use a robot-human verification page (CAPTCHA-like mechanism) before granting access the content.
        7. I will provide you with some external information if there is a URL in the SMS. The information includes:
        - Redirect Chain: The URL may redirect through multiple intermediate links before reaching the final destination; if any of them is flagged as phishing, the original URL becomes suspicious.
        - Brand Search Information:  The top five results from a Google search of the brand name. You can compare if the URL's domain matches the results from Google.
        - Screenshot Description: A description of the website's screenshot, highlighting any notable visual elements.
        - HTML Content Summary: The title of HTML, and the summary of its content.
        - Domain Information: The domain registration details, including registrar, creation date, and DNS records, which are analyzed to verify the domain's legitimacy.
        8. Please give your rationales before making a decision. And your output should be in json format and should not have any other output:
        - brand\\_impersonated: brand name associated with the SMS, if applicable.
        - URL: any URL appears in SMS, if no URL, answer "non".
        - rationales: detailed rationales for the determination, up to 500 words. Directly give sentences, do not categorize the rationales. Only tell the reasons why the SMS is legitimate or not, do not include the reasons why the SMS is spam or phishing.
        - brief\\_reason: brief reason for the determination.
        - category: True or False. If the SMS is legitimate, output False. Else, output True.
        - advice: If the SMS is phishing, output potential risk and your advice for the recipients, such as ''Do not respond to this message or access the link.''

        Below is the information of the SMS:"""


def _kimlik(metin: str) -> str:
    return hashlib.sha1(metin.encode("utf-8")).hexdigest()


def sor(metin: str) -> dict:
    govde = {
        "model": MODEL,
        "messages": [{"role": "user", "content": TALIMAT + f"\n- SMS to be analyzed: {metin}\n"}],
        "format": "json", "stream": False, "think": False,
        "options": {"temperature": 0, "seed": TOHUM, "num_ctx": 4096, "num_predict": 700},
    }
    istek = urllib.request.Request("http://localhost:11434/api/chat", data=json.dumps(govde).encode(),
                                   headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=600) as y:
        cevap = json.load(y)
    icerik = cevap["message"]["content"]
    try:
        j = json.loads(icerik)
        kat = j.get("category")
        karar = kat if isinstance(kat, bool) else str(kat).strip().lower() in ("true", "1", "yes")
        hata = None
    except Exception as e:  # biçim bozuksa "zararlı" say (SmishX kodu da hata hâlinde True döndürüyor)
        j, karar, hata = {}, True, repr(e)[:200]
    return {"karar": int(karar), "marka": j.get("brand_impersonated"), "kisa_gerekce": j.get("brief_reason"),
            "gerekce": j.get("rationales"), "hata": hata, "sure_sn": cevap.get("total_duration", 0) / 1e9}


def test_kumeleri() -> dict[str, pd.DataFrame]:
    """Öncelik sırasıyla: önce en bilgilendirici kümeler. Mendeley: her sınıftan 100 (rastgele, sabit tohum)."""
    s = veri.hepsi()
    sx = veri.koken_isaretle(s["smishx"], s)
    ozgun = sx["koken"] == "Hiçbirinde yok"
    sp_en = s["sp24"][s["sp24"]["metin"].map(veri.ingilizce_mi)]
    rng = TOHUM
    uci_t = veri.ayikla(s["uci"], sx)
    uci_orn = pd.concat([uci_t[uci_t["zararli"] == 1].sample(200, random_state=rng),
                         uci_t[uci_t["zararli"] == 0].sample(200, random_state=rng)])
    md_t = veri.ayikla(s["mendeley"], sx, s["uci"])
    md_orn = pd.concat([g.sample(min(len(g), 100), random_state=rng) for _, g in md_t.groupby("sinif")])
    kumeler = {
        "smishx_kaynak_disi": sx[ozgun].drop_duplicates("anahtar"),
        "uci_orneklem": uci_orn,
        "sp24_orneklem": veri.ayikla(sp_en, sx).sample(300, random_state=rng),
        "mendeley_orneklem": md_orn,
        "smishx_diger": sx[~ozgun].drop_duplicates("anahtar"),
    }
    # Sıra karıştırılır: çalışma yarıda kalırsa tamamlanan kısım rastgele bir örneklem olsun
    return {k: d.sample(frac=1, random_state=rng).reset_index(drop=True) for k, d in kumeler.items()}


def onbellek() -> dict[str, dict]:
    if not ONBELLEK.exists():
        return {}
    return {(j := json.loads(s))["id"]: j for s in ONBELLEK.open(encoding="utf-8")}


def calistir(sinir: int | None) -> None:
    HAM_SONUC.mkdir(parents=True, exist_ok=True)
    hazir = onbellek()
    yapilan = 0
    with ONBELLEK.open("a", encoding="utf-8") as f:
        for kume, df in test_kumeleri().items():
            for metin in df["metin"]:
                k = _kimlik(metin)
                if k in hazir:
                    continue
                for deneme in range(3):
                    try:
                        r = sor(metin)
                        break
                    except Exception as e:  # Ollama geçici hata verirse bekle, tekrar dene
                        print("hata", e, flush=True)
                        time.sleep(10 * (deneme + 1))
                else:
                    continue
                f.write(json.dumps({"id": k, "kume": kume, **r}, ensure_ascii=False) + "\n")
                f.flush()
                hazir[k] = r
                yapilan += 1
                if yapilan % 25 == 0:
                    print(f"{kume}: {yapilan} yeni, son süre {r['sure_sn']:.1f} sn", flush=True)
                if sinir and yapilan >= sinir:
                    return


def olc_hepsi() -> pd.DataFrame:
    hazir = onbellek()
    satirlar = []
    for kume, df in test_kumeleri().items():
        df = df.reset_index(drop=True)
        ids = df["metin"].map(_kimlik)
        var = ids.isin(hazir)
        if var.sum() == 0:
            continue
        d = df[var].reset_index(drop=True)
        p = np.array([hazir[i]["karar"] for i in ids[var]])
        r = olc(d, p)
        olcut = "dengeli_dogruluk" if "dengeli_dogruluk" in r else "duyarlilik_zararli"
        alt, ust = bootstrap(d, p, olcut)
        satirlar.append({"kume": kume, "tamamlanan": int(var.sum()), "toplam": int(len(df)), "model": MODEL,
                         "ana_olcut": olcut, "ga95_alt": alt, "ga95_ust": ust,
                         "bicim_hatasi": int(sum(hazir[i]["hata"] is not None for i in ids[var])), **r})
    sonuc = pd.DataFrame(satirlar)
    SONUC.mkdir(parents=True, exist_ok=True)
    sonuc.to_csv(SONUC / f"d5_llm_{MODEL.replace(':', '_')}.csv", index=False)
    return sonuc


# Her LLM kümesinin, ML tahminlerinin bulunduğu dosyası (aynı mesajlar; metin üzerinden eşlenir)
ML_DOSYA = {
    "smishx_kaynak_disi": "tahmin_SmishX_kaynak_dışı_179.csv",  # D4: büyük setlerden gelenlerle eğitilmiş
    "uci_orneklem": "tahmin_UCI_SmishX_te_yok.csv",               # D3: SmishX'in tamamıyla eğitilmiş
    "mendeley_orneklem": "tahmin_Mendeley_SmishX_ve_UCI_de_yok.csv",
    "sp24_orneklem": "tahmin_SP24_İngilizce_SmishX_te_yok.csv",
    "smishx_diger": "d1_tahminler.csv",                           # D1: SmishX içi çapraz doğrulama
}


def eslesik_karsilastir() -> pd.DataFrame:
    """LLM ile ML modellerini aynı mesajlarda karşılaştırır; fark için kesin McNemar testi."""
    from scipy.stats import binomtest

    hazir = onbellek()
    satirlar = []
    for kume, df in test_kumeleri().items():
        yol = HAM_SONUC / ML_DOSYA[kume]
        if not yol.exists():
            continue
        ml = pd.read_csv(yol).drop_duplicates("metin")
        ml["id"] = ml["metin"].map(_kimlik)
        ml = ml[ml["id"].isin(hazir) & ml["id"].isin(df["metin"].map(_kimlik))].reset_index(drop=True)
        if ml.empty:
            continue
        ml["zararli"] = (ml["sinif"] != "legitimate").astype(int)
        p_llm = np.array([hazir[i]["karar"] for i in ml["id"]], dtype=int)
        r_llm = olc(ml, p_llm)
        for m in ["url_kurali", "nb", "lr", "svm"]:
            p_ml = ml[m].to_numpy(dtype=int)
            r_ml = olc(ml, p_ml)
            dogru_llm, dogru_ml = p_llm == ml["zararli"].to_numpy(), p_ml == ml["zararli"].to_numpy()
            b_, c_ = int((dogru_llm & ~dogru_ml).sum()), int((~dogru_llm & dogru_ml).sum())
            p = binomtest(b_, b_ + c_, 0.5).pvalue if b_ + c_ else 1.0
            satirlar.append({
                "kume": kume, "n": len(ml), "ml_model": m,
                "mesru_ml": r_ml.get("ozgulluk_mesru"), "mesru_llm": r_llm.get("ozgulluk_mesru"),
                "zararli_ml": r_ml.get("duyarlilik_zararli"), "zararli_llm": r_llm.get("duyarlilik_zararli"),
                "dengeli_ml": r_ml.get("dengeli_dogruluk"), "dengeli_llm": r_llm.get("dengeli_dogruluk"),
                "yalniz_llm_dogru": b_, "yalniz_ml_dogru": c_, "mcnemar_p": p,
            })
    sonuc = pd.DataFrame(satirlar)
    sonuc.to_csv(SONUC / f"d5_llm_ml_eslesik_{MODEL.replace(':', '_')}.csv", index=False)
    return sonuc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("is_", choices=["calistir", "olc"])
    ap.add_argument("--sinir", type=int)
    a = ap.parse_args()
    if a.is_ == "calistir":
        calistir(a.sinir)
    else:
        pd.set_option("display.width", 250)
        print(olc_hepsi().round(3).to_string())
        print(eslesik_karsilastir().round(3).to_string())
