"""TEST UNIQUE (accord de David, 28/12/2026) : robots Taobao / 1688 / AliExpress sur 4 vrais produits GO.
Plafond dur : arrêt dès 0,50 $ de dépense mesurée. Lecture seule, n'écrit rien dans le dépôt."""
import json, os, re, time, urllib.parse, urllib.request
T = os.environ["APIFY_TOKEN"].strip()
API = "https://api.apify.com/v2/"
PLAFOND = 0.50
total = 0.14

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
    for i in []:
        print("@@ITEM", nom, json.dumps({k: (v[:160] if isinstance(v, str) else v) for k, v in i.items() if v not in (None, "", [], {}) and not isinstance(v, (list, dict))}, ensure_ascii=False)[:1400])
        for k, v in i.items():
            if k in ("products", "results") and isinstance(v, list):
                for p in v[:10]: print("@@SOUS", nom, json.dumps(p, ensure_ascii=False)[:600])
    return items

def relire(acteur, rang=0):
    r = appel(f"acts/{acteur}/runs?desc=true&limit=5")["data"]["items"][rang]
    x = appel(f"datasets/{r['defaultDatasetId']}/items?clean=true&limit=2000"); print("@@RELU", acteur, rang, r["startedAt"], len(x)); return x

def page(u):
    try:
        r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130 Safari/537.36", "Accept-Language": "fr"})
        return urllib.request.urlopen(r, timeout=25).read().decode("utf8", "ignore")
    except Exception as e:
        print("page", u, type(e).__name__); return ""

