"""Méthode de David : acheter au creux de la courbe Amazon, attendre la remontée, revendre. Uniquement l'historique de prix."""
import json,time,base64,zlib
import amazon_baisses as A
J=1440
def liste():
    l=[]
    for n,s in (("AMAZON",0),("NEW",1)):
        for pg in range(3):
            sel={f"current_{n}_gte":1500,f"current_{n}_lte":20000,f"avg90_{n}_gte":2500,f"deltaPercent90_{n}_gte":22,"monthlySold_gte":50,"sort":[["monthlySold","desc"]],"perPage":100,"page":pg}
            A.attendre(15); d=A.ap("query",domain=4,selection=json.dumps(sel)); a=d.get("asinList") or []
            l+=[x for x in a if x not in l]
            if len(a)<100: break
        print("@@QUERY",n,d.get("totalResults"),len(l),A.etat_j)
    return l
A.etat_j["solde"]=A.ap("token").get("tokensLeft",0); print("@@JETONS",A.etat_j)
l=liste(); R=[]; now=time.time()/60-21564000; T0=time.time()
for i in range(0,len(l),50):
    if time.time()-T0>1500: print("@@STOP",i,len(l)); break
    A.attendre(len(l[i:i+50])+2)
    for p in A.ap("product",domain=4,asin=",".join(l[i:i+50]),stats=90).get("products") or []:
        t=p.get("title") or ""; ray=((p.get("categoryTree") or [{}])[0] or {}).get("name")
        if ray in A.EXCLUS or not A.marque(t,p.get("brand")): continue
        c=p.get("csv") or []; k=0 if c and c[0] and c[0][-1]>0 else 1
        h=A.pts(c[k] if len(c)>k else None); h=[x for x in h if x[0]>now-800*J]
        if h: R.append({"a":p["asin"],"t":t[:120],"r":ray,"v":p.get("monthlySold"),"k":k,"h":h,"cp":p.get("coupon"),"d":p.get("availabilityAmazon"),"col":p.get("color"),"mod":p.get("model"),"e":(p.get("eanList") or [None])[0],"maj":p.get("lastUpdate"),"br":p.get("brand")})
print("@@ANALYSES",len(R),A.etat_j)
s=base64.b64encode(zlib.compress(json.dumps(R,ensure_ascii=False).encode(),9)).decode()
for i in range(0,len(s),6000): print("@@Z courbe",i//6000,s[i:i+6000])
