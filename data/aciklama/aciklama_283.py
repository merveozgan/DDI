"""
Modeldeki 283 DrugBank ilaci ve 2.443 cift icin DRKG aciklama tablolari.

Girdi:  DRKG-master/drkg/drkg.tsv (tam graf), hetionet_isimler.tsv,
        K1_to_K2_Delivery_Final/.../01_drug_mapping.csv, 03_drugbank_ids_283.csv, 04_model_pairs_2443.csv
Cikti (aciklama_283/ klasoru):
  ilac_komsu_283.csv       her ilacin komsulari (uzun bicim: ilac, tur, komsu)
  cift_aciklama_2443.csv   her cift icin tek satir ozet (listeler ; ile, ilk N tane)
  cift_aciklama_2443.json  ayni bilgi, API icin (pair_id -> aciklama)
  kapsam_raporu.txt        kac ciftte hangi kanit bulundu

Not: Aciklamalar sonradan eklenen iliskilendirmedir; modelin gerekcesi
veya klinik nedensellik degildir.
"""
import os, json
from collections import Counter, defaultdict
import pandas as pd

PROJE = r"C:\Users\brhmk\OneDrive\Masaüstü\üniversite\Multidisipliner_proje"
DRKG = os.path.join(PROJE, "DRKG-master", "drkg")
PAKET = os.path.join(PROJE, "K1_to_K2_Delivery_Final", "K1_to_K2_Delivery_Final")
CIKTI = os.path.join(PROJE, "aciklama_283")
os.makedirs(CIKTI, exist_ok=True)

# Listelerde en fazla kac oge gosterilsin (sayilar her zaman tam)
N_CSV = {"enzim": 10, "hedef": 10, "tasiyici": 10, "gen": 10, "yolak": 5, "yan_etki": 10}
N_JSON = {"enzim": 50, "hedef": 50, "tasiyici": 50, "gen": 50, "yolak": 20, "yan_etki": 50}

# ---------------- 1) Girdiler ----------------
print("drkg.tsv okunuyor (biraz surer)...")
g = pd.read_csv(os.path.join(DRKG, "drkg.tsv"), sep="\t", header=None,
                names=["bas", "iliski", "son"], dtype=str)
print(f"  {len(g):,} satir")

isim_t = pd.read_csv(os.path.join(DRKG, "hetionet_isimler.tsv"), sep="\t", dtype=str)
isimler = dict(zip(isim_t["id"], isim_t["name"]))

eslesme = pd.read_csv(os.path.join(PAKET, "01_drug_mapping.csv"), dtype=str, encoding="utf-8-sig")
for _, r in eslesme.dropna(subset=["drugbank_id"]).iterrows():
    isimler.setdefault("Compound::" + r["drugbank_id"], r["drug_name"])  # Hetionet'te yoksa Arzu'nun adi

# DrugBank'in kendi hedef kimlikleri (Gene::drugbank:BE...) Hetionet'te adsiz.
# BE0004796 = DNA: bu hedefi kullanan ilaclar sisplatin, siklofosfamid, karmustin, dornaz alfa (DRKG'de kontrol edildi).
isimler["Gene::drugbank:BE0004796"] = "DNA"

def ad(k):
    return isimler.get(k, k.split("::", 1)[-1])

ilaclar = pd.read_csv(os.path.join(PAKET, "03_drugbank_ids_283.csv"), dtype=str,
                      encoding="utf-8-sig")["drugbank_id"].str.strip()

# Arzu'nun paketinde DrugBank kimligi eksik ilaclar icin GECICI esleme (Arzu onaylamadi).
# Kanit: ayni RxNorm, K2 eslemesinde (ilac_eslesme_final.csv, RxNav) bu DrugBank'a bagli; Hetionet adi ayni.
# Medroxyprogesterone ve Megestrol bilerek yok (asetat sorusu Arzu'da).
GECICI = {"11202": ("DB00541", "Vincristine"), "18330": ("DB01169", "Arsenic trioxide")}

