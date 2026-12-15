"""
Modeldeki 286 ilacin ATC siniflari: kaci kanser ilaci, digerleri ne ilaci?

ATC kodlari DRKG'deki DRUGBANK::x-atc kenarlarindan gelir (DrugBank kimligi uzerinden).
Bir ilacin birden fazla ATC kodu olabilir (orn. celecoxib hem M01 hem L01).
Ana sinif secimi: L01 (kemoterapi) > L02 (hormon tedavisi) > L04 (immunsupresan) > ilk kod.
DrugBank kimligi olmayan Medroxyprogesterone ve DRKG'de ATC'si olmayan Megestrol elle G03/L02 yazildi.

Cikti: model_ilac_siniflari.csv (ilac basina bir satir) ve ekranda ozet.
"""
import os
import pandas as pd

PROJE = r"C:\Users\brhmk\OneDrive\Masaüstü\üniversite\Multidisipliner_proje"
DRKG = os.path.join(PROJE, "DRKG-master", "drkg", "drkg.tsv")
PAKET = os.path.join(PROJE, "K1_to_K2_Delivery_Final", "K1_to_K2_Delivery_Final")
CIKTI = os.path.join(PROJE, "model_ilac_siniflari.csv")

GECICI = {"Vincristine": "DB00541", "arsenic trioxide": "DB01169"}  # aciklama_283.py ile ayni
ELLE = {"Medroxyprogesterone": "L02AB02; G03AC06", "Megestrol": "L02AB01; G03AC05"}  # WHO ATC, DRKG'de yok

GRUP1 = {"A": "Sindirim ve metabolizma", "B": "Kan ve kan yapıcı organlar", "C": "Kalp-damar sistemi",
         "D": "Deri", "G": "Ürogenital sistem ve cinsiyet hormonları", "H": "Sistemik hormonlar",
         "J": "Enfeksiyon (antibiyotik, antiviral...)", "L": "Kanser ve bağışıklık", "M": "Kas-iskelet sistemi",
         "N": "Sinir sistemi", "P": "Antiparaziter", "R": "Solunum sistemi", "S": "Duyu organları (göz, kulak)",
         "V": "Diğer"}
GRUP2 = {"L01": "Kemoterapi (antineoplastik)", "L02": "Kanserde hormon tedavisi", "L04": "Bağışıklık baskılayıcı",
         "N05": "Antipsikotik, anksiyolitik, uyku", "N06": "Antidepresan, psikoanaleptik", "N02": "Ağrı kesici (analjezik)",
         "N01": "Anestezik", "N03": "Antiepileptik", "N04": "Parkinson", "N07": "Diğer sinir sistemi",
         "C01": "Kalp tedavisi", "C02": "Antihipertansif", "C03": "Diüretik", "C07": "Beta bloker", "C08": "Kalsiyum kanal bloker",
         "C09": "Renin-anjiyotensin sistemi", "C10": "Kolesterol düşürücü", "C04": "Periferik damar genişletici",
         "M01": "Antiinflamatuvar (NSAİİ)", "M03": "Kas gevşetici", "M05": "Kemik hastalığı", "M02": "Topikal kas-eklem", "M04": "Gut",
         "A02": "Mide asidi (PPI, antiasit)", "A10": "Diyabet", "A07": "İshal / bağırsak", "A08": "Obezite", "A03": "Bağırsak kasılması",
         "A04": "Bulantı-kusma (antiemetik)", "A12": "Mineral takviyesi",
         "J01": "Antibiyotik", "J02": "Antifungal", "J04": "Antimikobakteriyel", "J05": "Antiviral",
         "R03": "Astım / KOAH", "R05": "Öksürük", "R06": "Antihistaminik", "S01": "Göz ilacı",
         "B01": "Kan sulandırıcı", "B02": "Kanama durdurucu", "B05": "Kan yerine geçen / infüzyon",
         "G01": "Jinekolojik antienfektif", "G02": "Diğer jinekolojik", "G03": "Cinsiyet hormonları", "G04": "Üroloji",
         "H03": "Tiroid", "H05": "Kalsiyum dengesi", "D01": "Deri antifungal", "D06": "Deri antibiyotik", "D10": "Akne", "D11": "Diğer deri",
         "P01": "Antiprotozoal", "V03": "Diğer tedavi edici", "V04": "Tanı ajanı", "V08": "Kontrast madde"}

m = pd.read_csv(os.path.join(PAKET, "02_model_drugs_286.csv"), dtype=str, encoding="utf-8-sig")
m["drugbank"] = m["drugbank_id"].fillna(m["drug_name"].map(GECICI))

ids = set("Compound::" + m["drugbank"].dropna())
atc = {}
with open(DRKG, encoding="utf-8") as f:
    for satir in f:
        if "\tDRUGBANK::x-atc::" not in satir:
            continue
        bas, _, son = satir.rstrip("\n").split("\t")
        if bas in ids:
            kod = son.split("::")[1]
            if len(kod) == 7:  # tam kod (ust gruplar ayrica geciyor)
                atc.setdefault(bas.split("::")[1], set()).add(kod)

def ana_kod(kodlar):
    for onek in ("L01", "L02", "L04"):
        for k in sorted(kodlar):
            if k.startswith(onek):
                return k
    return sorted(kodlar)[0]

satirlar = []
for r in m.itertuples():
    kodlar = atc.get(r.drugbank, set()) if isinstance(r.drugbank, str) else set()
    kaynak = "DRKG (DrugBank)"
    if not kodlar and r.drug_name in ELLE:
        kodlar, kaynak = set(ELLE[r.drug_name].split("; ")), "elle (WHO ATC)"
    if not kodlar:
        satirlar.append({"sumgnn_id": r.sumgnn_id, "ilac": r.drug_name, "drugbank_id": r.drugbank or "",
                         "atc_kodlari": "", "ana_sinif": "bilinmiyor", "alt_sinif": "", "kanser_ilaci": "", "atc_kaynagi": ""})
        continue
    k = ana_kod(kodlar)
    satirlar.append({
        "sumgnn_id": r.sumgnn_id, "ilac": r.drug_name, "drugbank_id": r.drugbank or "",
        "atc_kodlari": "; ".join(sorted(kodlar)),
        "ana_sinif": f"{k[0]} - {GRUP1.get(k[0], '')}",
        "alt_sinif": f"{k[:3]} - {GRUP2.get(k[:3], '')}",
        "kanser_ilaci": "kemoterapi (L01)" if k.startswith("L01") else ("hormon tedavisi (L02)" if k.startswith("L02") else "hayır"),
        "atc_kaynagi": kaynak,
    })

out = pd.DataFrame(satirlar).sort_values(["ana_sinif", "alt_sinif", "ilac"])
out.to_csv(CIKTI, index=False, encoding="utf-8-sig")

print(f"Model ilaci: {len(out)}")
print(out["kanser_ilaci"].value_counts().to_string())
print("\nAna siniflar:")
print(out["ana_sinif"].value_counts().to_string())
print("\nEn sik alt siniflar:")
print(out["alt_sinif"].value_counts().head(15).to_string())
print("\nKemoterapi ilaclari:", ", ".join(sorted(out.loc[out["kanser_ilaci"] == "kemoterapi (L01)", "ilac"], key=str.lower)))
print("Hormon tedavisi:", ", ".join(sorted(out.loc[out["kanser_ilaci"] == "hormon tedavisi (L02)", "ilac"], key=str.lower)))
print("\nYazildi:", CIKTI)
