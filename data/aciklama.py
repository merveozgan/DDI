import os, urllib.request
import pandas as pd

KLASOR = r"C:\Users\brhmk\OneDrive\Masaüstü\üniversite\Multidisipliner_proje\DRKG-master\drkg"
ISIM_DOSYASI = os.path.join(KLASOR, "hetionet_isimler.tsv")
ISIM_URL = "https://raw.githubusercontent.com/hetio/hetionet/main/hetnet/tsv/hetionet-v1.0-nodes.tsv"

def oku(ad):
    return pd.read_csv(os.path.join(KLASOR, ad), sep="\t", header=None,
                       names=["bas", "iliski", "son"], dtype=str)

# --- kimlik -> ad tablosu ---
isimler = {}
try:
    if not os.path.exists(ISIM_DOSYASI):
        print("Isim tablosu indiriliyor (bir kere)...")
        urllib.request.urlretrieve(ISIM_URL, ISIM_DOSYASI)
    t = pd.read_csv(ISIM_DOSYASI, sep="\t", dtype=str)
    isimler = dict(zip(t["id"], t["name"]))
    print("Isim tablosu yuklendi:", len(isimler), "kayit")
except Exception as e:
    print("Isim tablosu alinamadi, kimlikler gosterilecek:", e)

def ad(kimlik):
    return isimler.get(kimlik, kimlik)

# --- veriler ---
hte = oku("drkg_hedef_enzim_tasiyici.tsv")
gen = oku("drkg_ilac_gen.tsv")
yolak = oku("drkg_gen_yolak.tsv")
yan = oku("drkg_ilac_yan_etki.tsv")
ddi = oku("drkg_ilac_ilac_etkilesim.tsv")

# yolakta kac gen var (esitlikte kucuk yolak once)
yolak_boyut = yolak.groupby("son").size().to_dict()

def komsu(df, ilac, onek, iliski=None):
    d = df if iliski is None else df[df["iliski"].str.contains("::" + iliski, regex=False)]
    a = d[d["bas"] == ilac]["son"]
    b = d[d["son"] == ilac]["bas"]
    return {x for x in pd.concat([a, b]) if x.startswith(onek)}

def yolaklar(genler):
    d = yolak[yolak["bas"].isin(genler)]
    return {x for x in d["son"] if x.startswith("Pathway::")}

def goster(baslik, kume, a_say, b_say, en_cok=8, sirala=None):
    print(f"\n{baslik}: {len(kume)} ortak (A: {a_say}, B: {b_say})")
    liste = sorted(kume, key=sirala) if sirala else sorted(kume, key=ad)
    for x in liste[:en_cok]:
        print("   ", ad(x), f"[{x}]")
    if len(liste) > en_cok:
        print(f"    ... ve {len(liste) - en_cok} tane daha")

def aciklama(a, b):
    A, B = "Compound::" + a, "Compound::" + b
    print(f"\nIlac A: {ad(A)} ({a}) | Ilac B: {ad(B)} ({b})")

    var = ((ddi["bas"] == A) & (ddi["son"] == B)).any() or ((ddi["bas"] == B) & (ddi["son"] == A)).any()
    print("DRKG (DrugBank) etkilesim kaydi:", "var" if var else "yok")

    # 1) enzim, hedef, tasiyici (en guclu kanit)
    for tur, etiket in [("enzyme", "Ortak enzim"), ("target", "Ortak hedef"), ("carrier", "Ortak tasiyici")]:
        ka = komsu(hte, A, "Gene::", tur)
        kb = komsu(hte, B, "Gene::", tur)
        goster(etiket, ka & kb, len(ka), len(kb))
    hedefler = komsu(hte, A, "Gene::", "target") | komsu(hte, B, "Gene::", "target")
    if any("drugbank:" in x for x in hedefler):
        print("\n  Not: 'Gene::drugbank:BE...' hedefleri DrugBank'in kendi protein kimligi.")
        print("  Entrez gen numarasiyla eslesmedigi icin ayni gen olsa bile ortak gorunmeyebilir.")

    # 2) ortak gen (tum kaynaklar)
    ga = komsu(gen, A, "Gene::") | komsu(hte, A, "Gene::")
    gb = komsu(gen, B, "Gene::") | komsu(hte, B, "Gene::")
    goster("Ortak gen (tum kaynaklar)", ga & gb, len(ga), len(gb), en_cok=10)

    # 3) ortak yolak: en cok ortak gen iceren once
    ya, yb = yolaklar(ga), yolaklar(gb)
    pg = yolak[yolak["bas"].isin(ga & gb)].groupby("son").size().to_dict()
    goster("Ortak yolak (en cok ortak gen iceren once)", ya & yb, len(ya), len(yb),
           en_cok=5, sirala=lambda x: (-pg.get(x, 0), yolak_boyut.get(x, 10**9)))

    # 4) ortak yan etki
    sa, sb = komsu(yan, A, "Side Effect::"), komsu(yan, B, "Side Effect::")
    goster("Ortak yan etki", sa & sb, len(sa), len(sb), en_cok=10)

    print("\nNot: Bunlar olasi biyolojik baglantilardir, kanitlanmis klinik etkilesim degildir.")

aciklama("DB00531", "DB00997")

while True:
    s = input("\nIki DrugBank kimligi (bosluk ile ayir, cikmak icin bos birak): ").split()
    if len(s) != 2:
        break
    aciklama(s[0], s[1])