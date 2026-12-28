"""Demande Amazon des lunettes-lampe (jetons deja payes). Lecture seule."""
import os, sys, datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from denicheur import keepa
def j(m): return (datetime.datetime(2011,1,1)+datetime.timedelta(minutes=m)).strftime("%d/%m/%y") if m and m>0 else None
vus={}
for q in ["lunettes lampe frontale led rechargeable","lunettes led rechargeables detecteur de mouvement","lunettes de protection avec lumiere led","lunettes eclairantes bricolage mecanicien","lunettes lumineuses led cob usb"]:
    d=keepa._lire_url("https://api.keepa.com/search",{"key":keepa.cle(),"domain":4,"type":"product","term":q,"stats":90,"history":0})
    for p in d.get("products") or []:
        if isinstance(p,dict): vus[p["asin"]]=p
mots=("frontal","phare","cob","lampe","éclair","eclair","lumi")
ok=[a for a,p in vus.items() if "lunette" in (p.get("title") or "").lower() and any(m in p["title"].lower() for m in mots) and not any(x in p["title"].lower() for x in ("loupe","lecture","uv","soleil","bleue","diamond","grossiss"))]
print("@@N vus",len(vus),"retenus",len(ok))
d=keepa._lire_url("https://api.keepa.com/product",{"key":keepa.cle(),"domain":4,"asin":",".join(ok[:60]),"stats":90,"history":1,"rating":1})
L=[]
for p in d.get("products") or []:
    f=keepa._parser(p,4); c=p.get("csv") or []
    avis=(c[17][-1] if len(c)>17 and c[17] else None); note=(c[16][-1]/10 if len(c)>16 and c[16] else None)
    h=p.get("monthlySoldHistory") or []
    L.append((p.get("monthlySold") or 0,f["chutes_rang_30j"] or 0,p["asin"],f["prix_neuf"],f["rang_ventes"],avis,note,j(p.get("listedSince")),[(j(h[i]),h[i+1]) for i in range(0,len(h),2)][-7:],(p.get("brand") or "")[:18],p.get("parentAsin"),p["title"][:75]))
for x in sorted(L,key=lambda x:(-x[0],-x[1])): print("@@L",*x,sep=" | ")
print("@@J",d.get("tokensLeft"))
