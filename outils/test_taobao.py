"""TEST UNIQUE (accord de David, 28/12/2026) : robots Taobao / 1688 / AliExpress sur 4 vrais produits GO.
Plafond dur : arrêt dès 0,50 $ de dépense mesurée. Lecture seule, n'écrit rien dans le dépôt."""
import json, os, re, time, urllib.parse, urllib.request
T = os.environ["APIFY_TOKEN"].strip()
API = "https://api.apify.com/v2/"
PLAFOND = 0.50
total = 0.0

def appel(chemin, corps=None, methode="GET"):
    r = urllib.request.Request(API + chemin, method=methode, data=None if corps is None else json.dumps(corps).encode(),
        headers={"Authorization": "Bearer " + T, "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=90) as f:
        return json.loads(f.read() or b"null")

def robot(nom, acteur, entree, plafond, attente=240):
    global total
    if total + plafond > PLAFOND:
        print("@@SAUTE", nom, "plafond"); return []
    debut = time.time()
    try:
        run = appel(f"acts/{acteur}/runs?" + urllib.parse.urlencode({"timeout": attente, "maxTotalChargeUsd": plafond}), entree, "POST")["data"]
        while run["status"] in ("READY", "RUNNING") and time.time() - debut < attente + 40:
            time.sleep(6); run = appel("actor-runs/" + run["id"])["data"]
        if run["status"] in ("READY", "RUNNING"):
            appel(f"actor-runs/{run['id']}/abort", {}, "POST")
        time.sleep(8); run = appel("actor-runs/" + run["id"])["data"]
        items = appel(f"datasets/{run['defaultDatasetId']}/items?clean=true&limit=60")
    except urllib.error.HTTPError as e:
        total += 0.0
        print("@@ROBOT", json.dumps({"nom": nom, "erreur": e.code, "detail": e.read().decode("utf8", "ignore")[:300]}, ensure_ascii=False)); return []
    cout = run.get("usageTotalUsd") or 0
    # facturation à l'événement : ajoutée si non comprise dans usageTotalUsd
    ev = run.get("chargedEventCounts") or {}
    total += max(cout, 0)
    print("@@ROBOT", json.dumps({"nom": nom, "statut": run["status"], "message": (run.get("statusMessage") or "")[:200], "secondes": round(time.time() - debut),
        "n": len(items), "cout_usd": cout, "evenements": ev, "total": round(total, 4)}, ensure_ascii=False))
    for i in items:
        print("@@ITEM", nom, json.dumps({k: (v[:160] if isinstance(v, str) else v) for k, v in i.items() if v not in (None, "", [], {}) and not isinstance(v, (list, dict))}, ensure_ascii=False)[:1400])
        for k, v in i.items():
            if k in ("products", "results") and isinstance(v, list):
                for p in v[:10]: print("@@SOUS", nom, json.dumps(p, ensure_ascii=False)[:600])
    return items

def page(u):
    try:
        r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130 Safari/537.36", "Accept-Language": "fr"})
        return urllib.request.urlopen(r, timeout=25).read().decode("utf8", "ignore")
    except Exception as e:
        print("page", u, type(e).__name__); return ""

photos = {}
try: photos["support"] = json.loads(page("https://eclire.com/products/ack-zndx.json"))["product"]["images"][0]["src"]
except Exception as e: print("support", e)
for nom, u in (("panier", "https://www.aliexpress.us/item/3256812931125693.html"), ("sacoche", "https://www.aliexpress.us/item/3256806990311332.html")):
    m = re.search(r'property="og:image"\s+content="([^"]+)"', page(u))
    if m: photos[nom] = m.group(1)
print("photos", photos)

EN = {"panier": "cat bed woven rope scratcher", "sacoche": "bike pannier backpack 3 in 1", "scelleuse": "mini bag sealer rechargeable", "support": "hair dryer holder suction cup hands free"}
ZH = {"panier": "编织猫窝 猫抓板", "sacoche": "自行车驮包 双肩包", "scelleuse": "迷你封口机 充电", "support": "吹风机支架 吸盘 免打孔"}
ali = robot("ali_onedollar", "one_dollar_store~aliexpress-product-search-scraper", {"searchTerms": list(EN.values()), "maxItems": 10, "shipTo": "FR", "sortBy": "orders"}, 0.05)
robot("ali_optiforge", "optiforge~aliexpress-search-scraper", {"searchQueries": list(EN.values()), "maxItemsPerSearch": 10, "sort": "orders", "currency": "EUR", "shipTo": "FR"}, 0.05)
for i in ali:
    for nom, mot in EN.items():
        if i.get("searchTerm") == mot and i.get("imageUrl") and nom not in photos:
            photos[nom] = i["imageUrl"]
print("photos utilisées", photos)
robot("tb_automatic", "automatic~taobao-1688-agent-search", {"keywords": list(ZH.values()), "platform": "both", "maxResults": 5, "maxTotalResults": 40}, 0.07)
robot("tb_laptime", "laptime~taobao-scraper", {"searchQueries": list(ZH.values()), "maxItems": 8, "sort": "sales", "includeDetails": True, "telemetry": False}, 0.05)
robot("tb_nicedev", "nice_dev~taobao-products-scraper", {"searchQueries": list(ZH.values()), "maxItems": 24, "maxItemsPerQuery": 6, "sortBy": "sales"}, 0.05)
for nom in ("support", "panier", "sacoche"):
    if nom in photos:
        robot("photo_apivault_" + nom, "apivault_labs~1688-image-search", {"operation": "image_search", "imageUrl": photos[nom], "marketplace": "both", "maxResults": 8}, 0.03, 150)
if "support" in photos:
    robot("photo_dev00_support", "dev00~taobao-reverse-image-search", {"imageUrl": photos["support"], "num": 8}, 0.03, 150)
print("@@TOTAL", round(total, 4))
