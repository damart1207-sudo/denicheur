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
Q="""organisateur sac a main feutre insert
filet protection chat balcon
store occultant voyage ventouse bebe
film anti regard fenetre
protege plaque induction silicone
trousse toilette suspendue voyage
pochette rangement bijoux voyage
cube rangement valise compression
housse chaise extensible lot 6
housse accoudoir fauteuil bureau coussin
etui passeport famille
harnais chat laisse anti fuite
laisse mains libres chien ceinture
organisateur siege arriere voiture
sous main bureau cuir
kit reparation parquet cire
brosse nettoyage tapis poils raclette
housse assise canape extensible
porte costume housse voyage
bande anti derapante tapis
couvre selle velo gel
housse pluie poussette universelle
sac tapis yoga
sac peluche rangement pouf
corde a linge voyage
housse machine a laver
tablier barbe rasage
protection angle canape griffe chat
trousse maquillage ouverture plat
pochette cable electronique voyage
housse fauteuil bureau extensible
rideau de douche lourd aimant
organisateur sac a langer
pochette rangement medicament famille
sangle portage meuble
ceinture porte bebe hanche
sac course pliable caddie
housse matelas a langer eponge lot
rangement sous lit chaussures
pare soleil voiture pare brise parapluie
sac linge sale suspendu porte
boite rangement fil dentaire bijoux""".split("\n")
for q in Q:
    try: d=keepa._lire_url("https://api.keepa.com/search",{"key":keepa.cle(),"domain":4,"type":"product","term":q,"stats":90,"history":1})
    except Exception as e: print("@@E",q,str(e)[:80]); time.sleep(20); continue
    if (d.get("tokensLeft") or 0)<150: print("@@STOP jetons",d.get("tokensLeft")); break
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