ilac_dugum = {"Compound::" + d for d in ilaclar} | {"Compound::" + db for db, _ in GECICI.values()}
print(f"Model ilaci (DrugBank): {len(ilac_dugum)} (gecici esleme: {len(GECICI)})")

ciftler = pd.read_csv(os.path.join(PAKET, "04_model_pairs_2443.csv"), dtype=str, encoding="utf-8-sig")
ciftler["eslesme_notu"] = ""
for i in ("1", "2"):
    for rx, (db, isim) in GECICI.items():
        m = (ciftler[f"drug_{i}_rxnorm_id"] == rx) & ciftler[f"drug_{i}_drugbank_id"].isna()
        ciftler.loc[m, f"drug_{i}_drugbank_id"] = db
        ciftler.loc[m, "eslesme_notu"] += f"gecici esleme: {isim} -> {db}; "
ciftler["eslesme_notu"] = ciftler["eslesme_notu"].str.rstrip("; ")
print(f"Model cifti: {len(ciftler)} (gecici esleme kullanan: {(ciftler['eslesme_notu'] != '').sum()})")

# ---------------- 2) Komsu tablolari ----------------
tur_bas = g["bas"].str.split("::", n=1).str[0]
tur_son = g["son"].str.split("::", n=1).str[0]

# ilac-gen (yon her iki taraf olabilir: DGIDB Gene -> Compound)
m1 = g["bas"].isin(ilac_dugum) & (tur_son == "Gene")
m2 = g["son"].isin(ilac_dugum) & (tur_bas == "Gene")
ig = pd.concat([
    g.loc[m1, ["bas", "iliski", "son"]].rename(columns={"bas": "ilac", "son": "komsu"}),
    g.loc[m2, ["son", "iliski", "bas"]].rename(columns={"son": "ilac", "bas": "komsu"}),
])

def drugbank_tur(iliski):
    for t, etiket in [("::enzyme::", "enzim"), ("::target::", "hedef"), ("::carrier::", "tasiyici")]:
        if t in iliski and iliski.startswith("DRUGBANK"):
            return etiket
    return None

ig["dbtur"] = ig["iliski"].map(drugbank_tur)

# ilac-yan etki (Hetionet CcSE)
my = g["bas"].isin(ilac_dugum) & (tur_son == "Side Effect")
iy = g.loc[my, ["bas", "iliski", "son"]].rename(columns={"bas": "ilac", "son": "komsu"})

# gen-yolak (Hetionet GpPW)
gy = g[g["iliski"].str.contains("::GpPW::", regex=False)]
gen_yolak = gy.groupby("bas")["son"].apply(set).to_dict()

# ilac-ilac etkilesim kaydi (DrugBank)
mdd = g["iliski"].str.startswith("DRUGBANK::ddi-interactor-in") & \
      (g["bas"].isin(ilac_dugum) | g["son"].isin(ilac_dugum))
ddi = {frozenset(x) for x in zip(g.loc[mdd, "bas"], g.loc[mdd, "son"])}

drkg_ilaclar = set(g["bas"]) | set(g["son"])
del g, tur_bas, tur_son

# ilac basina kumeler
bilgi = {}
for d in sorted(ilac_dugum):
    s = ig[ig["ilac"] == d]
    genler = set(s["komsu"])
    yolaklar = set()
    for x in genler:
        yolaklar |= gen_yolak.get(x, set())
    bilgi[d] = {
        "enzim": set(s.loc[s["dbtur"] == "enzim", "komsu"]),
        "hedef": set(s.loc[s["dbtur"] == "hedef", "komsu"]),
        "tasiyici": set(s.loc[s["dbtur"] == "tasiyici", "komsu"]),
        "gen": genler,
        "yolak": yolaklar,
        "yan_etki": set(iy.loc[iy["ilac"] == d, "komsu"]),
    }

