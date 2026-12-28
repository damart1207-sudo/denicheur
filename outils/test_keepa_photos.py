"""Planche photo des lunettes-lampe vendues sur Amazon.fr (jetons Keepa deja payes). Lecture seule."""
import os, sys, io, urllib.request, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
subprocess.run([sys.executable,"-m","pip","install","-q","pillow"],check=True)
from PIL import Image, ImageDraw
from denicheur import keepa
vus={}
for q in ["lunettes lampe frontale led rechargeable","lunettes led rechargeables detecteur de mouvement","lunettes de protection avec lumiere led","lunettes lumineuses led cob usb","lunettes led affichage numerique batterie capteur","lunettes led lumiere blanche chaude rouge 3 couleurs","lunettes lampe led legere affichage pourcentage"]:
    d=keepa._lire_url("https://api.keepa.com/search",{"key":keepa.cle(),"domain":4,"type":"product","term":q,"stats":90,"history":0})
    for p in d.get("products") or []:
        if isinstance(p,dict): vus[p["asin"]]=p
non=("loupe","lecture","uv","soleil","bleue","diamond","grossiss","solarium","luminoth","enfant","fête","fete","party","néon","neon")
L=[p for p in vus.values() if "lunette" in (p.get("title") or "").lower() and any(m in p["title"].lower() for m in ("frontal","phare","cob","lampe","éclair","lumi","led")) and not any(x in p["title"].lower() for x in non)]
L.sort(key=lambda p:-(p.get("monthlySold") or 0)); L=L[:48]
W=230; S=Image.new("RGB",(8*W,((len(L)+7)//8)*(W+30)),"white"); D=ImageDraw.Draw(S)
for i,p in enumerate(L):
    f=keepa._parser(p,4); im=(p.get("imagesCSV") or "").split(",")[0]
    if not im and p.get("images"): im=p["images"][0].get("m") or p["images"][0].get("l") or ""
    x,y=(i%8)*W,(i//8)*(W+30); ok="-"
    try:
        b=urllib.request.urlopen(urllib.request.Request("https://m.media-amazon.com/images/I/"+im,headers={"User-Agent":"Mozilla/5.0"}),timeout=20).read()
        g=Image.open(io.BytesIO(b)).convert("RGB"); g.thumbnail((W-8,W-8)); S.paste(g,(x+4,y+4)); ok="ok"
    except Exception as e: ok=type(e).__name__
    D.text((x+4,y+W),f"{i} {f['prix_neuf']}E v{p.get('monthlySold') or 0} {p['asin']}",fill="black")
    print("@@P",i,p["asin"],f["prix_neuf"],p.get("monthlySold"),f["chutes_rang_30j"],ok,p["title"][:90])
S.save("/tmp/planche.jpg",quality=70)
print("@@T",d.get("tokensLeft"))
import base64
b=base64.b64encode(open("/tmp/planche.jpg","rb").read()).decode()
for i in range(0,len(b),3000): print("@@B"+b[i:i+3000])
