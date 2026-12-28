"""Etat du compte Keepa (gratuit) : message exact de l'API, sans jamais afficher la cle."""
import os, sys, gzip, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from denicheur import keepa
k = keepa.cle()
print("@@S cle presente", bool(k), "longueur", len(k))
def lire(r):
    b = r.read()
    if b[:2] == b"\x1f\x8b": b = gzip.decompress(b)
    return b.decode("utf-8", "replace").replace(k, "***")[:500]
for ch in ("token?key=" + k, "product?key=" + k + "&domain=4&asin=B0DNJG7V2N&stats=90&history=0"):
    nom = ch.split("?")[0]
    try:
        with urllib.request.urlopen(urllib.request.Request("https://api.keepa.com/" + ch, headers={"Accept-Encoding": "gzip"}), timeout=40) as r:
            print("@@S", nom, r.status, lire(r))
    except urllib.error.HTTPError as e:
        print("@@S", nom, e.code, lire(e))
