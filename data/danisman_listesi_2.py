"""
Danismanlar icin ikinci ornek listesi: K1 modelinin TEST ciftlerinden 25 cift.

Gruplar:
  A (15): model skoru yuksek + ortak enzim/hedef var     -> model ve graf ayni yonde
  B (5):  model skoru yuksek + ortak enzim/hedef yok     -> graf zayif, model ne goruyor?
  C (5):  model skoru dusuk  + ortak enzim/hedef var     -> graf mekanizma gosteriyor, model dusuk
Model skoru: ciftin 100 yan etki skorunun ortalamasi (kalibre degil, sadece siralama icin).
Ayni ilac en fazla 3 kez secilir. Satirlar karisik sirada (danisman grubu gormeden degerlendirsin);
secim grubu en sagdaki sutunda.

Cikti: danisman_listesi_2.xlsx (sayfa 1: liste, sayfa 2: sutun aciklamalari)
"""
import os, json
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

PROJE = r"C:\Users\brhmk\OneDrive\Masaüstü\üniversite\Multidisipliner_proje"
PAKET = os.path.join(PROJE, "K1_to_K2_Delivery_Final", "K1_to_K2_Delivery_Final")
CIKTI = os.path.join(PROJE, "danisman_listesi_2.xlsx")
SINIR = 3  # ayni ilac en fazla kac kez

# --- veriler ---
tah = pd.read_csv(os.path.join(PAKET, "06_model_predictions_2443.csv"), encoding="utf-8-sig", dtype={"meddra_id": str})
cift = pd.read_csv(os.path.join(PROJE, "aciklama_283", "cift_aciklama_2443.csv"), dtype=str)
api = json.load(open(os.path.join(PROJE, "aciklama_283", "cift_aciklama_api.json"), encoding="utf-8"))["pairs"]
api_pair = {v["pair_id"]: v for v in api.values()}
gozlenen = pd.read_csv(os.path.join(PAKET, "04_model_pairs_2443.csv"), dtype=str, encoding="utf-8-sig") \
    .set_index("pair_id")["observed_positive_labels"]

# yan etkinin tum ciftlerdeki ortalama skoru: "bu cift icin belirgin" yan etkiyi bulmak icin
se_ort = tah.groupby("meddra_id")["model_score"].mean()
tah["fark"] = tah["model_score"] - tah["meddra_id"].map(se_ort)

test = tah[tah["split"] == "test"]
skor = test.groupby("pair_id").agg(model_ort_skor=("model_score", "mean"),
                                   pozitif_yan_etki=("predicted_label", "sum"))

def belirgin(pid, n=3):
    d = test[test["pair_id"] == pid].sort_values("fark", ascending=False).head(n)
    return "; ".join(f"{r.side_effect_name} ({r.model_score:.2f})" for r in d.itertuples())

c = cift[(cift["split"] == "test") & (cift["aciklama_durumu"] == "tamam")].copy()
c = c.join(skor, on="pair_id")
for k in ["ortak_enzim_sayisi", "ortak_hedef_sayisi", "ortak_tasiyici_sayisi", "ortak_gen_sayisi"]:
    c[k] = c[k].astype(int)
c["enzim_hedef"] = (c["ortak_enzim_sayisi"] + c["ortak_hedef_sayisi"]) > 0

# --- secim ---
sayac, secili = {}, []
def sec(df, adet, grup, neden):
    n = 0
    for r in df.itertuples():
        a, b = r.drug_1_drugbank_id, r.drug_2_drugbank_id
        if r.pair_id in {s["pair_id"] for s in secili}:
            continue
        if sayac.get(a, 0) >= SINIR or sayac.get(b, 0) >= SINIR:
            continue
        secili.append({"pair_id": r.pair_id, "grup": grup, "secim_nedeni": neden})
        sayac[a] = sayac.get(a, 0) + 1
        sayac[b] = sayac.get(b, 0) + 1
        n += 1
        if n >= adet:
            break

sec(c[c["enzim_hedef"]].sort_values("model_ort_skor", ascending=False), 15, "A",
    "Model skoru yüksek, ortak enzim/hedef var")
sec(c[~c["enzim_hedef"]].sort_values("model_ort_skor", ascending=False), 5, "B",
    "Model skoru yüksek, ortak enzim/hedef yok")
sec(c[c["enzim_hedef"]].sort_values("model_ort_skor", ascending=True), 5, "C",
    "Model skoru düşük, ortak enzim/hedef var")

sec_df = pd.DataFrame(secili).merge(c, on="pair_id")
sec_df = sec_df.sample(frac=1, random_state=42).reset_index(drop=True)  # karisik sira

# DrugBank'in kendi hedef kimlikleri DRKG'de adsiz. BE0004796 = DNA: bu hedefi kullanan ilaclar
# sisplatin, siklofosfamid, karmustin, oksaliplatin ve DNA'yi parcalayan dornaz alfa (DRKG'de kontrol edildi).
BE_AD = {"drugbank:BE0004796": "DNA"}

def adla(metin):
    for k, v in BE_AD.items():
        metin = metin.replace(k, v)
    return metin

def yollar(pid, n=3):
    ex = api_pair[pid]["explanation"][:n]
    return adla("\n".join(" → ".join(d["name"] for d in e["path"]) for e in ex))

