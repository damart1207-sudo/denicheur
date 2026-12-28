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

P = [{'i': 24, 'n': 'Porte-casquettes mural pour 10 casquettes (adhésif ou vis), vendu par ', 'lien': 'https://beste-store.net/products/hat-organizer-gift-for-cap-lovers-easy-install-wall-hat-rack', 'en': 'cap rack wall mounted 10 hats', 'fr': 'porte casquettes mural'}, {'i': 29, 'n': 'Bracelet réveil vibrant (réveil silencieux au poignet, 3 alarmes, sans', 'lien': 'https://aubeofficiel.fr/products/bracelet-reveil-vibrant', 'en': 'vibrating alarm bracelet silent wake', 'fr': 'bracelet réveil vibrant'}, {'i': 33, 'n': "Set d'ustensiles de cuisine en bois d'acacia (4 pièces : louche, spatu", 'lien': 'https://maisonacre.com/products/set-ustensiles-acacia', 'en': 'acacia wood kitchen utensil set 4pcs', 'fr': 'ustensiles cuisine acacia set'}, {'i': 35, 'n': 'Peignoir de séchage pour chien (microfibre, velcro, 5 tailles)', 'lien': 'https://www.amazon.fr/dp/B0CSD7NS6V', 'en': 'dog bathrobe microfiber drying', 'fr': 'peignoir chien microfibre'}, {'i': 37, 'n': "Livres de coloriage magique à l'eau (lot de 8 carnets + 2 stylos), 3 a", 'lien': 'https://korlem.com/products/colorme', 'en': 'water coloring book magic kids set pen', 'fr': 'livre coloriage eau magique lot'}, {'i': 38, 'n': 'Support de tablette pour appui-tête de voiture (bras réglable, rotatio', 'lien': 'https://www.amazon.fr/dp/B07WFV88NF', 'en': 'car headrest tablet holder 360', 'fr': 'support tablette appui tete voiture'}, {'i': 39, 'n': 'Serviette de séchage voiture 60 × 90 cm à boucles torsadées (1 200 g/m', 'lien': 'https://bezkropli.pl/products/recznik-bezkropli', 'en': 'car drying towel twisted loop 60x90 1200gsm', 'fr': 'serviette séchage voiture 60x90'}, {'i': 40, 'n': 'Lampe frontale LED rechargeable à détecteur de geste, bandeau COB gran', 'lien': 'https://roveliabrand.com/products/linterna-frontal-led-compra-2-llevate-1', 'en': 'COB headlamp rechargeable wave sensor', 'fr': 'lampe frontale COB rechargeable détecteur'}, {'i': 41, 'n': 'Fouet à pression semi-automatique en inox (lot de 2 tailles : 25 et 30', 'lien': 'https://lilleget.com/products/lilleget-batteur-semi-automatique', 'en': 'semi automatic whisk stainless steel hand push', 'fr': 'fouet semi automatique inox'}, {'i': 42, 'n': 'Support de téléphone 360° qui suit la personne tout seul (sans appli, ', 'lien': 'https://curryn.com/products/mk87i', 'en': 'auto face tracking phone holder 360 gimbal', 'fr': 'support téléphone 360 suivi automatique visage'}, {'i': 45, 'n': "Pinces enfile-couette à accrocher en haut d'une porte (mettre sa houss", 'lien': 'https://hopoli.com/products/enfile-couette-hopoli', 'en': 'duvet cover changing clip door helper', 'fr': 'pince enfile couette'}, {'i': 49, 'n': 'Boîte à pharmacie familiale (boîte transparente à 2 étages, couvercle,', 'lien': 'https://www.amazon.fr/dp/B0FZHZJHY4', 'en': 'medicine storage box family 2 layer transparent', 'fr': 'boite à pharmacie rangement 2 étages'}, {'i': 50, 'n': 'Kit « daim comme neuf » : gomme à daim + brosse 2 en 1 (baskets, chaus', 'lien': 'https://www.amazon.fr/dp/B0GVZCP7H5', 'en': 'suede cleaning eraser brush set', 'fr': 'gomme daim brosse kit'}, {'i': 51, 'n': 'Gant de toilettage en silicone pour chien et chat (vendu par 2 : main ', 'lien': 'https://www.amazon.fr/dp/B07DNBM168', 'en': 'pet grooming glove silicone pair', 'fr': 'gant toilettage chien chat'}, {'i': 56, 'n': 'Bonnet de nuit long en vraie soie de mûrier (19 mommes, élastique régl', 'lien': 'https://ikaare.com/products/bonnet-de-nuit-long-soie', 'en': 'mulberry silk bonnet long hair sleep', 'fr': 'bonnet nuit soie mûrier'}, {'i': 58, 'n': 'Bracelets sport en silicone compatibles Apple Watch, lot de 4 couleurs', 'lien': 'https://quickz-it.de/products/swim-sportliches-silikonarmband', 'en': 'silicone sport band apple watch 4 pack', 'fr': 'bracelet silicone apple watch lot'}, {'i': 61, 'n': "Protège-pieds de chaise en silicone avec feutre (lot de 16, s'enfilent", 'lien': 'https://www.amazon.fr/dp/B09TZYS4VS', 'en': 'silicone chair leg covers felt 16pcs', 'fr': 'protège pieds chaise silicone feutre 16'}, {'i': 63, 'n': 'Crochets à ventouse à vis en inox, sans perçage (lot de 4 : salle de b', 'lien': 'https://zomesi.com/products/agarri', 'en': 'vacuum suction cup hook stainless steel no drill', 'fr': 'crochet ventouse inox sans perçage lot'}, {'i': 64, 'n': 'Peluche lestée à longs bras (panda 30/40 cm, billes de lestage), pour ', 'lien': 'https://misioterapia.pl/products/ciezkomisie', 'en': 'weighted panda plush long arms', 'fr': 'peluche lestée panda'}, {'i': 65, 'n': 'Coupe-batterie en cuivre à molette (borne négative, 12/24 V) — « la vo', 'lien': 'https://palamot.com/products/interruttore-batteria-auto-rame', 'en': 'battery disconnect switch brass knob top post', 'fr': 'coupe batterie voiture molette'}, {'i': 66, 'n': "Bande d'étanchéité adhésive pour joint de baignoire, douche et évier (", 'lien': 'https://www.amazon.fr/dp/B08XYQ6GZH', 'en': 'bathtub sealing tape self adhesive caulk strip', 'fr': 'bande étanchéité baignoire adhésive'}, {'i': 69, 'n': 'Pilulier semainier 21 cases (matin, midi, soir), à vendre seul ou en k', 'lien': 'https://visiovance.com', 'en': 'pill organizer 21 compartments weekly', 'fr': 'pilulier semainier 21 cases'}, {'i': 71, 'n': "Porte-cartes anti-RFID + carte traceur qui se retrouve avec l'appli « ", 'lien': 'https://aitavia.com/products/protege-carte-sans-contact-et-localisation', 'en': 'rfid card holder with find my tracker card', 'fr': 'porte cartes traceur find my'}, {'i': 79, 'n': 'Pochette « bouche-fente » entre le siège et la console de voiture (lot', 'lien': 'https://fr.aliexpress.com/item/1005009800425890.html', 'en': 'car seat gap filler organizer pocket 2pcs', 'fr': 'rangement fente siège voiture lot 2'}, {'i': 81, 'n': 'Kit clicker de dressage pour chien (2 clickers à dragonne + guide « 7 ', 'lien': 'https://www.amazon.fr/s?k=clicker+chien', 'en': 'dog training clicker wrist strap 2pcs', 'fr': 'clicker chien lot'}, {'i': 82, 'n': 'Panier chat en corde tressée (lit + griffoir)', 'lien': 'https://www.aliexpress.us/item/3256812931125693.html', 'en': 'handwoven cotton rope cat basket bed', 'fr': 'panier chat corde tressée'}, {'i': 85, 'n': 'Sacoche de vélo 3 en 1 (sac à dos)', 'lien': 'https://www.aliexpress.us/item/3256806990311332.html', 'en': 'bike pannier backpack convertible waterproof', 'fr': 'sacoche vélo sac à dos convertible'}, {'i': 86, 'n': 'Kit pompons « animaux 3D » pour enfants 5 ans et + (cartes autocollant', 'lien': 'https://kiddo-world.pl/products/pom-pom-kit', 'en': 'pom pom sticker craft kit kids animals', 'fr': 'kit pompons enfant animaux autocollant'}, {'i': 87, 'n': 'Chiffons de séchage pour douche XL 40 × 60 (microfibre « miroir », lot', 'lien': 'https://cleanovate-shop.de/products/xl-trockentuch', 'en': 'microfiber cleaning cloth glass 40x60', 'fr': 'chiffon microfibre vitre 40x60 lot'}, {'i': 88, 'n': 'Chaussettes mi-hautes en viscose de bambou à bord qui ne serre pas (lo', 'lien': 'https://alessio-underwear.com/products/chaussettes-mi-hautes-alessio-en-bambou-premium', 'en': 'bamboo socks non binding loose top 6 pairs', 'fr': 'chaussettes bambou sans compression lot 6'}, {'i': 120, 'n': 'Veilleuses LED sans fil à détecteur de mouvement, rechargeables USB-C,', 'lien': 'https://fr.aliexpress.com/item/1005005588986583.html', 'en': 'motion sensor night light rechargeable magnetic 4pcs', 'fr': 'veilleuse détecteur mouvement rechargeable lot 4'}, {'i': 121, 'n': 'Brosse microfibre longue et fine pour radiateurs et dessous de meubles', 'lien': 'https://fr.aliexpress.com/item/1005010044087008.html', 'en': 'radiator cleaning brush long microfiber', 'fr': 'brosse radiateur longue microfibre'}, {'i': 127, 'n': 'Ceinture fine femme, boucle dorée (duo noir + camel)', 'lien': 'https://rosevea.com/products/thin-leather-belt', 'en': 'women thin leather belt gold buckle', 'fr': 'ceinture fine femme boucle dorée'}, {'i': 129, 'n': 'Lunettes-lampe frontale LED à détecteur de mouvement (rechargeables US', 'lien': 'https://corzen.ch/products/corzen-lux-lunettes-led', 'en': 'led glasses headlamp motion sensor rechargeable', 'fr': 'lunettes lampe led rechargeable'}, {'i': 133, 'n': 'Chaussettes antidérapantes « grip » pour le foot et le basket (lot de ', 'lien': 'https://flairfutbol.com/products/jiyu-grip-socks-1', 'en': 'football grip socks anti slip 5 pairs', 'fr': 'chaussettes antidérapantes football lot'}, {'i': 140, 'n': 'Peigne démêloir double face pour petit chien et chat (lot de 2)', 'lien': 'https://www.amazon.fr/dp/B08JHTC1LY', 'en': 'pet dematting comb double sided', 'fr': 'peigne démêloir chien double face'}, {'i': 143, 'n': 'Mini scelleuse de sachets rechargeable 2 en 1 (soude et coupe, aimanté', 'lien': 'https://www.amazon.fr/dp/B0G2SW39BX', 'en': 'mini bag sealer 2 in 1 rechargeable cutter', 'fr': 'mini scelleuse sachet rechargeable'}, {'i': 144, 'n': 'Chiffons « magiques » pour vitres sans traces (lot de 10, épais)', 'lien': 'https://maison-orbaal.com/products/5-magic-chiffons-5-offerts-ab1', 'en': 'magic glass cleaning cloth streak free 10pcs', 'fr': 'chiffon magique vitre sans trace lot 10'}, {'i': 147, 'n': 'Canne-siège pliante en aluminium (la canne qui se déplie en petit tabo', 'lien': 'https://maryling77.com/products/stick-with-seat', 'en': 'folding cane seat aluminum walking stick stool', 'fr': 'canne siège pliante'}, {'i': 149, 'n': 'Crochets à vis adhésifs transparents sans perçage 6 × 6 cm (lot de 40)', 'lien': 'https://timberow.com/products/naadloze-schroef-1', 'en': 'transparent adhesive screw hooks no drill 6x6', 'fr': 'crochet adhésif transparent vis sans perçage lot'}, {'i': 150, 'n': 'Lime à ongles électrique automatique (on glisse le doigt, elle ponce s', 'lien': 'https://sapphires01.com/products/universal-automatic-fingernail-grinder', 'en': 'automatic electric nail grinder', 'fr': 'lime ongles électrique automatique'}, {'i': 155, 'n': 'Cintre multi-pantalons rétractable (5 barres, pliable)', 'lien': 'https://shopmoderny.com/products/multi-functional-pants-rack', 'en': 'multi layer pants hanger foldable', 'fr': 'cintre multi pantalons pliable'}, {'i': 156, 'n': 'Tapis de propreté lavable pour chiot (lot de 2)', 'lien': 'https://www.amazon.fr/dp/B0BY2BJFC1', 'en': 'washable puppy pee pad reusable 2pcs', 'fr': 'tapis chiot lavable lot 2'}, {'i': 174, 'n': 'Support sèche-cheveux mains libres à ventouse (bras rotatif 360°, sans', 'lien': 'https://eclire.com/products/ack-zndx', 'en': 'hair dryer holder suction cup hands free', 'fr': 'support sèche cheveux ventouse mains libres'}]
import base64, io, sys, subprocess
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pillow"], check=False)
from PIL import Image, ImageDraw
sys.path.insert(0, "."); from denicheur import ebay
for p in P:
    m = re.match(r"(https://[^/]+/products/[^/?#]+)", p["lien"])
    p["ph"] = []
    if m and "amazon" not in p["lien"]:
        try: p["ph"] = [x["src"] for x in json.loads(page(m[1] + ".json"))["product"]["images"][:2]]
        except Exception: pass
