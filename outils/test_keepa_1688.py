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
Q="""jouet chat sisal grelot plume
tuteur plante grenouille
globe arrosage plante verre
grille arrangement floral silicone vase
capuchon griffe chat silicone
gamelle chat surelevee bois reglable
lunettes chien
tapis repose pattes lapin cage
antenne cuivre electroculture
coupe griffe chat
hamac rongeur cage
bol eau chauffant chat
goutte a goutte bouteille arrosage plante
sac transport chat bandouliere
jouet chien peluche couineur
pompe siphon aquarium
piege pheromone mineuse tomate
pince ramasse cheveux salle de bain
nettoyeur vitre magnetique double face
clip fixe drap housse couette
filet lavage soutien gorge machine a laver
pieds anti vibration machine a laver
housse siege toilette autocollant lavable
roulette fenetre coulissante rechange
organisateur accoudoir canape
organisateur cable adhesif
serviette cheveux microfibre bonnet
housse protection appareil cuisine jetable
thermometre douche bebe pommeau
masque sommeil leste
bouillotte cou epaules eau
bouillotte longue
applicateur cirage bouteille eponge vide
crampons neige chaussures
gant four silicone manique
tapis douche antiderapant ventouse
tapis diatomite salle de bain
housse moto exterieur
protege coin meuble bebe transparent
impermeable jetable poche
brosse goulotte gouttiere telescopique
couvre pied chaise silicone
roulette rideau rail crochet
chausse pied sur chaussure couvre chaussure reutilisable""".split("\n")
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
