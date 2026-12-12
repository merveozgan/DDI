"""
Modelde olmayan 76 kemoterapi (ATC L01) ilaci icin K1'e egitim paketi.

Kurallar K1'in nihai paketiyle aynidir (ayni kurallar mevcut grafi birebir, 2.443 ciftin hepsinin
etiketini ayni uretti):
  - Etiket: TWOSIDES'ta cift + yan etki satiri varsa 1, yoksa 0 (K1'in 100 yan etkisi, ayni sira).
  - Cift: en az biri yeni ilac, iki ilac da (model 286 + yeni 76) icinde, en az 1 pozitif etiket.
  - Graf: K1'in izin verdigi 44 iliski; ilac-gen, bu ilaclarin genleri arasinda gen-gen, gen-yolak.
    Ilac-ilac ve ilac-yan etki kenari YOK (veri sizintisi onlemi).
Girdi: yeni_ilac_pubchem.py ciktisi (girdi/pubchem_kontrol_81.csv), twosides_kemo.csv.gz, drkg.tsv, K1 paketi.
Cikti: yeni_ilaclar/
"""
import os, re, csv, random, collections
import pandas as pd

PROJE = os.path.dirname(os.path.abspath(__file__))
K1 = os.path.join(PROJE, "K1_to_K2_Delivery_Final", "K1_to_K2_Delivery_Final")
CIK = os.path.join(PROJE, "yeni_ilaclar"); GIR = os.path.join(CIK, "girdi"); GRAF = os.path.join(CIK, "graf")
os.makedirs(GRAF, exist_ok=True)

# ---- ilaclar
izin = {r["relation_name"]: r["group"] for r in csv.DictReader(open(os.path.join(GIR, "relation_allowlist.csv"), encoding="utf-8-sig"))}
kap = pd.read_csv(os.path.join(GIR, "drug_gene_coverage.csv"), dtype=str, encoding="utf-8-sig")
eski_dugum = set(kap.loc[kap.has_gene_connections == "True", "graph_node"])
m = pd.read_csv(os.path.join(K1, "02_model_drugs_286.csv"), dtype=str, encoding="utf-8-sig")
aday = pd.read_csv(os.path.join(GIR, "pubchem_kontrol_81.csv"), dtype=str)
aday = aday[aday.drugbank_id.notna()]
aday_dugum = set("Compound::" + aday.drugbank_id)

ilac_gen, gen_gen_ham, gen_yol_ham = set(), [], []
with open(os.path.join(PROJE, "DRKG-master", "drkg", "drkg.tsv"), encoding="utf-8") as f:
    for l in f:
        h, r, t = l.rstrip("\n").split("\t"); g = izin.get(r)
        if g == "DRUG_GENE":
            if {h, t} & (eski_dugum | aday_dugum): ilac_gen.add((h, r, t))
        elif g == "GENE_GENE" and h != t: gen_gen_ham.append((h, r, t))
        elif g == "GENE_PATHWAY": gen_yol_ham.append((h, r, t))
gen_say = collections.defaultdict(set); kenar_say = collections.Counter()
for h, r, t in ilac_gen:
    d, g = (h, t) if h.startswith("Compound::") else (t, h)
    gen_say[d].add(g); kenar_say[d] += 1
# Ceritinib: model ilaclariyla etiketli TWOSIDES cifti yok, alinmadi
yeni = aday[aday.drugbank_id.map(lambda d: "Compound::" + d in gen_say) & (aday.ilac != "ceritinib")].copy()
assert len(yeni) == 76 and yeni.drugbank_id.is_unique and not set(yeni.drugbank_id) & set(m.drugbank_id.dropna())
assert yeni.smiles_pubchem.notna().all()

# ---- graf
dugum = eski_dugum | set("Compound::" + yeni.drugbank_id)
ig = {e for e in ilac_gen if (e[0] in dugum or e[2] in dugum)}
tohum = {x for h, _, t in ig for x in (h, t) if x.startswith("Gene::")}
gg = {e for e in gen_gen_ham if e[0] in tohum and e[2] in tohum}
gy = {e for e in gen_yol_ham if e[0] in tohum}
for ad, e in (("drug_gene_edges.tsv", ig), ("gene_gene_edges.tsv", gg), ("gene_pathway_edges.tsv", gy)):
    assert not any(h.startswith("Compound::") and t.startswith("Compound::") for h, _, t in e)
    with open(os.path.join(GRAF, ad), "w", encoding="utf-8", newline="\n") as f:
        f.write("head\trelation\ttail\n"); f.writelines("\t".join(x) + "\n" for x in sorted(e))
