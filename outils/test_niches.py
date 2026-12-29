"""TEST UNIQUE (accord de David, 29/12/2026) : trouver des niches sur les ventes eBay reelles. Plafond total 4 $ (toutes etapes). Lecture seule."""
import base64, json, os, time, urllib.error, urllib.parse, urllib.request, zlib
T = os.environ["APIFY_TOKEN"].strip()
API = "https://api.apify.com/v2/"
ETAPE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_niches.json"), encoding="utf-8"))


def appel(chemin, corps=None, methode="GET"):
    r = urllib.request.Request(API + chemin, method=methode, data=None if corps is None else json.dumps(corps).encode(),
                               headers={"Authorization": "Bearer " + T, "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=90) as f:
        return json.loads(f.read() or b"null")


def credit():
    try:
        d = appel("users/me/limits")["data"]
        print("@@CREDIT", json.dumps({"utilise": d["current"].get("monthlyUsageUsd"), "plafond": d["limits"].get("maxMonthlyUsageUsd"), "cycle": d.get("monthlyUsageCycle")}))
    except Exception as e:
        print("@@CREDIT erreur", type(e).__name__)


credit()
depense = ETAPE["deja"]
runs = []
for t in ETAPE["taches"]:
    if depense + t["plafond"] > ETAPE["max"]:
        print("@@SAUTE", t["nom"], round(depense, 3)); continue
    try:
        run = appel(f"acts/{t['acteur']}/runs?" + urllib.parse.urlencode({"timeout": t.get("delai", 300), "maxTotalChargeUsd": t["plafond"]}), t["entree"], "POST")["data"]
        fin = time.time() + t.get("delai", 300) + 60
        while run["status"] in ("READY", "RUNNING") and time.time() < fin:
            time.sleep(5); run = appel("actor-runs/" + run["id"])["data"]
        if run["status"] in ("READY", "RUNNING"):
            appel(f"actor-runs/{run['id']}/abort", {}, "POST")
        time.sleep(6); run = appel("actor-runs/" + run["id"])["data"]
        items = appel(f"datasets/{run['defaultDatasetId']}/items?clean=true&limit=3000")
    except urllib.error.HTTPError as e:
        print("@@ROBOT", t["nom"], "erreur", e.code, e.read().decode("utf8", "ignore")[:300]); continue
    cout = run.get("usageTotalUsd") or 0
    ev = run.get("chargedEventCounts") or {}
    depense += max(cout, len(items) * t.get("unite", 0))
    print("@@ROBOT", json.dumps({"nom": t["nom"], "statut": run["status"], "n": len(items), "cout": cout, "evenements": ev, "total": round(depense, 4), "message": (run.get("statusMessage") or "")[:160]}, ensure_ascii=False))
    z = base64.b64encode(zlib.compress(json.dumps([{k: v for k, v in i.items() if v not in (None, "", [], {})} for i in items], ensure_ascii=False).encode(), 9)).decode()
    for k in range(0, len(z), 6000):
        print("@@Z", t["nom"], k // 6000, z[k:k + 6000])
credit()

# partie gratuite : API eBay officielle, annonces EN COURS (nombre et prix demandes)
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from denicheur import ebay
tok = ebay.jeton()
for q, cat, prix in ETAPE.get("libre", []):
    p = {"q": q, "limit": 60, "filter": f"buyingOptions:{{FIXED_PRICE}},price:[{prix}],priceCurrency:EUR" + (",itemLocationCountry:FR" if ETAPE.get("fr", True) else "")}
    if cat:
        p["category_ids"] = cat
    try:
        r = urllib.request.Request("https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(p), headers={"Authorization": "Bearer " + tok, "X-EBAY-C-MARKETPLACE-ID": "EBAY_FR"})
        d = json.loads(urllib.request.urlopen(r, timeout=30).read())
        print("@@LIBRE", json.dumps({"q": q, "total": d.get("total"), "ex": [[i["price"]["value"], i.get("image", {}).get("imageUrl"), i["itemId"], (i.get("shippingOptions") or [{}])[0].get("shippingCost", {}).get("value"), i["title"][:70]] for i in d.get("itemSummaries", [])[:40]]}, ensure_ascii=False))
    except Exception as e:
        print("@@LIBRE", q, type(e).__name__, str(e)[:200])

IM = ETAPE.get("images", {})
if IM:
    R = {}
    for k, u in IM.items():
        try:
            R[k] = base64.b64encode(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read()).decode()
        except Exception as e:
            print("@@IMG", k, type(e).__name__)
    z = json.dumps(R)
    for k in range(0, len(z), 6000):
        print("@@I", k // 6000, z[k:k + 6000].replace(" ", "~"))
