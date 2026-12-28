"""Courbe 12 mois de 6 filtres (jetons deja payes). Lecture seule."""
import os,sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from denicheur import keepa
import datetime
B=datetime.datetime(2011,1,1)
for p in keepa._lire_url("https://api.keepa.com/product",{"key":keepa.cle(),"domain":4,"asin":"B0F93X6FTG,B0H2DLK6TP,B0HBBLD86M,B0D1K826GX","stats":30,"history":1}).get("products") or []:
    h=p.get("monthlySoldHistory") or [];D={}
    for k in range(0,len(h)-1,2): D.setdefault((B+datetime.timedelta(minutes=h[k])).strftime("%y-%m"),[]).append(max(h[k+1],0))
    print("@@C",p["asin"],p.get("monthlySold"),{k:round(sum(v)/len(v)) for k,v in sorted(D.items())[-14:]},p["title"][:70])