sans = [p for p in P if not p["ph"]]
print("sans photo boutique:", [p["i"] for p in sans])
for k in range(0, len(sans), 12):
    lot = sans[k:k+12]
    for it in relire("optiforge~aliexpress-search-scraper", 1 if k == 0 else 0):
        for p in lot:
            if it.get("search_query") == p["en"]:
                p.setdefault("ali", []).append([it.get("title", "")[:70], it.get("price"), it.get("sold"), it.get("rating"), it.get("url")])
                if len(p["ph"]) < 2 and it.get("image"): p["ph"].append(it["image"])
photos = {u: p for p in P for u in p["ph"]}
for it in relire("automation-lab~1688-image-search-scraper"):
    p = photos.get(it.get("queryImageUrl"))
    if p is None: print("photo inconnue", str(it.get("queryImageUrl"))[:80]); continue
    if it["offerId"] not in [o["id"] for o in p.setdefault("off", [])]:
        p["off"].append({"id": it["offerId"], "cny": it.get("priceCny"), "usd": it.get("priceUsd"), "v": it.get("soldCount"), "moq": it.get("moq"), "sim": it.get("similarityScore"), "ans": it.get("supplierYears"), "note": it.get("supplierScore"), "usine": it.get("isManufacturer"), "rep": it.get("repurchaseRate"), "t": it.get("title"), "img": it.get("imageUrl"), "q": p["ph"].index(it["queryImageUrl"])})