# uzun bicim komsu tablosu
satir = []
for d, b in bilgi.items():
    for tur, kume in b.items():
        for k in sorted(kume):
            satir.append((d.split("::")[1], ad(d), tur, k, ad(k)))
komsu = pd.DataFrame(satir, columns=["drugbank_id", "ilac_adi", "tur", "komsu_id", "komsu_adi"])
komsu.to_csv(os.path.join(CIKTI, "ilac_komsu_283.csv"), index=False, encoding="utf-8-sig")
print(f"ilac_komsu_283.csv: {len(komsu):,} satir")

# ---------------- 3) Cift aciklamalari ----------------
def sirali(kume, tur, ortak_gen=None):
    if tur == "yolak":  # en cok ortak gen iceren yolak once, esitlikte kucuk yolak
        say = Counter(y for x in ortak_gen for y in gen_yolak.get(x, ()))
        boyut = yolak_boyut
        return sorted(kume, key=lambda y: (-say.get(y, 0), boyut.get(y, 10**9), ad(y)))
    return sorted(kume, key=ad)

yolak_boyut = Counter(y for ys in gen_yolak.values() for y in ys)

KANIT = [("enzim", "ortak enzim"), ("hedef", "ortak hedef"), ("tasiyici", "ortak tasiyici"),
         ("gen", "ortak gen"), ("yolak", "ortak yolak"), ("yan_etki", "ortak yan etki")]

csv_satir, json_cikti = [], {}
for _, r in ciftler.iterrows():
    a, b = r["drug_1_drugbank_id"], r["drug_2_drugbank_id"]
    temel = {
        "pair_id": r["pair_id"], "split": r["split"],
        "drug_1_drugbank_id": a if isinstance(a, str) else "",
        "drug_2_drugbank_id": b if isinstance(b, str) else "",
        "drug_1_name": r["drug_1_name"], "drug_2_name": r["drug_2_name"],
        "eslesme_notu": r["eslesme_notu"],
    }
    A = "Compound::" + a if isinstance(a, str) else None
    B = "Compound::" + b if isinstance(b, str) else None
    if A is None or B is None:
        durum = "drugbank_kimligi_eksik"
    elif A not in drkg_ilaclar or B not in drkg_ilaclar:
        durum = "ilac_drkg_de_yok"
    else:
        durum = "tamam"
    temel["aciklama_durumu"] = durum

    ortak = {t: set() for t, _ in KANIT}
    if durum == "tamam":
        for t, _ in KANIT:
            ortak[t] = bilgi[A][t] & bilgi[B][t]
    listeler = {t: sirali(ortak[t], t, ortak["gen"]) for t, _ in KANIT}

    # en guclu kanit: enzim/hedef/tasiyici > gen > yolak > yan etki
    en_guclu = next((etiket for t, etiket in KANIT if ortak[t]), "yok")
    if durum != "tamam":
        en_guclu = "hesaplanamadi"
    ddi_var = durum == "tamam" and frozenset([A, B]) in ddi

    s = dict(temel, en_guclu_kanit=en_guclu,
             drkg_drugbank_etkilesim_kaydi="var" if ddi_var else ("yok" if durum == "tamam" else ""))
    for t, _ in KANIT:
        s[f"ortak_{t}_sayisi"] = len(ortak[t])
        s[f"ortak_{t}"] = "; ".join(ad(x) for x in listeler[t][:N_CSV[t]])
    csv_satir.append(s)

    json_cikti[r["pair_id"]] = dict(
        temel, en_guclu_kanit=en_guclu,
        drkg_drugbank_etkilesim_kaydi=ddi_var if durum == "tamam" else None,
        ortak={t: {"sayi": len(ortak[t]),
                   "liste": [{"id": x, "ad": ad(x)} for x in listeler[t][:N_JSON[t]]]}
               for t, _ in KANIT},
        not_="Olasi biyolojik baglanti (DRKG, sonradan iliskilendirme); "
             "modelin gerekcesi veya kanitlanmis klinik etkilesim degildir.",
    )