out = pd.DataFrame({
    "no": range(1, len(sec_df) + 1),
    "ilac_A": sec_df["drug_1_name"],
    "ilac_B": sec_df["drug_2_name"],
    "aciklama_anlamli_mi": "",
    "klinik_risk_tahmini": "",
    "danisman_notu": "",
    "aciklama_yollari": [yollar(p) for p in sec_df["pair_id"]],
    "ortak_enzim": sec_df["ortak_enzim"].fillna(""),
    "ortak_hedef": sec_df["ortak_hedef"].fillna("").map(adla),
    "ortak_tasiyici": sec_df["ortak_tasiyici"].fillna(""),
    "ortak_gen_sayisi": sec_df["ortak_gen_sayisi"],
    "model_ort_skor": sec_df["model_ort_skor"].round(3),
    "model_pozitif_yan_etki": sec_df["pozitif_yan_etki"].astype(int),
    "model_belirgin_yan_etkiler": [belirgin(p) for p in sec_df["pair_id"]],
    "twosides_gozlenen_yan_etki": [int(gozlenen[p]) for p in sec_df["pair_id"]],
    "drugbank_etkilesim_kaydi": sec_df["drkg_drugbank_etkilesim_kaydi"],
    "ilac_A_drugbank": sec_df["drug_1_drugbank_id"],
    "ilac_B_drugbank": sec_df["drug_2_drugbank_id"],
    "pair_id": sec_df["pair_id"],
    "secim_grubu": sec_df["grup"] + ": " + sec_df["secim_nedeni"],
})

aciklamalar = [
    ("no", "Sıra numarası. Satırlar karışık sırada."),
    ("ilac_A, ilac_B", "İlaç çifti. Hepsi modelin test çiftleri: model bu çiftleri eğitimde görmedi."),
    ("aciklama_anlamli_mi", "DOLDURULACAK. Açıklama yolları klinik/farmakolojik olarak anlamlı mı? evet / hayır / emin değilim"),
    ("klinik_risk_tahmini", "DOLDURULACAK. Bu iki ilacın birlikte kullanımında etkileşim riskini nasıl görürsünüz? düşük / orta / yüksek / bilinmiyor"),
    ("danisman_notu", "DOLDURULACAK. Serbest not (örn. bilinen etkileşim, doz ayarı, açıklamada eksik ya da yanlış olan)."),
    ("aciklama_yollari", "Bilgi grafından (DRKG) bulunan en fazla 3 yol. Örn. 'İlaç A → CYP3A4 → İlaç B': iki ilaç da CYP3A4 enzimiyle ilişkili. Bunlar olası biyolojik bağlantılardır, kanıtlanmış etkileşim değildir."),
    ("ortak_enzim / ortak_hedef / ortak_tasiyici", "DrugBank'a göre iki ilacın ortak enzim, hedef ve taşıyıcı proteinleri (en fazla 10)."),
    ("ortak_gen_sayisi", "Tüm kaynaklara göre iki ilacın ilişkili olduğu ortak gen sayısı."),
    ("model_ort_skor", "Modelin 100 yan etki için verdiği skorların ortalaması (0-1). Kalibre edilmiş bir olasılık değildir, yalnızca çiftleri sıralamak için."),
    ("model_pozitif_yan_etki", "Modelin 0,5 eşiğiyle 'var' dediği yan etki sayısı (100 üzerinden)."),
    ("model_belirgin_yan_etkiler", "Bu çift için skoru, o yan etkinin tüm çiftlerdeki ortalamasından en çok yüksek olan 3 yan etki (parantezde skor)."),
    ("twosides_gozlenen_yan_etki", "TWOSIDES verisinde (FDA bildirimleri) bu çift için gözlenen yan etki sayısı (100 üzerinden)."),
    ("drugbank_etkilesim_kaydi", "DRKG'de bu çift için DrugBank etkileşim kaydı var mı."),
    ("secim_grubu", "Neden seçildi. A: model skoru yüksek ve ortak enzim/hedef var (15 çift). B: model skoru yüksek, ortak enzim/hedef yok (5). C: model skoru düşük, ortak enzim/hedef var (5)."),
    ("Not", "Araştırma amaçlıdır. Model klinik olarak doğrulanmadı; sonuçlar tedavi kararı için kullanılmamalı."),
]

with pd.ExcelWriter(CIKTI, engine="openpyxl") as w:
    out.to_excel(w, index=False, sheet_name="liste")
    pd.DataFrame(aciklamalar, columns=["sutun", "anlam"]).to_excel(w, index=False, sheet_name="sutun_aciklamalari")
    ws = w.sheets["liste"]
    ws.freeze_panes = "D2"
    genislik = {"A": 5, "B": 18, "C": 18, "D": 16, "E": 16, "F": 30, "G": 55, "H": 22, "I": 18, "J": 14,
                "K": 10, "L": 10, "M": 10, "N": 45, "O": 10, "P": 10, "Q": 11, "R": 11, "S": 9, "T": 40}
    for k, v in genislik.items():
        ws.column_dimensions[k].width = v
    sari = PatternFill("solid", fgColor="FFF2CC")
    for satir in ws.iter_rows(min_row=1):
        for h in satir:
            h.alignment = Alignment(wrap_text=True, vertical="top")
    for h in ws[1]:
        h.font = Font(bold=True)
    for sut in "DEF":
        for h in ws[sut]:
            h.fill = sari
    ws2 = w.sheets["sutun_aciklamalari"]
    ws2.column_dimensions["A"].width = 38
    ws2.column_dimensions["B"].width = 110
    for satir in ws2.iter_rows():
        for h in satir:
            h.alignment = Alignment(wrap_text=True, vertical="top")
    for h in ws2[1]:
        h.font = Font(bold=True)

print(len(out), "cift ->", CIKTI)
print(out.groupby(out["secim_grubu"].str[0]).size().to_dict())
print(out[["ilac_A", "ilac_B", "ortak_enzim", "model_ort_skor", "secim_grubu"]].to_string())