with open(os.path.join(GRAF, "seed_genes.txt"), "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(sorted(tohum)) + "\n")

# ---- ciftler ve etiketler
lab = open(os.path.join(GIR, "meddra_etiket_sirasi.txt")).read().split(); assert len(lab) == 100; ls = set(lab)
kim = {}  # rxnorm -> (anahtar, ad, drugbank, sumgnn, yeni_mi)
for r in m.itertuples():
    for x in re.split(r"[|;]", str(r.rxnorm_ids)):
        kim[x.strip()] = (f"S{r.sumgnn_id}", r.drug_name, r.drugbank_id if isinstance(r.drugbank_id, str) else "", r.sumgnn_id, False)
for r in yeni.itertuples(): kim[r.rxnorm_id] = (f"Y{r.rxnorm_id}", r.ilac, r.drugbank_id, "", True)
poz = collections.defaultdict(set); rxn = {}
for c in pd.read_csv(os.path.join(PROJE, "twosides_kemo.csv.gz"), dtype=str, chunksize=500000,
                     usecols=["drug_1_rxnorn_id", "drug_2_rxnorm_id", "condition_meddra_id"]):
    c = c[c.condition_meddra_id.isin(ls) & c.drug_1_rxnorn_id.isin(kim) & c.drug_2_rxnorm_id.isin(kim)]
    for a, b, s in zip(c.drug_1_rxnorn_id, c.drug_2_rxnorm_id, c.condition_meddra_id):
        A, B = kim[a], kim[b]
        if A[0] == B[0] or not (A[4] or B[4]): continue
        if (B[4], B[0]) > (A[4], A[0]): a, b, A, B = b, a, B, A   # ilac_1 = yeni ilac
        poz[(A[0], B[0])].add(s); rxn[(A[0], B[0])] = (a, b)
anahtar = sorted(poz); sira = anahtar[:]; random.Random(42).shuffle(sira)
n = len(sira); bol = {k: ("train" if i < .70 * n else "validation" if i < .85 * n else "test") for i, k in enumerate(sira)}
cs, es = [], []
for k in anahtar:
    a, b = rxn[k]; A, B = kim[a], kim[b]; pid = f"{a}_{b}"
    cs.append({"cift_id": pid, "onerilen_bolum": bol[k], "ilac_1": A[1], "ilac_2": B[1], "ilac_1_rxnorm": a, "ilac_2_rxnorm": b,
               "ilac_1_drugbank": A[2], "ilac_2_drugbank": B[2], "ilac_2_sumgnn_id": B[3], "ikisi_de_yeni": A[4] and B[4], "pozitif_etiket": len(poz[k])})
    es.append([pid, bol[k]] + [int(x in poz[k]) for x in lab])
C = pd.DataFrame(cs); assert C.cift_id.is_unique
C.to_csv(os.path.join(CIK, "02_yeni_ciftler.csv"), index=False, encoding="utf-8-sig")
pd.DataFrame(es, columns=["cift_id", "onerilen_bolum"] + lab).to_csv(os.path.join(CIK, "03_yeni_cift_etiketleri.csv"), index=False, encoding="utf-8-sig")
sayi = pd.concat([C.ilac_1_rxnorm, C.ilac_2_rxnorm]).value_counts()

yeni["smiles"] = yeni.smiles_pubchem
yeni["yapi_notu"] = yeni.ilac.str.lower().map(lambda a: "platin bilesigi: parmak izi ayrica kontrol edilmeli" if "platin" in a else "")
yeni["gen_sayisi"] = [len(gen_say["Compound::" + d]) for d in yeni.drugbank_id]
yeni["ilac_gen_kenari"] = [kenar_say["Compound::" + d] for d in yeni.drugbank_id]
yeni["yeni_cift_sayisi"] = yeni.rxnorm_id.map(sayi).fillna(0).astype(int)
yeni["pubchem_cid"] = yeni.pubchem_cid.astype(float).astype(int)
yeni = yeni.sort_values("yeni_cift_sayisi", ascending=False)
yeni[["ilac", "drugbank_id", "rxnorm_id", "pubchem_cid", "smiles", "inchikey", "formul", "gen_sayisi", "ilac_gen_kenari", "yeni_cift_sayisi", "eslesme_kaynagi", "yapi_notu"]].to_csv(
    os.path.join(CIK, "01_yeni_ilaclar_76.csv"), index=False, encoding="utf-8-sig")

print("yeni ilac", len(yeni), "| yeni cift", len(C), dict(C.onerilen_bolum.value_counts()), "| ikisi de yeni", int(C.ikisi_de_yeni.sum()))
print("pozitif etiket min/medyan/max", C.pozitif_etiket.min(), C.pozitif_etiket.median(), C.pozitif_etiket.max())
print("graf: ilac-gen", len(ig), "gen-gen", len(gg), "gen-yolak", len(gy), "toplam", len(ig) + len(gg) + len(gy), "gen", len(tohum))
print("cifti olmayan:", list(yeni.ilac[yeni.yeni_cift_sayisi == 0])); print("az genli (<5):", list(yeni.ilac[yeni.gen_sayisi < 5]))
print("DrugBank kimligi eksik cift:", int(((C.ilac_1_drugbank == "") | (C.ilac_2_drugbank == "")).sum()))