out = pd.DataFrame(csv_satir)
out.to_csv(os.path.join(CIKTI, "cift_aciklama_2443.csv"), index=False, encoding="utf-8-sig")
with open(os.path.join(CIKTI, "cift_aciklama_2443.json"), "w", encoding="utf-8") as f:
    json.dump(json_cikti, f, ensure_ascii=False, indent=1)
print(f"cift_aciklama_2443.csv / .json: {len(out)} cift")

# ---------------- 3b) API_SPEC.md bicimi (explanation = yol listesi) ----------------
# Her cift icin en fazla EN_COK_YOL yol, oncelik sirasi:
#   ilac -> enzim/hedef/tasiyici -> ilac   (DrugBank, en guclu)
#   ilac -> gen -> ilac                    (diger kaynaklar)
#   ilac -> gen -> yolak <- gen <- ilac    (en zayif)
# Yan etki ortakligi mekanizma olmadigi icin yol olarak verilmez.
EN_COK_YOL = 5
EN_COK = {"drugbank": 3, "gen": 2, "yolak": 2}

def kisa_iliski(iliski):           # "DRUGBANK::enzyme::Compound:Gene" -> "DRUGBANK::enzyme"
    return "::".join(iliski.split("::")[:2])

def iliski_onceligi(i):
    for n, onek in enumerate(["DRUGBANK::", "Hetionet::CbG", "DGIDB::", "Hetionet::", "INTACT::", "GNBR::", "bioarx::"]):
        if i.startswith(onek):
            return n
    return 99

# (ilac, gen) -> en oncelikli iliski adi ve kac farkli kaynakta gectigi
kenar = ig.assign(k=ig["iliski"].map(kisa_iliski)).groupby(["ilac", "komsu"])["k"].apply(list).to_dict()
def en_iyi_iliski(ilac, gen):
    return sorted(set(kenar[(ilac, gen)]), key=lambda i: (iliski_onceligi(i), i))[0]

yolak_genler = defaultdict(set)
for x, ys in gen_yolak.items():
    for y in ys:
        yolak_genler[y].add(x)

def dugum(kimlik, tur):
    kisa = kimlik.split("::", 1)[1] if tur == "drug" else kimlik
    return {"id": kisa, "type": tur, "name": ad(kimlik)}

def yollar(A, B):
    sonuc = []
    # 1) DrugBank enzim / hedef / tasiyici
    db = []
    for t, tur in [("enzim", "enzyme"), ("hedef", "target"), ("tasiyici", "carrier")]:
        for x in sorted(bilgi[A][t] & bilgi[B][t], key=ad):
            db.append({"path": [dugum(A, "drug"), dugum(x, tur), dugum(B, "drug")],
                       "relations": [f"DRUGBANK::{tur}", f"DRUGBANK::{tur}"],
                       "source": "DRKG (DrugBank)", "evidence": f"shared_{tur}"})
    sonuc += db[:EN_COK["drugbank"]]
    # 2) diger ortak genler: daha cok kaynakta gecen ve guclu iliskili olan once
    zaten = {p["path"][1]["id"] for p in sonuc}
    genler = [x for x in bilgi[A]["gen"] & bilgi[B]["gen"] if x not in zaten]
    genler.sort(key=lambda x: (iliski_onceligi(en_iyi_iliski(A, x)) + iliski_onceligi(en_iyi_iliski(B, x)),
                               -len(set(kenar[(A, x)])) - len(set(kenar[(B, x)])), ad(x)))
    for x in genler[:EN_COK["gen"]]:
        ra, rb = en_iyi_iliski(A, x), en_iyi_iliski(B, x)
        sonuc.append({"path": [dugum(A, "drug"), dugum(x, "gene"), dugum(B, "drug")],
                      "relations": [ra, rb], "source": "DRKG", "evidence": "shared_gene"})
    # 3) ortak yolak: yalnizca enzim/hedef/gen yolu yoksa (zayif kanit, gurultu yapmasin); kucuk yolak once
    if not sonuc:
        for y in sorted(bilgi[A]["yolak"] & bilgi[B]["yolak"], key=lambda y: (yolak_boyut.get(y, 10**9), ad(y)))[:EN_COK["yolak"]]:
            ga = sorted(bilgi[A]["gen"] & yolak_genler[y], key=ad)
            gb = sorted(bilgi[B]["gen"] & yolak_genler[y], key=ad)
            ga_, gb_ = ga[0], next((x for x in gb if x != ga[0]), gb[0])
            sonuc.append({"path": [dugum(A, "drug"), dugum(ga_, "gene"), dugum(y, "pathway"),
                                   dugum(gb_, "gene"), dugum(B, "drug")],
                          "relations": [en_iyi_iliski(A, ga_), "Hetionet::GpPW", "Hetionet::GpPW", en_iyi_iliski(B, gb_)],
                          "source": "DRKG (Hetionet)", "evidence": "shared_pathway"})
    return sonuc[:EN_COK_YOL]

