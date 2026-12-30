"""Surveillance des vraies baisses Amazon.fr (29/12/2026). Jetons Keepa déjà payés + API eBay gratuite. Aucun achat, aucun robot Apify.
Règles : 1) prix jamais vu aussi bas (≥ 15 % sous l'ancien plancher) 2) ≥ 100 ventes/mois 3) ≥ 15 € nets après cotisations en revendant 20 % sous le prix habituel."""
import os,json,time,gzip,urllib.request,urllib.parse,urllib.error,statistics as S,base64,zlib,sys
K=os.environ["KEEPA_API_KEY"]; B="https://api.keepa.com/"; J=1440; etat_j={"solde":None,"util":0}
COTIS=.134; DECOTE=.8; NET=15; VENTES=100; ECART=1.15
EXCLUS={"Mode","DVD et Blu-ray","CD et Vinyles","Livres","Boutique Kindle","Musique","Epicerie","Épicerie","Auto et Moto","Prime Video","Vêtements"}
MARQUES="""apple beats bose sonos jbl sony samsung philips braun oral-b jabra marshall sennheiser logitech razer corsair steelseries hyperx nintendo playstation xbox microsoft google garmin fitbit polar xiaomi redmi poco honor oppo motorola anker soundcore ugreen tp-link netgear western sandisk crucial kingston seagate lexar intel amd asus acer msi lenovo hp dell lg iiyama aoc benq viewsonic epson canon brother nikon gopro dji insta360 dyson shark ninja roborock ecovacs dreame irobot rowenta tefal moulinex krups seb delonghi de'longhi nespresso melitta sage kitchenaid kenwood bosch siemens karcher kärcher makita dewalt ryobi stanley cuisinart magimix cosori babyliss remington ghd panasonic gillette foreo therabody theragun lego playmobil pokemon pokémon bandai hasbro mattel schleich vtech ravensburger asmodee barbie withings ring arlo eufy netatmo tomtom fujifilm instax polaroid kobo remarkable thrustmaster turtle ea ubisoft wmf le staub pyrex sodastream brita beurer omron medisana hoover bissell candy sharp tcl hisense nothing yamaha denon ultimate shokz creative elgato""".split()
def marque(t,b):
    x=((b or "")+" "+t).lower().replace(":"," ").replace("-"," ").split()[:5]; return any(m.replace("-"," ").split()[0] in x for m in MARQUES)
def ebay_jeton():
    a=base64.b64encode((os.environ["EBAY_CLIENT_ID"]+":"+os.environ["EBAY_CLIENT_SECRET"]).encode()).decode()
    r=urllib.request.Request("https://api.ebay.com/identity/v1/oauth2/token",data=b"grant_type=client_credentials&scope=https%3A%2F%2Fapi.ebay.com%2Foauth%2Fapi_scope",headers={"Authorization":"Basic "+a,"Content-Type":"application/x-www-form-urlencoded"})
    return json.loads(urllib.request.urlopen(r,timeout=30).read())["access_token"]
def ebay(a,tok):
    """offres neuves en France pour le même code-barres (prix port compris)"""
    p={"gtin":a["ean"],"limit":50,"filter":"buyingOptions:{FIXED_PRICE},conditions:{NEW},itemLocationCountry:FR"}
    try:
        d=json.loads(urllib.request.urlopen(urllib.request.Request("https://api.ebay.com/buy/browse/v1/item_summary/search?"+urllib.parse.urlencode(p),headers={"Authorization":"Bearer "+tok,"X-EBAY-C-MARKETPLACE-ID":"EBAY_FR"}),timeout=30).read())
    except Exception as e: return {"err":type(e).__name__}
    l=sorted([round(float(i["price"]["value"])+float(((i.get("shippingOptions") or [{}])[0].get("shippingCost") or {}).get("value") or 0),2),i["title"][:60],i["itemId"]] for i in d.get("itemSummaries",[]))
    return {"n":d.get("total",0),"l":l[:6]}
def ap(ch,**p):
    p["key"]=K; u=B+ch+"?"+urllib.parse.urlencode(p)
    for e in range(4):
        try: b=urllib.request.urlopen(urllib.request.Request(u,headers={"Accept-Encoding":"gzip"}),timeout=90).read(); code=200
        except urllib.error.HTTPError as h: b=h.read(); code=h.code
        except Exception as h: print("@@ERR",ch,type(h).__name__); time.sleep(5); continue
        if b[:2]==b"\x1f\x8b": b=gzip.decompress(b)
        if code==429: time.sleep(65); continue
        if code!=200: print("@@ERR",ch,code,b[:300].decode("utf8","replace").replace(K,"***")); return {}
        d=json.loads(b); etat_j["solde"]=d.get("tokensLeft"); etat_j["util"]+=d.get("tokensConsumed") or 0; return d
    return {}
