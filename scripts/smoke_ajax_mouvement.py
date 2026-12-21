import json
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Item, db

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

# Trouver un item non archive
with app.app_context():
    item = Item.query.filter(Item.archive.is_(False)).first()
    item_id = item.id
    qte_avant = item.quantite
    print(f"Item teste #{item_id} ({item.nom[:30]}), quantite = {qte_avant}")

# 1. POST +1 avec Accept: application/json -> doit renvoyer du JSON
print("\n--- POST mouvement avec Accept JSON ---")
r = c.post(
    f"/items/{item_id}/mouvement",
    data={"delta": "1"},
    headers={"Accept": "application/json"},
)
print(f"Status : {r.status_code} (attendu 200, pas 302)")
print(f"Content-Type : {r.headers.get('Content-Type')}")
data = json.loads(r.get_data(as_text=True))
print(f"Reponse : {data}")
print(f"ok = {data.get('ok')} (attendu True)")
print(f"quantite = {data.get('quantite')} (attendu {qte_avant + 1})")
print(f"statut, label, color : {data.get('statut')}, {data.get('statut_label')}, {data.get('statut_color')}")

# 2. POST -100 (devrait echouer car negatif)
print("\n--- POST -100 (negatif) ---")
r = c.post(
    f"/items/{item_id}/mouvement",
    data={"delta": "-100"},
    headers={"Accept": "application/json"},
)
print(f"Status : {r.status_code} (attendu 400)")
data = json.loads(r.get_data(as_text=True))
print(f"ok = {data.get('ok')} (attendu False)")
print(f"error contient 'negatif' : {'négatif' in data.get('error', '')}")

# 3. POST sans Accept JSON -> retombe sur le redirect
print("\n--- POST sans Accept JSON ---")
r = c.post(f"/items/{item_id}/mouvement", data={"delta": "-1"})
print(f"Status : {r.status_code} (attendu 302)")
print(f"Location : {r.headers.get('Location')}")

# 4. Verifier que la page liste contient les hooks JS
print("\n--- Verification template ---")
r = c.get("/items/")
html = r.get_data(as_text=True)
for hook in ("js-item-card", "js-item-quantite", "js-item-statut-badge", "toast-container"):
    print(f"  Hook '{hook}' present : {hook in html}")
cle = "fetch(action"
print(f"  Script de fetch present : {cle in html}")
