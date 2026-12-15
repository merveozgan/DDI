"""
Ortak enzim yollarina yon bilgisi eklenebilir mi? (kapsam analizi)

Soru: "Ilac A -> CYP3A4'u baskilar -> Ilac B kanda artabilir" gibi yonlu bir aciklama
2.443 model ciftinin kacinda DRKG'den uretilebilir?

Ilac-enzim rolleri (DRKG iliski turlerinden):
  baskilayici : GNBR::N (inhibits), GNBR::E- (decreases expression), DGIDB::INHIBITOR
  indukleyici : GNBR::E+ (increases expression), GNBR::A+ (activation), DGIDB::ACTIVATOR,
                DGIDB::POSITIVE ALLOSTERIC MODULATOR
  yikilir     : GNBR::K (metabolism, pharmacokinetics)
  (DRUGBANK::enzyme yalnizca "iliskili" der, rol vermez)

Yonlu ciftler:
  - Guclu: A baskilayici/indukleyici, B ayni enzimde "yikilir" (GNBR::K)
  - Genis: A baskilayici/indukleyici, B ayni enzimle DrugBank'ta iliskili (rolu bilinmiyor)
Not: GNBR makalelerden otomatik cikarilmis bilgidir; ayni ilac hem baskilayici hem
indukleyici gorunebilir (celiskili) -> bu durum ayrica sayilir ve yon verilmez.

Girdi : aciklama_283/ilac_komsu_283.csv (ortak enzimler), aciklama_283/cift_aciklama_2443.csv,
        DRKG-master/drkg/drkg.tsv
Cikti : aciklama_283/yon_analizi.csv (cift basina yonlu enzim cumleleri) ve ekranda ozet
"""
import os
import pandas as pd

PROJE = r"C:\Users\brhmk\OneDrive\Masaüstü\üniversite\Multidisipliner_proje"
DRKG = os.path.join(PROJE, "DRKG-master", "drkg", "drkg.tsv")
KLASOR = os.path.join(PROJE, "aciklama_283")

BASKI = {"GNBR::N::Compound:Gene", "GNBR::E-::Compound:Gene", "DGIDB::INHIBITOR::Gene:Compound"}
INDUK = {"GNBR::E+::Compound:Gene", "GNBR::A+::Compound:Gene", "DGIDB::ACTIVATOR::Gene:Compound",
         "DGIDB::POSITIVE ALLOSTERIC MODULATOR::Gene:Compound"}
YIKIM = {"GNBR::K::Compound:Gene"}
ILGILI = BASKI | INDUK | YIKIM

komsu = pd.read_csv(os.path.join(KLASOR, "ilac_komsu_283.csv"), dtype=str, encoding="utf-8-sig")
enz = komsu[komsu["tur"] == "enzim"]
enzimler = enz.groupby("drugbank_id")["komsu_id"].apply(set).to_dict()      # ilac -> {Gene::..}
enz_ad = dict(zip(enz["komsu_id"], enz["komsu_adi"]))
ilac_ad = dict(zip(komsu["drugbank_id"], komsu["ilac_adi"]))

ilaclar = {"Compound::" + d for d in enzimler}
tum_enzim = set(enz["komsu_id"])

# ilac -> enzim -> roller
rol = {}
with open(DRKG, encoding="utf-8") as f:
    for satir in f:
        bas, il, son = satir.rstrip("\n").split("\t")
        if il not in ILGILI:
            continue
        ilac, gen = (bas, son) if bas.startswith("Compound::") else (son, bas)
        if ilac not in ilaclar or gen not in tum_enzim:
            continue
        r = "baskilar" if il in BASKI else ("indukler" if il in INDUK else "yikilir")
        rol.setdefault(ilac.split("::")[1], {}).setdefault(gen, set()).add(r)

def etki(a, b, e):
    """A'nin e enzimi uzerindeki yonlu rolu ve B'nin o enzimdeki durumu -> cumle ve guc."""
    ra = rol.get(a, {}).get(e, set())
    yon = ra & {"baskilar", "indukler"}
    if len(yon) != 1:
        return None, ("celiskili" if len(yon) == 2 else None)
    yon = yon.pop()
    rb = rol.get(b, {}).get(e, set())
    if rb & {"baskilar", "indukler"}:
        return None, None  # B de ayni enzimi etkiliyor, yikilan ilac belli degil
    guc = "guclu" if "yikilir" in rb else "genis"
    sonuc = "kanda artabilir (etki/toksisite artisi)" if yon == "baskilar" else "kanda azalabilir (etki azalmasi)"
    cumle = f"{ilac_ad[a]} -> {enz_ad[e]}'u {'baskilar' if yon == 'baskilar' else 'indukler'} -> {ilac_ad[b]} {sonuc}"
    return (cumle, guc, yon), None

cift = pd.read_csv(os.path.join(KLASOR, "cift_aciklama_2443.csv"), dtype=str)
satirlar = []
for r in cift.itertuples():
    a, b = r.drug_1_drugbank_id, r.drug_2_drugbank_id
    ortak = enzimler.get(a, set()) & enzimler.get(b, set()) if isinstance(a, str) and isinstance(b, str) else set()
    cumleler, celiskili = [], 0
    for e in sorted(ortak, key=lambda x: enz_ad[x]):
        for x, y in ((a, b), (b, a)):
            s, not_ = etki(x, y, e)
            if s:
                cumleler.append(s)
            if not_ == "celiskili":
                celiskili += 1
    en = "guclu" if any(c[1] == "guclu" for c in cumleler) else ("genis" if cumleler else "")
    satirlar.append({
        "pair_id": r.pair_id, "split": r.split, "ilac_1": r.drug_1_name, "ilac_2": r.drug_2_name,
        "ortak_enzim_sayisi": len(ortak), "yonlu_kanit": en, "yonlu_cumle_sayisi": len(cumleler),
        "celiskili_rol": celiskili,
        "yonlu_aciklama": " | ".join(c[0] for c in sorted(cumleler, key=lambda c: c[1] != "guclu")[:3]),
    })

out = pd.DataFrame(satirlar)
out.to_csv(os.path.join(KLASOR, "yon_analizi.csv"), index=False, encoding="utf-8-sig")

n = len(out); oe = (out["ortak_enzim_sayisi"] > 0).sum()
g = (out["yonlu_kanit"] == "guclu").sum(); gn = (out["yonlu_kanit"] != "").sum()
print(f"Cift: {n} | ortak enzimli: {oe} ({oe/n:.1%})")
print(f"Yonlu aciklama uretilebilen: {gn} ({gn/n:.1%}; ortak enzimlilerin {gn/oe:.1%}'i)")
print(f"  guclu (B'nin o enzimle yikildigi da yazili): {g} ({g/n:.1%})")
print(f"  test ciftlerinde yonlu: {(out[out.split=='test'].yonlu_kanit != '').sum()} / {(out.split=='test').sum()}")
print(f"Celiskili rol (ayni ilac hem baskilar hem indukler) iceren cift: {(out.celiskili_rol > 0).sum()}")
print(f"Rolu bilinen ilac: {len(rol)} / {len(enzimler)} (enzimli ilac)")
print("\nOrnekler:")
for pid in ["141_215", "17_282"]:
    x = out[out.pair_id == pid].iloc[0]; print(" ", x.ilac_1, "+", x.ilac_2, "->", x.yonlu_aciklama or "(yon yok)")
print(out[out.yonlu_kanit == "guclu"].head(5)[["ilac_1", "ilac_2", "yonlu_aciklama"]].to_string(index=False))