def attendre(n):
    while (etat_j["solde"] or 0)<n: time.sleep(min(300,(n-(etat_j["solde"] or 0))*3+5)); etat_j["solde"]=ap("token").get("tokensLeft",0)
def pts(c): return [(c[i],c[i+1]) for i in range(0,len(c or [])-1,2)]
def analyse(p,serie):
    """serie 0 = vendu par Amazon, 1 = neuf le moins cher"""
    now=time.time()/60-21564000; h=pts((p.get("csv") or [None]*2)[serie])
    if not h or h[-1][1]<=0: return None
    cur=h[-1][1]; i=len(h)-1
    while i>0 and (h[i-1][1]<=0 or h[i-1][1]<=cur*1.12): i-=1   # début de la baisse en cours
    deb=h[i][0]; av=[(a,b) for a,b in h[:i]]
    if not av: return None
    def med(j0):
        t0=deb-j0*J; l=[]
        for n,(a,b) in enumerate(av):
            f=av[n+1][0] if n+1<len(av) else deb
            d=f-max(a,t0)
            if b>0 and d>0: l.append((b,d))
        t=sum(d for _,d in l)
        if t<j0*J*.25: return None
        c=0
        for b,d in sorted(l):
            c+=d
            if c>=t/2: return b
    m90,m365=med(90),med(365)
    if not m90: return None
    ref=min(m90,m365 or m90); jours=(deb-next((a for a,b in av if b>0),deb))/J
    plancher=min((b for a,b in av if b>0 and a>=deb-730*J),default=None)
    net=ref*DECOTE*(1-COTIS)/100-cur/100; brut=ref*DECOTE/100-cur/100
    if ref>200000: return None
    return {"marque":p.get("brand"),"connue":marque(p.get("title") or "",p.get("brand")),"asin":p["asin"],"titre":(p.get("title") or "")[:140],"rayon":((p.get("categoryTree") or [{}])[0] or {}).get("name"),"ean":(p.get("eanList") or [None])[0],"ventes":p.get("monthlySold") or 0,
        "prix":cur/100,"habituel":ref/100,"m90":m90/100,"m365":(m365 or 0)/100,"plancher":(plancher or 0)/100,"baisse":round(100*(1-cur/ref)),"depuis_h":round((now-deb)/60,1),"suivi_j":round(jours),"revente":round(ref*DECOTE/100,2),"brut":round(brut,2),"net":round(net,2),"serie":serie,
        "r1":bool(plancher and plancher>=ECART*cur and jours>=90),"r2":(p.get("monthlySold") or 0)>=VENTES,"r3":net>=NET}
def chercher(serie,mini=25):
    n=("AMAZON","NEW")[serie]; l=[];tot=0
    for pg in range(3):
        sel={f"current_{n}_gte":1500,f"current_{n}_lte":40000,f"avg90_{n}_gte":5000,f"deltaPercent90_{n}_gte":mini,"monthlySold_gte":VENTES,"sort":[["monthlySold","desc"]],"perPage":100,"page":pg}
        attendre(15); d=ap("query",domain=4,selection=json.dumps(sel)); a=d.get("asinList") or []; tot=d.get("totalResults"); l+=a
        if len(a)<100: break
    print("@@QUERY",n,len(l),tot,etat_j); return l
def tour(series=(0,1)):
    etat_j["solde"]=ap("token").get("tokensLeft",0); print("@@JETONS",etat_j["solde"]); R=[]; vus=set()
    for s in series:
        l=[a for a in chercher(s) if a not in vus]; vus|=set(l)
        for i in range(0,len(l),50):
            attendre(len(l[i:i+50])+2)
            for p in ap("product",domain=4,asin=",".join(l[i:i+50]),stats=90).get("products") or []:
                for k in ((0,) if s==0 else (1,)):
                    a=analyse(p,k)
                    if a and a["rayon"] not in EXCLUS: R.append(a)
    print("@@ANALYSES",len(R),"r1",sum(a["r1"] for a in R),"r3",sum(a["r3"] for a in R),"OK",sum(a["r1"] and a["r2"] and a["r3"] for a in R),etat_j); return R
if __name__=="__main__":
    R=tour(); tok=ebay_jeton()
    for a in R:
        if a["connue"] and a["ean"] and a["net"]>=5: a["ebay"]=ebay(a,tok)
    s=base64.b64encode(zlib.compress(json.dumps(R,ensure_ascii=False).encode(),9)).decode()
    for i in range(0,len(s),6000): print("@@Z tour",i//6000,s[i:i+6000])