api = {}
for _, r in ciftler.iterrows():
    a, b = r["drug_1_drugbank_id"], r["drug_2_drugbank_id"]
    durum = json_cikti[r["pair_id"]]["aciklama_durumu"]
    if durum != "drugbank_kimligi_eksik":
        a, b = sorted([a, b])     # anahtar ve yol yonu ayni sirada olsun
    ex =yollar("Compound::" + a, "Compound::" + b) if durum == "tamam" else []
    anahtar = "|".join(sorted([a, b])) if durum != "drugbank_kimligi_eksik" else "pair_id:" + r["pair_id"]
    api[anahtar] = {
        "pair_id": r["pair_id"],
        "drug_a": a if isinstance(a, str) else None, "drug_b": b if isinstance(b, str) else None,
        "explanation": ex,
        "explanation_status": "found" if ex else "not_found",
        "explanation_note": "; ".join(x for x in [
            r["eslesme_notu"],
            {"drugbank_kimligi_eksik": "DrugBank ID eksik", "ilac_drkg_de_yok": "Ilac DRKG'de yok"}.get(durum, ""),
            "Ortak enzim/hedef/gen/yolak yok" if durum == "tamam" and not ex else "",
        ] if x),
    }
api_dosya = {
    "graph_version": "drkg-2020-model285-v1",
    "model_version": "CancerDDI_Clean_20_epoch_dropout_fixed",
    "note": "Aciklamalar DRKG uzerinden bulunan olasi biyolojik baglantilardir (sonradan iliskilendirme). "
            "Modelin gerekcesi veya kanitlanmis klinik etkilesim degildir.",
    "key_format": "Kucuk DrugBank ID once, '|' ile: 'DB00440|DB00541'. Yol drug_a'dan drug_b'ye yazilidir; "
                  "istekteki sira farkliysa path ve relations ters cevrilmelidir.",
    "max_paths_per_pair": EN_COK_YOL,
    "pairs": api,
}
with open(os.path.join(CIKTI, "cift_aciklama_api.json"), "w", encoding="utf-8") as f:
    json.dump(api_dosya, f, ensure_ascii=False, indent=1)
print(f"cift_aciklama_api.json: {len(api)} cift, "
      f"found: {sum(v['explanation_status'] == 'found' for v in api.values())}")

# ---------------- 4) Kapsam raporu ----------------
ok = out[out["aciklama_durumu"] == "tamam"]
yuzde = lambda n, t: f"{n} / {t} ({100 * n / t:.1f}%)" if t else f"{n} / 0"
eh = (ok["ortak_enzim_sayisi"] > 0) | (ok["ortak_hedef_sayisi"] > 0)
eht = eh | (ok["ortak_tasiyici_sayisi"] > 0)
drkg_de_olmayan = sorted(d for d in ilac_dugum if d not in drkg_ilaclar)
bos_ilac = sorted(d for d in ilac_dugum if d in drkg_ilaclar and not bilgi[d]["gen"] and not bilgi[d]["yan_etki"])

