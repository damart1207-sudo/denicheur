"""Alerte « baisse éclair » Amazon.fr -> Telegram de David (accord du 30/12/2026).
Règles : ≥ 30 % sous le prix habituel, prix jamais vu (≥ 5 % sous l'ancien plancher), baisse vue depuis moins de 2 h, marque connue, en stock vendu par Amazon.
Coût : jetons Keepa déjà payés uniquement. Aucun achat, aucun robot payant. Arrêt automatique à FIN."""
import json,os,sys,time,datetime,urllib.parse
from zoneinfo import ZoneInfo
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..")); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import amazon_baisses as A
P=ZoneInfo("Europe/Paris"); FIN=datetime.datetime(2027,1,3,23,59,tzinfo=P); ETAT="etat_eclair/etat.json"
BAISSE=30; PLANCHER=1.05; FRAIS_H=2; NET=5; VENTES=50; RANG=8000; PMIN,PMAX=2000,20000; PAS=900
def lire():
    try: return json.load(open(ETAT))
    except Exception: return {"liste":[],"vus":{},"alertes":[],"tours":0,"dernier":0}
def ecrire(e):
    os.makedirs("etat_eclair",exist_ok=True); lim=time.time()-3*86400
    e["vus"]={k:v for k,v in e["vus"].items() if v>lim}; json.dump(e,open(ETAT,"w"),ensure_ascii=False)
def candidats(e):
    """produits qui viennent d'entrer dans les baisses"""
    neufs={}; l=[]
    for pg in range(4):
        s={"current_AMAZON_gte":PMIN,"current_AMAZON_lte":PMAX,"avg90_AMAZON_gte":4000,"deltaPercent90_AMAZON_gte":25,"monthlySold_gte":VENTES,"sort":[["monthlySold","desc"]],"perPage":100,"page":pg}
        a=A.ap("query",domain=4,selection=json.dumps(s)).get("asinList") or []; l+=a
        if len(a)<100: break
    av=set(e["liste"]); 
    for x in l:
        if x not in av: neufs[x]=1
    if l: e["liste"]=l
    q={"page":0,"domainId":4,"priceTypes":[0],"dateRange":0,"currentRange":[PMIN,PMAX],"deltaPercentRange":[25,95],"salesRankRange":[1,30000],"isRangeEnabled":True,"isFilterEnabled":True,"filterErotic":True,"sortType":1}
    n=0
    for x in (A.ap("deal",selection=json.dumps(q)).get("deals") or {}).get("dr") or []:
        n+=1; prix=(x.get("current") or [0])[0]; cle=f"{x['asin']}:{prix}"
        if cle not in e["vus"]: e["vus"][cle]=time.time(); neufs[x["asin"]]=1
    return list(neufs),len(l),n
def juge(p,retard):
    r=A.analyse(p,0)
    if not r: return None,"analyse"
    c=(p.get("stats") or {}).get("current") or []; r["rang"]=c[3] if len(c)>3 else -1
    for ok,nom in ((r["connue"] and r["rayon"] not in A.EXCLUS,"marque"),(p.get("availabilityAmazon")==0,"stock"),(r["baisse"]>=BAISSE,"baisse"),(r["plancher"]>=PLANCHER*r["prix"] and r["suivi_j"]>=60,"deja vu"),(r["depuis_h"]<=FRAIS_H+retard,"ancienne"),(r["net"]>=NET,"marge"),(r["ventes"]>=VENTES or 0<r["rang"]<=RANG,"ventes")):
        if not ok: return r,nom
    return r,"OK"
