"""BOUTIQUES ET PRODUITS QUI TOURNENT SUR EBAY (demande de David, 28/12/2026). Gratuit : API officielle eBay Browse.

 1. annonces neuves de vendeurs PRO, prix fixe, entre prix_min et prix_max (par catégorie, par mot ou par boutique) ;
 2. pour chacune : quantité vendue affichée par eBay (estimation) et date de mise en ligne -> rythme moyen de ventes sur 30 jours ;
 3. mémoire des compteurs (data/ebay/suivi.json) : dès le 2e relevé, ventes RÉELLES entre deux dates ;
 4. boutiques classées ; pour chaque produit, prix d'achat maximum pour gagner net_vise € après URSSAF.
Limites : une moyenne depuis la mise en ligne n'est pas « les 30 derniers jours » ; à confirmer dans « Étude de produits » eBay.
Garde-fou : details_max appels (quota eBay 5 000 par jour). Aucun service payant, aucune alerte Telegram.
Lancement : workflow « Outil eBay » (à la main). Réglages : config/ebay_boutiques.json"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
from denicheur import ebay  # noqa: E402

BASE = "https://api.ebay.com/buy/browse/v1/item"
DOSSIER = os.path.join(RACINE, "data/ebay")
# commission pro eBay.fr HT (repères 2026) ; le premier mot trouvé dans le chemin de catégorie gagne, sinon 9 %
TAUX = [("accessoires", 0.09), ("vêtements", 0.12), ("bijoux", 0.12), ("montres", 0.12), ("beauté", 0.12),
        ("informatique", 0.05), ("téléphonie", 0.05), ("image, son", 0.05), ("photo", 0.05), ("consoles", 0.05)]


def lire(chemin, defaut):
    try:
        with open(chemin, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def taux(categorie):
    c = (categorie or "").lower()
    return next((t for mot, t in TAUX if mot in c), 0.09)


def calcul(prix, categorie, cfg):
    """prix = total payé par le client (port compris). Rend l'argent qui reste AVANT achat du produit."""
    frais = (prix * (taux(categorie) + 0.0035) + 0.35 + cfg["insertion_ht"]) * (1 + cfg["tva_frais"])
    avant = prix - frais - cfg["port_vendeur"]
    cotis = prix * cfg["cotisations"]
    return {"frais_ebay": round(frais, 2), "cotisations": round(cotis, 2), "reste_avant_urssaf": round(avant, 2),
            "reste_apres_urssaf": round(avant - cotis, 2), "achat_max": round(avant - cotis - cfg["net_vise"], 2)}


class Api:
    def __init__(self, marche):
        self.tok, self.marche, self.appels, self.erreurs = ebay.jeton(), marche, 0, Counter()

    def get(self, url):
        for essai in range(3):
            self.appels += 1
            try:
                req = urllib.request.Request(url, headers={
                    "Authorization": f"Bearer {self.tok}", "X-EBAY-C-MARKETPLACE-ID": self.marche,
                    "Accept-Language": ebay.LANGUES.get(self.marche, "fr-FR")})
                with urllib.request.urlopen(req, timeout=30) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                corps = e.read().decode(errors="replace")
                try:
                    code = json.loads(corps)["errors"][0]["errorId"]
                except (ValueError, KeyError, IndexError):
                    code = ""
                if e.code >= 500 and essai < 2:
                    time.sleep(2)
                    continue
                self.erreurs[f"HTTP {e.code} {code} {corps[:120] if e.code != 404 else ''}".strip()] += 1
                return {"_erreur": code or e.code}
            except Exception as e:  # réseau
                if essai == 2:
                    self.erreurs[type(e).__name__] += 1
                    return {"_erreur": "reseau"}
                time.sleep(2)


def port(it):
    couts = [float(o["shippingCost"]["value"]) for o in it.get("shippingOptions", []) if o.get("shippingCost")]
    return min(couts) if couts else 0.0


def jours_depuis(date):
    try:
        d = datetime.fromisoformat(date.replace("Z", "+00:00"))
        return max((datetime.now(timezone.utc) - d).total_seconds() / 86400, 0.01)
    except (AttributeError, ValueError):
        return None


