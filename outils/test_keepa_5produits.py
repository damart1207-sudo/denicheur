"""5 produits vus sur Amazon.fr par Keepa (jetons deja compris dans l'abonnement, 10 par recherche). Lecture seule."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from denicheur import keepa
R = {"seche": ["support seche cheveux ventouse", "support seche cheveux mains libres"],
     "lunettes": ["lampe frontale lunettes led rechargeable", "lunettes lampe led detecteur bricolage peche"],
     "suivi": ["support telephone suivi automatique visage", "trepied suivi visage 360"],
     "veilleuse": ["veilleuse led detecteur de mouvement rechargeable lot", "lampe placard led detecteur mouvement sans fil lot de 4"],
     "fouet": ["fouet semi automatique inox", "fouet rotatif a pression"]}
t = keepa._lire_url("https://api.keepa.com/token", {"key": keepa.cle()})
print("@@T cle du site:", keepa.cle().endswith("h4bn"), "jetons", t.get("tokensLeft"))
for k, qs in R.items():
    vus = set()
    for q in qs:
        try:
            d = keepa._lire_url("https://api.keepa.com/search", {"key": keepa.cle(), "domain": 4, "type": "product", "term": q, "stats": 90, "history": 0})
        except Exception as e:
            print("@@ERR", k, type(e).__name__, str(e)[:80]); continue
        for p in d.get("products") or []:
            if not isinstance(p, dict) or p.get("asin") in vus: continue
            vus.add(p.get("asin")); f = keepa._parser(p, 4)
            print("@@K", k, f["asin"], "prix", f["prix_neuf"], "moy90", f["moyenne_90j"], "min90", f["plus_bas_90j"], "rang", f["rang_ventes"],
                  "chutes30", f["chutes_rang_30j"], "vendus_mois", p.get("monthlySold"), "|", (p.get("title") or "")[:110])
        print("@@J", k, q, "consommes", d.get("tokensConsumed"), "restants", d.get("tokensLeft"))
