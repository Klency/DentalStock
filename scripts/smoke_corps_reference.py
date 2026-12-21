import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Item, Fournisseur, db

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

# Trouver un fournisseur qui a au moins un item en sous-stock
with app.app_context():
    cible = None
    for f in Fournisseur.query.all():
        items = [a.item for a in f.associations
                 if a.is_default and a.item.quantite <= a.item.stock_min and not a.item.archive]
        if items:
            cible = f
            cible_items = items
            break
    if not cible:
        print("Aucun fournisseur avec items a commander.")
        sys.exit(0)

    print(f"Fournisseur : {cible.nom}")

    # S'assurer qu'au moins un des items a une reference, l'autre non
    items_concernes = cible_items[:2] if len(cible_items) >= 2 else cible_items
    if items_concernes:
        items_concernes[0].reference = "TEST-REF-001"
    if len(items_concernes) > 1:
        items_concernes[1].reference = None
    db.session.commit()

    fid = cible.id
    items_ids = [i.id for i in items_concernes]

# GET preview
r = c.get(f"/commandes/fournisseur/{fid}")
html = r.get_data(as_text=True)
print(f"\nGET preview : {r.status_code}")

# Extraire le corps du textarea
import re
m = re.search(r'<textarea[^>]*id="corps"[^>]*>(.*?)</textarea>', html, re.DOTALL)
if m:
    corps = m.group(1)
    print("\n--- Corps du mail genere par le serveur ---")
    for ligne in corps.split("\n"):
        if ligne.strip().startswith("-"):
            print(f"  {ligne}")
else:
    print("Pas de textarea trouve")

# Verifier le format
print("\n--- Verifications ---")
print(f"Contient 'TEST-REF-001 - ' en debut de ligne : {'  - TEST-REF-001 - ' in corps}")
# Item sans reference : pas de ' - ' superflu apres le tiret de puce
print(f"Item sans reference : format simple OK : {bool(re.search(r'^  - [A-Z]', corps, re.MULTILINE))}")

# Verifier que items_data dans le JS inclut bien la reference
print(f"\nITEMS_DATA inclut 'reference' : {'\"reference\"' in html}")
print(f"JS ligneItem utilise prefix     : {'d.reference + ' in html}")
