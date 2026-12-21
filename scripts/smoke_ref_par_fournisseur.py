import json
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Fournisseur, Item, ItemFournisseur, db
from sqlalchemy import inspect

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

# 1. Migration : verifier que la colonne reference existe sur item_fournisseur
with app.app_context():
    cols = {col["name"] for col in inspect(db.engine).get_columns("item_fournisseur")}
    print(f"Migration item_fournisseur.reference : {'reference' in cols}")

# 2. Creer un item avec 2 fournisseurs et des references differentes
with app.app_context():
    fs = Fournisseur.query.limit(2).all()
    if len(fs) < 2:
        print("Besoin de 2 fournisseurs au moins.")
        sys.exit(1)
    f1, f2 = fs
    print(f"Test avec fournisseurs : {f1.nom} (#{f1.id}) et {f2.nom} (#{f2.id})")

# Creer l'item via le formulaire
r = c.post("/items/nouveau", data={
    "nom": "TEST_ITEM_REF_MULTI",
    "quantite": "5",
    "stock_min": "5",
    "stock_max": "20",
    "unite": "unité",
    "fournisseur_ids": [str(f1.id), str(f2.id)],
    "fournisseur_defaut": str(f1.id),
    "references_json": json.dumps({
        str(f1.id): "REF-A-001",
        str(f2.id): "REF-B-999",
    }),
}, follow_redirects=True)
print(f"\nPOST /items/nouveau : {r.status_code}")

# Verifier en base
with app.app_context():
    item = Item.query.filter_by(nom="TEST_ITEM_REF_MULTI").first()
    print(f"Item cree : #{item.id}")
    print(f"  item.reference (defaut) = {item.reference!r}")
    print(f"  item.reference_pour({f1.id}) = {item.reference_pour(f1.id)!r}")
    print(f"  item.reference_pour({f2.id}) = {item.reference_pour(f2.id)!r}")
    print(f"  references_par_fournisseur = {item.references_par_fournisseur}")
    item_id = item.id

# 3. Verifier que la page d'edition expose bien les bonnes references
r = c.get(f"/items/{item_id}/editer")
html = r.get_data(as_text=True)
print(f"\nGET /items/{item_id}/editer : {r.status_code}")
print(f"Contient ref-supplier-picker : {'ref-supplier-picker' in html}")
print(f"Contient REF-A-001 dans JSON : {'REF-A-001' in html}")
print(f"Contient REF-B-999 dans JSON : {'REF-B-999' in html}")

# 4. Modifier les references et verifier la persistance
r = c.post(f"/items/{item_id}/editer", data={
    "nom": "TEST_ITEM_REF_MULTI",
    "quantite": "5",
    "stock_min": "5",
    "stock_max": "20",
    "unite": "unité",
    "fournisseur_ids": [str(f1.id), str(f2.id)],
    "fournisseur_defaut": str(f2.id),  # Changement du defaut
    "references_json": json.dumps({
        str(f1.id): "REF-A-002-NOUVEAU",
        str(f2.id): "REF-B-MODIFIE",
    }),
}, follow_redirects=True)
print(f"\nPOST /items/{item_id}/editer : {r.status_code}")

with app.app_context():
    item = db.session.get(Item, item_id)
    print(f"Apres modification :")
    print(f"  item.reference (defaut nouveau = f2) = {item.reference!r}")
    print(f"  item.reference_pour({f1.id}) = {item.reference_pour(f1.id)!r}")
    print(f"  item.reference_pour({f2.id}) = {item.reference_pour(f2.id)!r}")

# 5. Verifier que la recherche trouve l'item par sa reference d'un fournisseur non-defaut
r = c.get("/items/?q=REF-A-002")
html = r.get_data(as_text=True)
print(f"\nGET /items/?q=REF-A-002 : {r.status_code}")
print(f"Item trouve via recherche sur reference non-defaut : {'TEST_ITEM_REF_MULTI' in html}")

# 6. Verifier que le mail au fournisseur f1 utilise REF-A-002 (pas REF-B)
#    et le mail a f2 utilise REF-B-MODIFIE
with app.app_context():
    item = db.session.get(Item, item_id)
    # Forcer item en sous-stock pour qu'il apparaisse dans la commande
    item.quantite = 0
    db.session.commit()

for f, ref_attendue in [(f1, "REF-A-002-NOUVEAU"), (f2, "REF-B-MODIFIE")]:
    r = c.get(f"/commandes/fournisseur/{f.id}")
    if r.status_code == 302:
        print(f"  Pas d'items a commander pour {f.nom}, skip")
        continue
    html = r.get_data(as_text=True)
    contient_ref = ref_attendue in html
    print(f"  Mail a {f.nom} : reference {ref_attendue} presente = {contient_ref}")

# Nettoyage
with app.app_context():
    item = db.session.get(Item, item_id)
    db.session.delete(item)
    db.session.commit()
    print("\nItem de test supprime.")