def rechercher(api, cfg, **quoi):
    devise = {"EBAY_GB": "GBP", "EBAY_US": "USD"}.get(cfg["marche"], "EUR")
    filtres = ["buyingOptions:{FIXED_PRICE}", "conditionIds:{1000}", "sellerAccountTypes:{BUSINESS}",
               f"price:[{cfg['prix_min']}..{cfg['prix_max']}]", f"priceCurrency:{devise}"]
    if quoi.get("boutique"):
        filtres.append("sellers:{%s}" % quoi["boutique"])
    p = {"limit": min(cfg["annonces_par_recherche"], 200), "filter": ",".join(filtres)}
    if quoi.get("cat"):
        p["category_ids"] = quoi["cat"]
    if quoi.get("mot"):
        p["q"] = quoi["mot"]
    r = api.get(f"{BASE}_summary/search?{urllib.parse.urlencode(p)}")
    return r.get("itemSummaries", [])


def detail(api, s):
    """Compteur de ventes. Annonce à variantes : on garde la plus forte variante (prudent), jamais la somme."""
    groupe = s.get("itemGroupHref")
    if groupe:
        r = api.get(groupe)
        items = r.get("items", [])
    else:
        r = api.get(f"{BASE}/{urllib.parse.quote(s['itemId'], safe='')}")
        items = [r] if r.get("itemId") else []
    meilleur = None
    for it in items:
        for d in it.get("estimatedAvailabilities", []):
            v = d.get("estimatedSoldQuantity")
            if v is not None and (meilleur is None or v > meilleur[0]):
                meilleur = (v, it)
    if not meilleur:
        return None
    v, it = meilleur
    cree = it.get("itemCreationDate") or s.get("itemCreationDate")
    prix = float((it.get("price") or s["price"])["value"])
    return {"id": s.get("legacyItemId") or s["itemId"], "titre": s["title"], "url": s.get("itemWebUrl", "").split("?")[0],
            "prix": prix, "port": port(it) or port(s), "vendus": v, "cree": cree, "age_j": jours_depuis(cree),
            "categorie": it.get("categoryPath", ""), "marque": it.get("brand", ""), "variantes": bool(groupe),
            "vendeur": s["seller"].get("username", ""), "avis": s["seller"].get("feedbackScore", 0),
            "note": s["seller"].get("feedbackPercentage", ""), "pays": s.get("itemLocation", {}).get("country", ""),
            "image": s.get("image", {}).get("imageUrl", "")}


RISQUES = [("dépollution interdite", ("downpipe", "defap", "suppression fap", "suppression egr", "decata")),
           ("vente réglementée", ("r32", "r410", "r134", "réfrigérant", "ivomec", "evomec", "ivermect", "fusil", "couteau", "laser", "vapot")),
           ("batterie / produit dangereux", ("batterie", "lithium", "résine", "aérosol"))]
GENERIQUE = ("", "sans marque", "senza marca", "generi", "généri", "markenlos", "unbranded", "qualité oe", "non applicable", "n/a", "aucune", "does not apply")


def alertes(d):
    t = (d["titre"] + " " + d["marque"]).lower()
    a = [nom for nom, mots in RISQUES if any(m in t for m in mots)]
    m = d["marque"].lower().strip(" -")
    if m and not any(g and g in m for g in GENERIQUE):
        a.append("marque " + d["marque"])
    return a


