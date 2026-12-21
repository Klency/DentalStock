"""Verifie que le href mailto utilise du %20 et pas du + pour les espaces."""
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Fournisseur

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

# Trouver un fournisseur qui a des items en sous-stock
with app.app_context():
    cible = None
    for f in Fournisseur.query.all():
        items_a_cmd = [a.item for a in f.associations
                       if a.is_default and a.item.quantite <= a.item.stock_min and not a.item.archive]
        if items_a_cmd:
            cible = f
            break
    if not cible:
        print("Aucun fournisseur avec items en sous-stock. Skip.")
        sys.exit(0)
    print(f"Fournisseur test : {cible.nom} (#{cible.id})")
    fid = cible.id

r = c.get(f"/commandes/fournisseur/{fid}")
html = r.get_data(as_text=True)
print(f"GET preview : {r.status_code}")
print("Utilise encodeURIComponent       :", "encodeURIComponent(sujetInput.value)" in html)
print("N'utilise plus URLSearchParams   :", "new URLSearchParams" not in html)
print("Commentaire RFC 6068 present     :", "RFC 6068" in html)
