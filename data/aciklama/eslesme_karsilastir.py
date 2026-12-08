"""
Arzu'nun eslemesi (01_drug_mapping.csv, 286 model ilaci) ile K2 eslemesi
(ilac_eslesme_final.csv, 207 kemoterapi ilaci) karsilastirmasi.

Iki yonden bakar:
  1) Ayni DrugBank ID'ye iki dosyada hangi RxNorm verilmis?
  2) Ayni RxNorm iki dosyada farkli DrugBank ID'ye mi baglanmis? (asil celiski)
Cikti: eslesme_karsilastirma.csv (ilac basina bir satir) ve ekranda ozet.
"""
import os
import pandas as pd

PROJE = r"C:\Users\brhmk\OneDrive\Masaüstü\üniversite\Multidisipliner_proje"
PAKET = os.path.join(PROJE, "K1_to_K2_Delivery_Final", "K1_to_K2_Delivery_Final")
CIKTI = os.path.join(PROJE, "eslesme_karsilastirma.csv")

a = pd.read_csv(os.path.join(PAKET, "01_drug_mapping.csv"), dtype=str, encoding="utf-8-sig")
b = pd.read_csv(os.path.join(PROJE, "ilac_eslesme_final.csv"), dtype=str)
t = pd.read_csv(os.path.join(PROJE, "DRKG-master", "drkg", "hetionet_isimler.tsv"), sep="\t", dtype=str)
hetionet_ad = {k.split("::", 1)[1]: v for k, v in zip(t["id"], t["name"]) if k.startswith("Compound::")}

def kume(x):
    return {s.strip() for s in str(x).split(";") if s.strip() and s.strip() != "nan"}

# Arzu: DrugBank -> RxNorm kumesi (bir DrugBank'a iki RxNorm olabilir), ad
arzu_rx, arzu_ad = {}, {}
for _, r in a.dropna(subset=["drugbank_id"]).iterrows():
    arzu_rx.setdefault(r["drugbank_id"], set()).add(r["rxnorm_id"])
    arzu_ad.setdefault(r["drugbank_id"], r["drug_name"])
arzu_rx_to_db = {r["rxnorm_id"]: r["drugbank_id"] for _, r in a.iterrows()}  # DrugBank'i bos olanlar da
arzu_rx_ad = dict(zip(a["rxnorm_id"], a["drug_name"]))

# K2: DrugBank -> RxNorm (TWOSIDES'ta olan + digerleri)
k2_rx, k2_rx_ts, k2_durum = {}, {}, {}
for _, r in b.iterrows():
    k2_rx_ts[r["drugbank_id"]] = kume(r["rxnorm_id_twosides"])
    k2_rx[r["drugbank_id"]] = kume(r["rxnorm_id_twosides"]) | kume(r["rxnorm_id_diger"])
    k2_durum[r["drugbank_id"]] = r["durum"]
k2_rx_to_db = {}
for db, rx in k2_rx.items():
    for x in rx:
        k2_rx_to_db.setdefault(x, set()).add(db)

satirlar = []
for db in sorted(set(arzu_rx) | set(k2_rx)):
    ar, kr = arzu_rx.get(db, set()), k2_rx.get(db, set())
    if db in arzu_rx and db in k2_rx:
        if not kr:
            sonuc = "K2'de RxNorm yok, Arzu'da var"
        elif ar & kr:
            sonuc = "uyumlu" if ar <= kr else "kismen uyumlu (Arzu'da fazladan RxNorm)"
        else:
            sonuc = "UYUSMUYOR (farkli RxNorm)"
    elif db in arzu_rx:
        sonuc = "sadece Arzu (L01 disi veya K2 listesinde yok)"
    else:
        sonuc = "sadece K2 (modelde yok)"
    # RxNorm uzerinden celiski: Arzu'nun RxNorm'u K2'de baska bir DrugBank'a mi bagli?
    celiski = sorted({d for x in ar for d in k2_rx_to_db.get(x, set()) if d != db})
    satirlar.append({
        "drugbank_id": db,
        "hetionet_adi": hetionet_ad.get(db, ""),
        "arzu_adi": arzu_ad.get(db, ""),
        "arzu_rxnorm": "; ".join(sorted(ar)),
        "k2_rxnorm_twosides": "; ".join(sorted(k2_rx_ts.get(db, set()))),
        "k2_rxnorm_diger": "; ".join(sorted(kr - k2_rx_ts.get(db, set()))),
        "k2_durum": k2_durum.get(db, ""),
        "sonuc": sonuc,
        "rxnorm_celiskisi_k2_drugbank": "; ".join(celiski),
    })

# Arzu'da DrugBank'i bos olan ilaclar: K2 eslemesi bir oneri veriyor mu?
for _, r in a[a["drugbank_id"].isna()].iterrows():
    oneri = sorted(k2_rx_to_db.get(r["rxnorm_id"], set()))
    satirlar.append({
        "drugbank_id": "", "hetionet_adi": "; ".join(hetionet_ad.get(d, "") for d in oneri),
        "arzu_adi": r["drug_name"], "arzu_rxnorm": r["rxnorm_id"],
        "k2_rxnorm_twosides": "", "k2_rxnorm_diger": "", "k2_durum": "",
        "sonuc": "Arzu'da DrugBank yok" + (f" -> K2 onerisi: {', '.join(oneri)}" if oneri else ", K2'de de yok"),
        "rxnorm_celiskisi_k2_drugbank": "",
    })

out = pd.DataFrame(satirlar)
sira = {"UYUSMUYOR (farkli RxNorm)": 0, "kismen uyumlu (Arzu'da fazladan RxNorm)": 1}
out["_s"] = out["sonuc"].map(lambda s: sira.get(s, 0.5 if s.startswith("Arzu'da DrugBank yok") or s.startswith("K2'de") else 2))
out["_c"] = (out["rxnorm_celiskisi_k2_drugbank"] == "").astype(int)
out = out.sort_values(["_c", "_s", "drugbank_id"]).drop(columns=["_s", "_c"])
out.to_csv(CIKTI, index=False, encoding="utf-8-sig")

print("Arzu: DrugBank'li ilac", len(arzu_rx), "| K2:", len(k2_rx))
print("Ortak DrugBank ID:", len(set(arzu_rx) & set(k2_rx)))
print()
print(out["sonuc"].value_counts().to_string())
print()
c = out[out["rxnorm_celiskisi_k2_drugbank"] != ""]
print(f"RxNorm celiskisi (ayni RxNorm, farkli DrugBank): {len(c)}")
if len(c):
    print(c[["drugbank_id", "arzu_adi", "arzu_rxnorm", "rxnorm_celiskisi_k2_drugbank"]].to_string(index=False))
print()
d = out[out["sonuc"].str.startswith(("UYUSMUYOR", "kismen", "K2'de", "Arzu'da DrugBank"))]
print(d[["drugbank_id", "hetionet_adi", "arzu_adi", "arzu_rxnorm", "k2_rxnorm_twosides", "k2_rxnorm_diger", "sonuc"]].to_string(index=False))
print("\nYazildi:", CIKTI)