r = []
r.append("DRKG ACIKLAMA KAPSAM RAPORU (model: CancerDDI_Clean_20_epoch_dropout_fixed)")
r.append("=" * 70)
r.append(f"Model ilaci (DrugBank kimlikli): {len(ilac_dugum)} "
         f"(Arzu'nun 283'u + gecici esleme: {', '.join(f'{n} {d}' for d, n in GECICI.values())})")
r.append(f"  Gecici esleme kullanan cift: {(out['eslesme_notu'] != '').sum()}")
r.append(f"  DRKG'de hic gecmeyen: {len(drkg_de_olmayan)}  {', '.join(x.split('::')[1] + ' ' + ad(x) for x in drkg_de_olmayan)}")
r.append(f"  DRKG'de var ama gen ve yan etki baglantisi yok: {len(bos_ilac)}  {', '.join(x.split('::')[1] + ' ' + ad(x) for x in bos_ilac)}")
for t, etiket in KANIT:
    n = sum(1 for d in ilac_dugum if bilgi[d][t])
    r.append(f"  En az bir {etiket[6:]} baglantisi olan ilac: {yuzde(n, len(ilac_dugum))}")
r.append("")
r.append(f"Cift: {len(out)}")
for k, v in out["aciklama_durumu"].value_counts().items():
    r.append(f"  {k}: {v}")
r.append("")
r.append(f"Aciklanabilir ciftlerde ({len(ok)}):")
r.append(f"  En az bir ortak enzim veya hedef:           {yuzde(int(eh.sum()), len(ok))}")
r.append(f"  En az bir ortak enzim, hedef veya tasiyici: {yuzde(int(eht.sum()), len(ok))}")
for t, etiket in KANIT:
    r.append(f"  En az bir {etiket:15s}: {yuzde(int((ok[f'ortak_{t}_sayisi'] > 0).sum()), len(ok))}")
r.append(f"  DRKG'de DrugBank etkilesim kaydi var:       {yuzde(int((ok['drkg_drugbank_etkilesim_kaydi'] == 'var').sum()), len(ok))}")
r.append("")
r.append("En guclu kanit dagilimi (tum ciftler):")
for k, v in out["en_guclu_kanit"].value_counts().items():
    r.append(f"  {k:15s} {v}")
r.append("")
r.append("Split bazinda (en az bir ortak enzim/hedef / aciklanabilir cift):")
for sp in ["train", "validation", "test"]:
    o = ok[ok["split"] == sp]
    e = (o["ortak_enzim_sayisi"] > 0) | (o["ortak_hedef_sayisi"] > 0)
    r.append(f"  {sp:10s} {yuzde(int(e.sum()), len(o))}   (toplam cift: {(out['split'] == sp).sum()})")
r.append("")
r.append("En sik ortak enzimler (cift sayisi):")
say = Counter(x.strip() for v in ok["ortak_enzim"] for x in v.split(";") if x.strip())
for k, v in say.most_common(10):
    r.append(f"  {k:12s} {v}")
r.append("")
r.append("Notlar:")
r.append("- Yolaklar ilacin tum genleri uzerinden gelir (Hetionet GpPW); cok genis olabilir, zayif kanittir.")
r.append("- CYP3A4 gibi cok ilacin ortak enzimi tek basina zayif kanittir.")
r.append("- DRKG yan etkileri UMLS kodlu (SIDER); modelin MedDRA etiketleriyle dogrudan eslesmez.")
r.append("- Aciklamalar sonradan iliskilendirmedir; modelin gerekcesi veya klinik nedensellik degildir.")
r.append("- DrugBank etkilesim kaydi sadece bilgi amaclidir; model egitiminde kullanilmadi.")
rapor = "\n".join(r)
with open(os.path.join(CIKTI, "kapsam_raporu.txt"), "w", encoding="utf-8") as f:
    f.write(rapor + "\n")
print()
print(rapor)
