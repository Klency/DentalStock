import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Fournisseur, Item, db
from routes.commandes import _construire_html, _formater_ligne

app = create_app()

# Test du formatage texte
print("--- Format texte ---")
avec_ref = {"reference": "REF123", "nom": "Gants nitrile M", "unite": "boîte"}
sans_ref = {"reference": "", "nom": "Drap examen", "unite": "rouleau"}
print(repr(_formater_ligne(avec_ref, 10)))
print(repr(_formater_ligne(sans_ref, 5)))

# Test du HTML
print("\n--- HTML genere ---")
corps = (
    "Bonjour,\n"
    "\n"
    "Voici la commande :\n"
    "\n"
    + _formater_ligne(avec_ref, 10) + "\n"
    + _formater_ligne(sans_ref, 5) + "\n"
    "\n"
    "Cordialement,"
)
html = _construire_html(corps)
print(html)

print("\n--- Verifications ---")
print(f"<strong>REF123 : 10 boite</strong> dans HTML : {'<strong>REF123 : 10 boîte</strong>' in html}")
print(f"Nom de l'item dans [ ]                       : {'[Gants nitrile M]' in html}")
print(f"Item sans reference non bolde (juste echape) : {'Drap examen : 5 rouleau' in html}")
print(f"Pas de <strong> sur l'item sans ref          : {'<strong>Drap examen' not in html}")

# Test du preview rendu (verifie que le JS et la generation initiale sont coherents)
print("\n--- Preview server-side ---")
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    # Trouver un fournisseur avec items en sous-stock
    cible = None
    for f in Fournisseur.query.all():
        items = [a.item for a in f.associations if a.is_default and a.item.quantite <= a.item.stock_min and not a.item.archive]
        if items:
            cible = f
            cible_items = items
            break
    fid = cible.id

r = c.get(f"/commandes/fournisseur/{fid}")
html_page = r.get_data(as_text=True)
print(f"GET preview : {r.status_code}")

import re
m = re.search(r'<textarea[^>]*id="corps"[^>]*>(.*?)</textarea>', html_page, re.DOTALL)
if m:
    corps_preview = m.group(1)
    print("Lignes d'items dans le preview :")
    for l in corps_preview.split("\n"):
        if l.strip().startswith("-"):
            print(f"   {l}")

print("\nFormat ' [Nom]' present dans preview :", "  [" in corps_preview)
