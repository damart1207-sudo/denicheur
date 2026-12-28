"""Consommables vendus toute l'annee sur Amazon.fr (jetons deja payes). Lecture seule."""
import os, sys, time, datetime, statistics as st
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from denicheur import keepa
B=datetime.datetime(2011,1,1);NOW=datetime.datetime.utcnow()
MO=[]
y,m=NOW.year,NOW.month
for _ in range(12): MO.insert(0,(y,m)); y,m=(y-1,12) if m==1 else (y,m-1)
def mois(h):
    """valeur moyenne ponderee par mois ; -1 = sous 50 ou inconnu -> 0"""
    P=[(B+datetime.timedelta(minutes=h[k]),max(h[k+1],0)) for k in range(0,len(h)-1,2)]
    if not P: return []
    R=[]
    for (yy,mm) in MO:
        v=[]
        for d in range(1,29,3):
            t=datetime.datetime(yy,mm,d)
            if t>NOW: break
            c=[x for (q,x) in P if q<=t]
            v.append(c[-1] if c else None)
        v=[x for x in v if x is not None]
        R.append(round(st.mean(v)) if v else None)
    return R
Q="""recharge poubelle a couches compatible
recharge poubelle litiere chat compatible
sac litiere chat bac doublure
filtre fontaine a eau chat
rouleau etiquettes thermiques mini imprimante
papier thermique appareil photo enfant
ruban etiqueteuse compatible
gomme magique eponge melamine
filtre bonde douche jetable cheveux
filet filtre evier jetable
couvercle plat elastique jetable
papier cuisson air fryer jetable
patins feutre chaise autocollant
patin chaise silicone
kit accessoires aspirateur robot compatible
sac robot aspirateur compatible
serpillere rechange compatible
recharge balai lingette lavable
filtre hotte charbon a decouper
filtre aspirateur compatible
tete brosse a dents electrique compatible
lame rasoir compatible oneblade
lingette nettoyante lunettes
chiffon microfibre jetable rouleau
lacets elastiques sans noeud
protege siege toilette jetable voyage
urinoir de voyage jetable
gant toilette jetable
sac vomitif jetable
sac congelation lait maternel
coussinet allaitement jetable
bavoir jetable bebe
tapis a langer jetable
coton tige nettoyage airpods kit
bande velcro adhesive
crochet adhesif sans percer transparent
pastille adhesive double face
ruban adhesif nano double face
sticker carrelage joint blanc stylo
feutre retouche meuble bois
bande reparation joint baignoire
anti mite cedre bois
desodorisant chaussures sachet charbon
semelle jetable anti transpiration
patch anti transpiration aisselle
adhesif seins vetement double face
ruban ourlet thermocollant pantalon
attrape poils recharge
sac aspiration vetement
bande anti griffure chat canape
pointes stylet recharge
recharge gomme electrique
cartouche filtrante carafe compatible
filtre robinet recharge""".split("\n")
for q in Q:
    try: d=keepa._lire_url("https://api.keepa.com/search",{"key":keepa.cle(),"domain":4,"type":"product","term":q,"stats":90,"history":1})
    except Exception as e: print("@@E",q,str(e)[:80]); time.sleep(20); continue
    L=[]
    for p in d.get("products") or []:
        if isinstance(p,dict) and (p.get("monthlySold") or 0)>=50:
            f=keepa._parser(p,4); c=p.get("csv") or []
            L.append((p["monthlySold"],f["prix_neuf"],p,mois(p.get("monthlySoldHistory") or []),mois(c[3]) if len(c)>3 and c[3] else []))
    L.sort(key=lambda x:-x[0])
    px=sorted(x[1] for x in L if x[1])
    print("@@M",q,"| total",sum(x[0] for x in L),"| n",len(L),"| med",px[len(px)//2] if px else None,"| min",px[0] if px else None,"| jetons",d.get("tokensLeft"))
    for v,pr,p,ms,rk in L[:6]:
        print("@@R   ",v,pr,p["asin"],(p.get("brand") or "")[:13],p.get("packageWeight"),"|",p["title"][:60],"| ventes",ms,"| rang",[round(r/1000) if r else r for r in rk])
    if (d.get("tokensLeft") or 0)<30: time.sleep(60)