def e_(x): return f"{x:.2f}".replace(".",",")+" €"
def ech(t): return str(t).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
def message(r):
    rev=r["revente"]; mots=" ".join(ech(r["titre"]).replace(",","").split()[:5]); v="https://www.vinted.fr/catalog?"+urllib.parse.urlencode({"search_text":" ".join(r["titre"].replace(",","").split()[:5]),"status_ids[]":6})
    dep=f"{int(r['depuis_h']*60)} min" if r["depuis_h"]<1 else f"{r['depuis_h']:.1f} h".replace(".",",")
    vt=f"{r['ventes']}+ ventes par mois sur Amazon" if r["ventes"] else "ventes par mois inconnues, mais bien classé dans son rayon"
    return (f"⚡ <b>BAISSE ÉCLAIR −{r['baisse']} %</b>\n{ech(r['titre'][:110])}\n\n<b>{e_(r['prix'])}</b> au lieu de {e_(r['habituel'])} d'habitude\nAncien prix le plus bas : {e_(r['plancher'])}\nBaisse vue depuis {dep} · {vt}\n\n"
      f"Si tu le revends {e_(rev)} (20 % sous le prix habituel, estimation) :\n• avant URSSAF : {e_(r['brut'])}\n• après cotisations : <b>{e_(r['net'])}</b>\n\n"
      f"⚠️ Avant de payer : vendeur = Amazon, et regarde les prix neufs sur Vinted.\n\n<a href=\"https://www.amazon.fr/dp/{r['asin']}\">Amazon</a> · <a href=\"{ech(v)}\">Vinted neuf</a> · <a href=\"https://keepa.com/#!product/4-{r['asin']}\">Courbe Keepa</a>")
def tour(e,envoi):
    t=time.time(); retard=min(8,max(0,(t-e["dernier"])/3600-.4)) if e["dernier"] else 0
    A.etat_j["solde"]=A.ap("token").get("tokensLeft",0); u0=A.etat_j["util"]
    if A.etat_j["solde"]<60: print("@@TOUR jetons bas",A.etat_j["solde"]); return
    l,nq,nd=candidats(e); motifs={}; ok=[]
    for i in range(0,min(len(l),400),50):
        A.attendre(55)
        for p in A.ap("product",domain=4,asin=",".join(l[i:i+50]),stats=90).get("products") or []:
            r,m=juge(p,retard); motifs[m]=motifs.get(m,0)+1
            if m=="OK": ok.append(p["asin"])
    for a in ok:
        if any(x["asin"]==a and t-x["t"]<7*86400 for x in e["alertes"]): continue
        ps=A.ap("product",domain=4,asin=a,stats=90,update=0).get("products") or []   # relecture en direct avant d'alerter
        if not ps: continue
        r,m=juge(ps[0],retard+.5)
        if m!="OK": motifs["relu:"+m]=motifs.get("relu:"+m,0)+1; continue
        print("@@ALERTE",r["asin"],r["prix"],r["habituel"],r["plancher"],r["depuis_h"],r["titre"][:60])
        if envoi:
            from denicheur import telegram
            if telegram.envoyer(message(r)): e["alertes"].append({"asin":a,"t":t,"prix":r["prix"],"habituel":r["habituel"],"titre":r["titre"][:90]})
    e["tours"]+=1; e["dernier"]=t
    print("@@TOUR",datetime.datetime.now(P).strftime("%d/%m %H:%M"),"liste",nq,"deals",nd,"nouveaux",len(l),motifs,"jetons",A.etat_j["util"]-u0,"solde",A.etat_j["solde"],"alertes",len(e["alertes"]),flush=True)
def main():
    envoi=os.environ.get("ECLAIR_ENVOI")=="oui"; duree=float(os.environ.get("ECLAIR_DUREE_MIN") or 0)*60; d0=time.time(); e=lire()
    if envoi and not e.get("bonjour"):
        from denicheur import telegram
        e["bonjour"]=bool(telegram.envoyer("✅ Alerte « baisse éclair » Amazon activée jusqu'au 3 janvier. Tu ne recevras un message que si un produit de marque descend à un prix jamais vu, au moins 30 % sous son prix habituel.")); print("@@BONJOUR",e["bonjour"])
    while datetime.datetime.now(P)<FIN:
        t=time.time()
        try: tour(e,envoi)
        except Exception as x: print("@@ERR tour",type(x).__name__,str(x).replace(A.K,"***")[:200],flush=True)
        ecrire(e)
        if time.time()-d0+PAS>duree: break
        time.sleep(max(5,PAS-(time.time()-t)))
if __name__=="__main__": main()
