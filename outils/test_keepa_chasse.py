"""Demande Amazon.fr de petites idees legeres (10 jetons par mot, deja payes). Lecture seule."""
import os, sys, statistics as S, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from denicheur import keepa
M=["patch cuir autocollant reparation canape","tampon confidentialite masquer adresse","bouton jean amovible sans couture","pince serre taille pantalon","rallonge soutien gorge","trousse medicaments enfant PAI","rouleau poils animaux reutilisable","poignee aide sortir voiture senior","gourde pilulier integre","body post operatoire chat","brosse douche long manche reservoir savon","vaporisateur parfum rechargeable voyage","patch reparation doudoune autocollant","ceinture homme cliquet sans trou","chaussettes antiderapantes chien","carte a gratter couple","tapis de lechage chien","couvercle silicone extensible alimentaire","semelle reduction pointure talon","protege talon chaussure","cordon lunettes femme","organisateur cable adhesif","filet moustiquaire reparation ruban","kit reparation lunettes","cache prise bebe securite","etiquette prenom thermocollante","tampon prenom vetement enfant","ramasse miettes bavoir silicone","brosse nettoyage bouteille gourde","brosse joint carrelage","crochet sac a main table","protege carnet de sante","pochette papier voiture","housse valise","sac compression sous vide voyage","peigne poux electrique","distributeur sac caca chien","anneau tique chien crochet","jeu de societe couple cartes","moule glace batonnet bebe","sachet lavage lingerie filet","boule de lavage anti poils machine","repose poignet souris ergonomique","tapis baignoire bebe thermometre"]
for q in M:
    try: d=keepa._lire_url("https://api.keepa.com/search",{"key":keepa.cle(),"domain":4,"type":"product","term":q,"stats":90,"history":0})
    except Exception as e: print("@@E",q,str(e)[:60]); time.sleep(5); continue
    P=[p for p in d.get("products") or [] if isinstance(p,dict)]
    R=[]
    for p in P:
        f=keepa._parser(p,4); R.append((p.get("monthlySold") or 0,f["prix_neuf"] or 0,p["asin"],(p.get("brand") or "")[:12],p.get("packageWeight") or 0,(p.get("title") or "")[:58]))
    R.sort(reverse=True); px=[r[1] for r in R if r[0]>=50 and r[1]]
    print("@@M",q,"| total",sum(r[0] for r in R),"| vendeurs>=50:",len(px),"| prix med",round(S.median(px),2) if px else None,"min",min(px) if px else None)
    for r in R[:4]: print("@@R   ",*r,sep=" | ")
print("@@T",d.get("tokensLeft"))