def main():
    cfg = lire(os.path.join(RACINE, "config/ebay_boutiques.json"), {})
    for cle, env in (("mots", "EBAY_MOTS"), ("boutiques", "EBAY_BOUTIQUES")):
        if os.environ.get(env, "").strip():
            cfg[cle] = [x.strip() for x in os.environ[env].split(",") if x.strip()]
    if os.environ.get("EBAY_PRIX_MIN", "").strip():
        cfg["prix_min"] = float(os.environ["EBAY_PRIX_MIN"])
    if os.environ.get("EBAY_DETAILS_MAX", "").strip():
        cfg["details_max"] = int(os.environ["EBAY_DETAILS_MAX"])
    api = Api(cfg["marche"])
    if cfg["boutiques"]:
        recherches = [("Boutique " + b, {"boutique": b, "cat": c}) for b in cfg["boutiques"] for c in cfg["categories"].values()]
    elif cfg["mots"]:
        recherches = [(m, {"mot": m}) for m in cfg["mots"]]
    else:
        voulues = [x.strip().lower() for x in os.environ.get("EBAY_CATEGORIES", "").split(",") if x.strip()]
        recherches = [(n, {"cat": c}) for n, c in cfg["categories"].items() if not voulues or any(v in n.lower() for v in voulues)]
    vus, sources, listes = {}, {}, []
    for nom, quoi in recherches:
        trouves = rechercher(api, cfg, **quoi)
        sources[nom] = sources.get(nom, 0) + len(trouves)
        listes.append([s for s in trouves if s.get("price") and s.get("seller")])
    # une annonce de chaque recherche à tour de rôle : si le plafond d'appels est atteint, aucune catégorie n'est sacrifiée
    for rang in range(max(map(len, listes), default=0)):
        for l in listes:
            if rang < len(l):
                vus.setdefault(l[rang].get("legacyItemId") or l[rang]["itemId"], l[rang])
    print("Annonces par recherche :", sources)
    with ThreadPoolExecutor(8) as ex:
        details = [d for d in ex.map(lambda s: detail(api, s), list(vus.values())[:cfg["details_max"]]) if d]

    maintenant = datetime.now(timezone.utc).isoformat(timespec="minutes")
    suivi = lire(os.path.join(DOSSIER, "suivi.json"), {})
    for d in details:
        releves = suivi.setdefault(d["id"], [])
        if releves:
            anciens = [r for r in releves if 0.8 <= jours_depuis(r[0]) <= 30]
            if anciens:
                d["ventes_mesurees"] = max(d["vendus"] - anciens[0][1], 0)
                d["mesure_jours"] = round(jours_depuis(anciens[0][0]), 1)
        releves.append([maintenant, d["vendus"]])
        del releves[:-40]
        d["rythme_30j"] = round(d["vendus"] / max(d["age_j"], 30) * 30, 1) if d["age_j"] else None
        d["total"] = round(d["prix"] + d["port"], 2)
        d.update(calcul(d["total"], d["categorie"], cfg))
        d["alertes"] = alertes(d)
        d["releve"] = maintenant
    gardes = [d for d in details if d["vendus"] >= cfg["ventes_min"] and d["rythme_30j"] and d["age_j"] >= cfg["age_min_jours"]
              and d["prix"] >= cfg["prix_min"]]
    if os.environ.get("EBAY_COMPLETER", "") == "true":  # ajoute ce relevé aux produits des dernières 48 h
        connus = {d["id"] for d in details}
        for d in lire(os.path.join(DOSSIER, "resultats.json"), {}).get("produits", []):
            if d["id"] not in connus and d["prix"] >= cfg["prix_min"] and jours_depuis(d.get("releve") or maintenant) < 2:
                gardes.append({**d, "alertes": alertes(d), "releve": d.get("releve") or maintenant})
    gardes.sort(key=lambda d: -d["rythme_30j"])
    parv = defaultdict(list)
    for d in gardes:
        parv[d["vendeur"]].append(d)
    boutiques = sorted(({"vendeur": v, "avis": l[0]["avis"], "note": l[0]["note"], "pays": l[0]["pays"], "produits_qui_tournent": len(l),
                         "rythme_30j": round(sum(x["rythme_30j"] for x in l), 1),
                         "ca_30j_estime": round(sum(x["rythme_30j"] * x["prix"] for x in l))} for v, l in parv.items()),
                       key=lambda b: -b["ca_30j_estime"])
    os.makedirs(DOSSIER, exist_ok=True)
    bilan = {"date": maintenant, "marche": cfg["marche"], "reglages": {k: v for k, v in cfg.items() if k != "categories"},
             "recherches": sources, "annonces": len(vus), "avec_compteur": len(details), "gardes": len(gardes),
             "appels_api": api.appels, "erreurs": dict(api.erreurs.most_common(8)), "boutiques": boutiques[:80], "produits": gardes[:1000]}
    with open(os.path.join(DOSSIER, "suivi.json"), "w", encoding="utf-8") as f:
        json.dump(suivi, f, separators=(",", ":"))
    with open(os.path.join(DOSSIER, "resultats.json"), "w", encoding="utf-8") as f:
        json.dump(bilan, f, ensure_ascii=False, indent=1)
    print({k: bilan[k] for k in ("annonces", "avec_compteur", "gardes", "appels_api", "erreurs")})
    for d in gardes[:25]:
        print(d["rythme_30j"], d["vendus"], round(d["age_j"]), d["total"], d["achat_max"], d["vendeur"], d["pays"], d["titre"][:70])


if __name__ == "__main__":
    main()
