import json,time,amazon_baisses as A
N=["Amazon","Neuf","Occasion"]
def h(t): return time.strftime("%d/%m %H:%M",time.gmtime((t+21564000)*60+3600)) if t and t>0 else None
L="B0C384DQTZ,B0C384VMY2,B0H7XS38R5,B0GQTYHSL2,B0D3JHB24Q,B0FPNV7H69"
for u in ("999","0"):
    d=A.ap("product",domain=4,asin=L,stats=1,update=u) if u=="0" else A.ap("product",domain=4,asin=L,stats=1)
    for p in d.get("products") or []:
        c=p.get("csv") or []; s=p.get("stats") or {}
        print("@@P",u,p["asin"],"maj",h(p.get("lastUpdate")),"chgt",h(p.get("lastPriceChange")),"amazon",c[0][-4:] if c and c[0] else None,"neuf",c[1][-4:] if len(c)>1 and c[1] else None,"cur",(s.get("current") or [])[:2],"dispo",p.get("availabilityAmazon"),(p.get("title") or "")[:45],p.get("color"))
    print("@@SOLDE",A.etat_j)
