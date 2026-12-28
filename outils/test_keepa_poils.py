"""Detail Amazon.fr : anti-poils (jetons deja payes). Lecture seule."""
import os, sys, io, base64, datetime, urllib.request, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
subprocess.run([sys.executable,"-m","pip","install","-q","pillow"],check=True)
from PIL import Image, ImageDraw
from denicheur import keepa
def j(m): return (datetime.datetime(2011,1,1)+datetime.timedelta(minutes=m)).strftime("%m/%y") if m and m>0 else None
G={"boule":["boule anti poils machine a laver","attrape poils animaux machine a laver"],"rouleau":["rouleau anti poils animaux reutilisable canape sans recharge"],"cuir":["patch cuir autocollant reparation canape"],"tampon":["tampon prenom vetement enfant kit"],"grattoir":["brosse anti poils animaux tapis racleur"]}
A={}
for g,qs in G.items():
    for q in qs:
        for p in keepa._lire_url("https://api.keepa.com/search",{"key":keepa.cle(),"domain":4,"type":"product","term":q,"stats":90,"history":0}).get("products") or []:
            if isinstance(p,dict) and (p.get("monthlySold") or 0)>=50: A.setdefault(p["asin"],g)
ids=sorted(A,key=lambda a:list(G).index(A[a]))[:64]
P=[]
for i in range(0,len(ids),32): P+=keepa._lire_url("https://api.keepa.com/product",{"key":keepa.cle(),"domain":4,"asin":",".join(ids[i:i+32]),"stats":90,"history":1,"rating":1}).get("products") or []
P.sort(key=lambda p:(list(G).index(A[p["asin"]]),-(p.get("monthlySold") or 0)))
W=215;S=Image.new("RGB",(8*W,((len(P)+7)//8)*(W+16)),"white");D=ImageDraw.Draw(S)
for i,p in enumerate(P):
    f=keepa._parser(p,4);c=p.get("csv") or [];av=c[17][-1] if len(c)>17 and c[17] else None;n=c[16][-1]/10 if len(c)>16 and c[16] else None
    h=p.get("monthlySoldHistory") or [];H=[(j(h[k]),h[k+1]) for k in range(0,len(h),2)][-6:]
    print("@@L",i,A[p["asin"]],p["asin"],f["prix_neuf"],"vm",p.get("monthlySold"),"note",n,"avis",av,"depuis",j(p.get("listedSince")),"g",p.get("packageWeight"),H,(p.get("brand") or "")[:14],"|",p["title"][:80])
    im=(p.get("imagesCSV") or "").split(",")[0] or ((p.get("images") or [{}])[0].get("m") or "")
    x,y=(i%8)*W,(i//8)*(W+16)
    try:
        g=Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request("https://m.media-amazon.com/images/I/"+im,headers={"User-Agent":"Mozilla/5.0"}),timeout=20).read())).convert("RGB");g.thumbnail((W-6,W-6));S.paste(g,(x+3,y+3))
    except Exception: pass
    D.text((x+3,y+W),f"{i} {f['prix_neuf']}E v{p.get('monthlySold')} n{n}",fill="black")
S.save("/tmp/p.jpg",quality=68);b=base64.b64encode(open("/tmp/p.jpg","rb").read()).decode()
for i in range(0,len(b),3000): print("@@B"+b[i:i+3000])
