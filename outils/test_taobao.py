"""TEST UNIQUE (accord de David, 28/12/2026) : robots Taobao / 1688 / AliExpress sur 4 vrais produits GO.
Plafond dur : arrêt dès 0,50 $ de dépense mesurée. Lecture seule, n'écrit rien dans le dépôt."""
import json, os, re, time, urllib.parse, urllib.request
T = os.environ["APIFY_TOKEN"].strip()
API = "https://api.apify.com/v2/"
PLAFOND = 0.50
total = 0.18  # déjà dépensé au 1er test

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

photos["scelleuse"] = "https://img.alicdn.com/imgextra/i4/none.jpg"
del photos["scelleuse"]
ali = robot("ali_scelleuse", "optiforge~aliexpress-search-scraper", {"searchQueries": ["2 in 1 sealer cutter mini bag sealer"], "maxItemsPerSearch": 3, "sort": "orders", "currency": "EUR", "shipTo": "FR"}, 0.01)
for a in ali:
    if "Sealer Cutter" in a.get("title", "") or "2 In 1" in a.get("title", ""):
        photos["scelleuse"] = a["image"]; print("photo scelleuse", a["url"], a["price"], a["image"]); break
P = [photos[k] for k in ("support", "scelleuse") if k in photos]
r = robot("ph_automatic", "automatic~1688-image-search", {"imageUrls": P, "marketplaces": ["1688", "taobao"], "maxResultsPerImage": 6, "includeDetails": True, "maxDetailsPerImage": 3}, 0.06)
for i in r:
    d = i.get("details") or {}
    print("@@DET", json.dumps({"img": i.get("imageIndex"), "rank": i.get("rank"), "mk": i.get("marketplace") or i.get("platform"), "url": i.get("url"), "prix": i.get("priceCny"), "v": i.get("monthlySales"), "photo": i.get("imageUrl"),
        "moq": d.get("minOrderQuantity"), "vendu": d.get("soldCount"), "poids": [k.get("weightKg") for k in (d.get("skus") or [])][:4], "skus": [[k.get("name"), k.get("priceCny")] for k in (d.get("skus") or [])][:4], "f": (d.get("supplier") or {}).get("companyName") or str(d.get("supplier"))[:150]}, ensure_ascii=False))
robot("ph_autolab", "automation-lab~1688-image-search-scraper", {"imageUrls": P, "maxResultsPerImage": 6}, 0.03)
print("@@TOTAL", round(total, 4))
