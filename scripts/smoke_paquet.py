import json
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Fournisseur, Item, db
from routes.commandes import _formater_ligne, _suggestion_quantite_commande

app = create_app()

# 1. Migration : colonne paquet_quantite presente ?
with app.app_context():
    from sqlalchemy import inspect
    cols = {c["name"] for c in inspect(db.engine).get_columns("item_fournisseur")}
    print(f"Migration paquet_quantite : {'paquet_quantite' in cols}")

# 2. Format texte
print("\n--- Formats texte ---")
data_unite = {"reference": "REF-A", "nom": "Gants", "unite": "boite", "paquet_quantite": None}
data_paquet = {"reference": "REF-B", "nom": "Saliva ejectors", "unite": "unite", "paquet_quantite": 100}
print(f"Unite  : {_formater_ligne(data_unite, 41)!r}")
print(f"Paquet : {_formater_ligne(data_paquet, 1)!r}")

# 3. Suggestion de quantite
print("\n--- Suggestion quantite ---")
with app.app_context():
    item = Item.query.filter(Item.archive.is_(False)).first()
    item.quantite = 9
    item.stock_min = 10
    item.stock_max = 50
    # En unite
    print(f"Item stock=9 min=10 max=50, unite : {_suggestion_quantite_commande(item, None)} (attendu 41)")
    # En paquet de 50
    print(f"Item stock=9 min=10 max=50, paquet de 50 : {_suggestion_quantite_commande(item, 50)} (attendu 1)")
    # En paquet de 20
    print(f"Item stock=9 min=10 max=50, paquet de 20 : {_suggestion_quantite_commande(item, 20)} (attendu 3 = ceil(41/20))")
    # Restaurer
    item.quantite = 5
    db.session.rollback()

# 4. Sauvegarde via form (creation d'item avec paquet)
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    fs = Fournisseur.query.limit(2).all()
    f1, f2 = fs[0], fs[1]

r = c.post("/items/nouveau", data={
    "nom": "TEST_ITEM_PAQUET",
    "quantite": "5",
    "stock_min": "10",
    "stock_max": "50",
    "unite": "unite",
    "fournisseur_ids": [str(f1.id), str(f2.id)],
    "fournisseur_defaut": str(f1.id),
    "conditionnements_json": json.dumps({
        str(f1.id): {"reference": "REF-A-001", "paquet_quantite": 50},
        str(f2.id): {"reference": "REF-B-999", "paquet_quantite": None},
    }),
}, follow_redirects=True)
print(f"\nPOST creation item : {r.status_code}")

with app.app_context():
    item = Item.query.filter_by(nom="TEST_ITEM_PAQUET").first()
    print(f"  Item cree : #{item.id}")
    print(f"  paquet_pour(f1={f1.id}) : {item.paquet_pour(f1.id)} (attendu 50)")
    print(f"  paquet_pour(f2={f2.id}) : {item.paquet_pour(f2.id)} (attendu None)")
    print(f"  conditionnements : {item.conditionnements_par_fournisseur}")
    item_id = item.id

# 5. Page preview pour f1 (paquet) puis f2 (unite)
for f, mode in [(f1, "paquet"), (f2, "unite")]:
    # Forcer l'item en sous-stock
    with app.app_context():
        item = db.session.get(Item, item_id)
        item.quantite = 5
        db.session.commit()
    r = c.get(f"/commandes/fournisseur/{f.id}")
    html = r.get_data(as_text=True)
    if "TEST_ITEM_PAQUET" not in html:
        print(f"\nGET preview {f.nom} ({mode}) : item pas dans la commande")
        continue
    print(f"\nGET preview {f.nom} ({mode}) : {r.status_code}")
    if mode == "paquet":
        print(f"  Contient 'paquet de 50' : {'paquet de 50' in html}")
        print(f"  Contient input-group 'paquet' : {'paquet' in html}")
    else:
        print(f"  Contient 'unite' : {'unite' in html}")

# Nettoyage
with app.app_context():
    item = db.session.get(Item, item_id)
    db.session.delete(item)
    db.session.commit()
    print("\nItem de test supprime.")