try: tok = ebay.jeton()
except Exception as e: tok = None; print("ebay", type(e).__name__)
for p in P:
    if tok:
        try:
            prix, ex = ebay.chercher(tok, p["fr"], neuf=True, livrable_fr=True); prix.sort()
            p["ebay"] = {"n": len(prix), "min": prix[:1], "q1": prix[len(prix)//4:len(prix)//4+1], "med": prix[len(prix)//2:len(prix)//2+1], "ex": [[e["titre"][:60], e["prix"]] for e in ex]}
        except Exception as e: p["ebay"] = type(e).__name__
    p["off"] = sorted(p.get("off", []), key=lambda o: -(o["sim"] or 0))[:6]
    print("@@P", json.dumps(p, ensure_ascii=False))
def img(u):
    try: return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())).convert("RGB").resize((150, 150))
    except Exception: return Image.new("RGB", (150, 150), "red")
for k in range(0, len(P), 6):
    lot = P[k:k+6]; pl = Image.new("RGB", (1200, 170 * len(lot)), "white"); d = ImageDraw.Draw(pl)
    for y, p in enumerate(lot):
        for x, u in enumerate(p["ph"][:2] + [o["img"] for o in p["off"]]): pl.paste(img(u), (150 * x, 170 * y + 15))
        d.text((3, 170 * y + 2), str(p["i"]) + "   |  2 photos produit, puis offres 1688 : " + "  ".join(str(o["cny"]) + "y/v" + str(o["v"]) for o in p["off"]), fill="black")
    b = io.BytesIO(); pl.save(b, "JPEG", quality=72); t = base64.b64encode(b.getvalue()).decode()
    for z in range(0, len(t), 3000): print("@@IMG%02d" % (k // 6), t[z:z+3000])
print("@@TOTAL", round(total, 4))
