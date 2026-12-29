"""Test ponctuel (29/12/2026) : baisses Amazon.fr du moment + étude des baisses passées. Lecture seule, jetons Keepa déjà payés."""
import os,json,time,gzip,zlib,base64,urllib.request,urllib.parse,urllib.error
K=os.environ["KEEPA_API_KEY"]; B="https://api.keepa.com/"; solde=[None]; T0=time.time(); util=[0]
def ap(ch,corps=None,**p):
    p["key"]=K; u=B+ch+"?"+urllib.parse.urlencode(p)
    for e in range(3):
        try:
            r=urllib.request.Request(u,data=json.dumps(corps).encode() if corps else None,headers={"Accept-Encoding":"gzip","Content-Type":"application/json"})
            x=urllib.request.urlopen(r,timeout=90); b=x.read()
        except urllib.error.HTTPError as h:
            b=h.read()
            try: b=gzip.decompress(b)
            except Exception: pass
            print("@@ERR",ch,h.code,b[:200].decode("utf8","replace").replace(K,"***"))
            if h.code==429 and time.time()-T0<1500: time.sleep(65); continue
            return {}
        except Exception as h: print("@@ERR",ch,type(h).__name__); time.sleep(5); continue
        try: b=gzip.decompress(b)
        except Exception: pass
        d=json.loads(b); solde[0]=d.get("tokensLeft"); util[0]+=d.get("tokensConsumed") or 0; return d
    return {}
def envoie(n,o):
    s=base64.b64encode(zlib.compress(json.dumps(o,separators=(",",":"),ensure_ascii=False).encode(),9)).decode()
    for i in range(0,len(s),6000): print(f"@@Z {n} {i//6000} {s[i:i+6000]}")
d=ap("token"); print("@@JETONS",d.get("tokensLeft"),d.get("refillRate"))
deals={}
for dr in (0,1,2):
  for pt in (0,1):
    for pg in range(2):
      q={"page":pg,"domainId":4,"priceTypes":[pt],"dateRange":dr,"currentRange":[2500,25000],"deltaPercentRange":[30,90],"salesRankRange":[1,30000],"isRangeEnabled":True,"isFilterEnabled":True,"filterErotic":True,"sortType":3}
      r=ap("deal",q); l=(r.get("deals") or {}).get("dr") or []
      print("@@DEAL",dr,pt,pg,len(l),solde[0])
      for x in l: deals.setdefault(x["asin"],[]).append([dr,pt])
      if len(l)<150: break
sel={"current_AMAZON_gte":4000,"avg90_AMAZON_gte":4000,"avg90_AMAZON_lte":25000,"monthlySold_gte":200,"productType":[0],"sort":[["monthlySold","desc"]],"perPage":500,"page":0}
r=ap("query",domain=4,selection=json.dumps(sel)); pop=r.get("asinList") or []; print("@@POP",len(pop),r.get("totalResults"),solde[0])
deb=(time.time()/60-21564000)-420*1440
def court(c,pas=2):
    if not c: return []
    pts=[(c[i],c[i+1]) for i in range(0,len(c)-1,pas)]; av=[p for p in pts if p[0]<deb][-1:]; return [v for p in av+[p for p in pts if p[0]>=deb] for v in p]
def fiches(l,nom):
    o=[]
    for i in range(0,len(l),50):
        if time.time()-T0>2400: print("@@STOP temps"); break
        while solde[0] is not None and solde[0]<60 and time.time()-T0<2400: time.sleep(60); ap("token")
        for p in ap("product",domain=4,asin=",".join(l[i:i+50]),stats=90).get("products") or []:
            c=p.get("csv") or []; g=lambda k:c[k] if len(c)>k else None; s=p.get("stats") or {}
            o.append({"a":p["asin"],"t":(p.get("title") or "")[:130],"m":p.get("brand"),"mo":p.get("model"),"e":(p.get("eanList") or [None])[0],"ms":p.get("monthlySold"),"c":[x["name"] for x in (p.get("categoryTree") or [])][:3],"az":court(g(0)),"nw":court(g(1)),"cur":(s.get("current") or [])[:19],"a90":(s.get("avg90") or [])[:19],"cp":p.get("coupon"),"av":p.get("availabilityAmazon")})
    envoie(nom,o); print("@@FICHES",nom,len(o),solde[0])
r=ap("search",domain=4,type="product",term="iiyama GB2771HSU-W1",stats=90,**{"asins-only":1}); fiches((r.get("asinList") or [])[:3],"iiyama")
fiches(list(deals)[:450],"baisses"); fiches(pop,"pop"); envoie("tags",deals)
print("@@UTIL",util[0],"solde",solde[0])