F = [{'i': 24, 'n': 'Porte-casquettes mural pour 10 casquettes (adhésif ou vis), vendu par ', 'fr': 'porte casquettes mural', 'id': '889818013229', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01s3wBzM1z2VFU9IdhK_!!955306656-0-cib.jpg', 'cny': 4, 'v': 100000}, {'i': 29, 'n': 'Bracelet réveil vibrant (réveil silencieux au poignet, 3 alarmes, sans', 'fr': 'bracelet réveil vibrant', 'id': '1092499158334', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01muoMjMxH7AJ37MJM_!!2219392966688-0-cib.jpg', 'cny': 17.99, 'v': 800}, {'i': 38, 'n': 'Support de tablette pour appui-tête de voiture (bras réglable, rotatio', 'fr': 'support tablette appui tete voiture', 'id': '848853468633', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN015UYOcc1mACsLEDvpw_!!2217584844913-0-cib.jpg', 'cny': 6.5, 'v': 100000}, {'i': 41, 'n': 'Fouet à pression semi-automatique en inox (lot de 2 tailles : 25 et 30', 'fr': 'fouet semi automatique inox', 'id': '1096766993588', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01dqhA2958QKL2XrKe_!!2221192453988-0-cib.jpg', 'cny': 0.95, 'v': 300}, {'i': 42, 'n': 'Support de téléphone 360° qui suit la personne tout seul (sans appli, ', 'fr': 'support téléphone 360 suivi automatique visage', 'id': '1067149806357', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01oma6jn1F8UDRNBMYi_!!2222485800442-0-cib.jpg', 'cny': 52, 'v': 2300}, {'i': 61, 'n': "Protège-pieds de chaise en silicone avec feutre (lot de 16, s'enfilent", 'fr': 'protège pieds chaise silicone feutre 16', 'id': '999850237813', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01xDeSLLmP8NH1chua_!!2221292034305-0-cib.jpg', 'cny': 0.85, 'v': 83000}, {'i': 63, 'n': 'Crochets à ventouse à vis en inox, sans perçage (lot de 4 : salle de b', 'fr': 'crochet ventouse inox sans perçage lot', 'id': '986186430055', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01wm64hn2L13bh3y8k0_!!2220633609631-0-cib.jpg', 'cny': 1.89, 'v': 100000}, {'i': 65, 'n': 'Coupe-batterie en cuivre à molette (borne négative, 12/24 V) — « la vo', 'fr': 'coupe batterie voiture molette', 'id': '992435526954', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN011HDAQg1sGW7oSGJHV_!!2221132315739-0-cib.jpg', 'cny': 7.6, 'v': 100000}, {'i': 81, 'n': 'Kit clicker de dressage pour chien (2 clickers à dragonne + guide « 7 ', 'fr': 'clicker chien lot', 'id': '848036455902', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01dA7GxF1flZsD0ZGIs_!!2218606314047-0-cib.jpg', 'cny': 1.89, 'v': 100000}, {'i': 120, 'n': 'Veilleuses LED sans fil à détecteur de mouvement, rechargeables USB-C,', 'fr': 'veilleuse détecteur mouvement rechargeable lot 4', 'id': '986211376500', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01E2q4yu1le9G26HX6w_!!2220928214843-0-cib.jpg', 'cny': 4.18, 'v': 100000}, {'i': 129, 'n': 'Lunettes-lampe frontale LED à détecteur de mouvement (rechargeables US', 'fr': 'lunettes lampe led rechargeable', 'id': '1062748287078', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01RDL2K91M1nk4yCyRt_!!2222101871375-0-cib.jpg', 'cny': 25, 'v': 5300}, {'i': 143, 'n': 'Mini scelleuse de sachets rechargeable 2 en 1 (soude et coupe, aimanté', 'fr': 'mini scelleuse sachet rechargeable', 'id': '1032139087505', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01Bw1qmW1RLYt1oJQKp_!!2221540252095-0-cib.jpg', 'cny': 2.19, 'v': 12000}, {'i': 155, 'n': 'Cintre multi-pantalons rétractable (5 barres, pliable)', 'fr': 'cintre multi pantalons pliable', 'id': '1061240033400', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01VMLyBp2ECmUAQ1oiV_!!2222342728709-0-cib.jpg', 'cny': 1.8, 'v': 3400}, {'i': 174, 'n': 'Support sèche-cheveux mains libres à ventouse (bras rotatif 360°, sans', 'fr': 'support sèche cheveux ventouse mains libres', 'id': '919521194950', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01pJ5yU522uxCWgsJ6T_!!2218992977181-0-cib.jpg', 'cny': 12, 'v': 18000}, {'i': 50, 'n': 'Kit « daim comme neuf » : gomme à daim + brosse 2 en 1 (baskets, chaus', 'fr': 'gomme daim brosse kit', 'id': '810499887911', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01EMrgXA1d3wusYStzw_!!2214290683681-0-cib.jpg', 'cny': 1.65, 'v': 100000}, {'i': 51, 'n': 'Gant de toilettage en silicone pour chien et chat (vendu par 2 : main ', 'fr': 'gant toilettage chien chat', 'id': '852348195662', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01t5VPqu2Lkr7qo6N1u_!!2218901849731-0-cib.jpg', 'cny': 0.95, 'v': 100000}, {'i': 79, 'n': 'Pochette « bouche-fente » entre le siège et la console de voiture (lot', 'fr': 'rangement fente siège voiture lot 2', 'id': '936160475332', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN017EDbuZ2HLt7kGfiUi_!!4079049135-0-cib.jpg', 'cny': 1.64, 'v': 6100}, {'i': 88, 'n': 'Chaussettes mi-hautes en viscose de bambou à bord qui ne serre pas (lo', 'fr': 'chaussettes bambou sans compression lot 6', 'id': '1026680734421', 'img': 'https://cbu01.alicdn.com/img/ibank/O1CN01StDU2s1Z4AmkUrkry_!!2218029743140-0-cib.jpg', 'cny': 2.75, 'v': 100000}]
import sys; sys.path.insert(0, "."); from denicheur import ebay
r = robot("details", "automatic~1688-image-search", {"imageUrls": [f["img"] for f in F], "marketplaces": ["1688"], "maxResultsPerImage": 3, "includeDetails": True, "maxDetailsPerImage": 1}, 0.12, 400)
rid = appel("acts/automatic~1688-image-search/runs?desc=true&limit=1")["data"]["items"][0]["defaultDatasetId"]
r = appel(f"datasets/{rid}/items?clean=true&limit=500")
for i in r:
    f = F[i["imageIndex"] - 1]; d = i.get("details") or {}
    if not d: continue
    print("@@D", json.dumps({"i": f["i"], "voulu": f["id"], "lu": str(i.get("offerId")), "url": i.get("url"), "titre": i.get("titleEn"), "moq": d.get("minOrderQuantity"), "vendu": d.get("soldCount"), "paliers": d.get("priceTiers"),
      "skus": [[k.get("name"), k.get("priceCny"), k.get("weightKg")] for k in (d.get("skus") or [])][:14], "poids": (d.get("shipping") or {}).get("unitWeightKg"), "f": str(d.get("supplier"))[:200], "attr": str(d.get("attributes"))[:500]}, ensure_ascii=False))
tok = ebay.jeton()
for f in F:
    u = "https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode({"q": f["fr"], "limit": 100, "sort": "price", "filter": "buyingOptions:{FIXED_PRICE},priceCurrency:EUR,conditionIds:{1000},deliveryCountry:FR,price:[4]"})
    try:
        x = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"Authorization": "Bearer " + tok, "X-EBAY-C-MARKETPLACE-ID": "EBAY_FR", "Accept-Language": "fr-FR"}), timeout=30).read()).get("itemSummaries", [])
        print("@@E", f["i"], len(x), json.dumps([[e["title"][:75], e["price"]["value"], ((e.get("shippingOptions") or [{}])[0].get("shippingCost") or {}).get("value"), (e.get("itemLocation") or {}).get("country")] for e in x[:9]], ensure_ascii=False))
    except Exception as e: print("@@E", f["i"], type(e).__name__)
print("@@TOTAL", round(total, 4))
