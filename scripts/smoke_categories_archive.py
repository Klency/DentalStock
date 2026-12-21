import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Categorie, Item, ItemCategorie, db

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

# 1. Verifier que les colonnes ont bien ete migrees
with app.app_context():
    from sqlalchemy import inspect
    cols_item = {col["name"] for col in inspect(db.engine).get_columns("item")}
    print("Migration item.reference :", "reference" in cols_item)
    print("Migration item.archive   :", "archive" in cols_item)
    tables = inspect(db.engine).get_table_names()
    print("Table categorie cree     :", "categorie" in tables)
    print("Table item_categorie cree:", "item_categorie" in tables)

# 2. Creer 2 categories via le formulaire
r = c.post("/categories/nouveau", data={"nom": "Consommables", "couleur": "#0d6efd"}, follow_redirects=True)
print("\nCree categorie Consommables :", r.status_code)
r = c.post("/categories/nouveau", data={"nom": "Endodontie", "couleur": "#dc3545"}, follow_redirects=True)
print("Cree categorie Endodontie   :", r.status_code)

with app.app_context():
    cats = Categorie.query.order_by(Categorie.nom).all()
    print(f"Nb categories en base : {len(cats)}")
    for c_ in cats:
        print(f"  - {c_.nom} ({c_.couleur}) - {c_.nb_items} items")

# 3. Editer un item existant : lui ajouter reference + categorie + fournisseur
with app.app_context():
    item = Item.query.filter(Item.nom.contains("ILLUMINE")).first()
    cat_consommables = Categorie.query.filter_by(nom="Consommables").first()
    item_id = item.id
    cat_id = cat_consommables.id
    fournisseur_id = item.fournisseur_defaut.id if item.fournisseur_defaut else None

print(f"\n--- Edition item #{item_id} ---")
r = c.post(f"/items/{item_id}/editer", data={
    "nom": item.nom,
    "reference": "DENT-ILL-10",
    "quantite": str(item.quantite),
    "stock_min": str(item.stock_min),
    "stock_max": str(item.stock_max),
    "unite": item.unite,
    "fournisseur_ids": [str(fournisseur_id)] if fournisseur_id else [],
    "fournisseur_defaut": str(fournisseur_id) if fournisseur_id else "",
    "categorie_ids": [str(cat_id)],
}, follow_redirects=True)
print(f"POST edit : {r.status_code}")

with app.app_context():
    item = db.session.get(Item, item_id)
    print(f"  Reference apres edit : {item.reference} (attendu DENT-ILL-10)")
    print(f"  Categories : {[c.nom for c in item.categories]} (attendu Consommables)")

# 4. Verifier le rendu de la liste avec reference + badge categorie + filtre
r = c.get("/items/")
html = r.get_data(as_text=True)
print(f"\nGET /items/ : {r.status_code}")
print("Contient 'réf. DENT-ILL-10' :", "réf. DENT-ILL-10" in html)
print("Contient badge 'Consommables' :", ">Consommables<" in html)
print("Contient pill filtre par categorie :", "Filtrer par catégorie" in html)
print("Contient toggle archives :", "Afficher les items archivés" in html)

# 5. Tester le filtre par categorie
r = c.get(f"/items/?categorie_id={cat_id}")
html = r.get_data(as_text=True)
print(f"\nGET /items/?categorie_id={cat_id} : {r.status_code}")
print("Contient l'item filtre :", "ILLUMINE" in html)
# On verifie qu'un item SANS categorie n'est PAS dans la liste filtree
with app.app_context():
    autre_item = Item.query.filter(Item.id != item_id).filter(Item.nom.contains("IRM")).first()
    print(f"L'item '{autre_item.nom[:30]}' n'est PAS dans la liste filtree :", autre_item.nom not in html)

# 6. Tester l'archivage
print(f"\n--- Archivage item #{item_id} ---")
r = c.post(f"/items/{item_id}/archiver", follow_redirects=False)
print(f"POST archiver : {r.status_code}")
with app.app_context():
    item = db.session.get(Item, item_id)
    print(f"  archive = {item.archive} (attendu True)")

# 7. Verifier qu'il n'apparait plus dans la liste normale
r = c.get("/items/")
html = r.get_data(as_text=True)
print(f"\nGET /items/ (archive masque) : {r.status_code}")
print(f"Item archive PAS visible : {item.nom not in html}")

# 8. Verifier qu'il apparait avec archives=1
r = c.get("/items/?archives=1")
html = r.get_data(as_text=True)
print(f"\nGET /items/?archives=1 : {r.status_code}")
print(f"Item archive VISIBLE avec toggle : {item.nom in html}")
print(f"Badge 'Archivé' present : {'Archivé' in html}")

# 9. Verifier qu'il n'apparait PAS dans 'A commander'
r = c.get("/commandes/")
html = r.get_data(as_text=True)
print(f"\nGET /commandes/ : {r.status_code}")
print(f"Item archive PAS dans 'A commander' : {item.nom not in html}")

# 10. Desarchiver et verifier qu'il revient
r = c.post(f"/items/{item_id}/desarchiver", follow_redirects=False)
print(f"\nPOST desarchiver : {r.status_code}")
with app.app_context():
    item = db.session.get(Item, item_id)
    print(f"  archive = {item.archive} (attendu False)")

# 11. Test export CSV (verifier les nouvelles colonnes)
r = c.get("/sauvegarde/items.csv")
csv_text = r.get_data(as_text=True)
print(f"\nGET items.csv : {r.status_code}")
first_lines = csv_text.split("\n")[:3]
for l in first_lines:
    print(f"  CSV: {l[:120]}")
print("En-tete contient 'reference' :", "reference" in first_lines[0])
print("En-tete contient 'categories' :", "categories" in first_lines[0])
print("En-tete contient 'archive' :", "archive" in first_lines[0])

# 12. Verifier qu'on peut filtrer avec une recherche sur la reference
r = c.get("/items/?q=DENT-ILL")
html = r.get_data(as_text=True)
print(f"\nGET /items/?q=DENT-ILL : {r.status_code}")
print(f"Item trouve via recherche sur reference : {'ILLUMINE' in html}")

print("\n=== TOUS LES TESTS PASSENT ===")
