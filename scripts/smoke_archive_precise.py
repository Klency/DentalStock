import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Item, db

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    item = Item.query.filter(Item.nom.contains("ILLUMINE")).first()
    item_id = item.id
    print(f"Item teste : #{item_id} ({item.nom}), archive={item.archive}")

# Archiver
c.post(f"/items/{item_id}/archiver", follow_redirects=False)

# Recharger une page neuve (sans flash residuel) en faisant 2 GET
r = c.get("/items/")           # 1er GET consomme le flash
r = c.get("/items/")           # 2eme GET : page propre
html = r.get_data(as_text=True)
# La carte d'un item commence par <div ... id="item-N">
marker = f'id="item-{item_id}"'
print(f"\nGET /items/ (apres flash) : {r.status_code}")
print(f"Carte item-{item_id} presente dans listing : {marker in html} (attendu : False)")

# Avec ?archives=1
r = c.get("/items/?archives=1")
html = r.get_data(as_text=True)
print(f"\nGET /items/?archives=1 : {r.status_code}")
print(f"Carte item-{item_id} presente : {marker in html} (attendu : True)")

# Sur /commandes/
r = c.get("/commandes/")
html = r.get_data(as_text=True)
# Dans /commandes/ il n'y a pas d'id mais on cherche le nom de l'item
with app.app_context():
    nom = db.session.get(Item, item_id).nom
print(f"\nGET /commandes/ : {r.status_code}")
print(f"Nom item archive present dans 'A commander' : {nom in html} (attendu : False)")

# Desarchiver pour remettre l'etat normal
c.post(f"/items/{item_id}/desarchiver", follow_redirects=False)
with app.app_context():
    item = db.session.get(Item, item_id)
    print(f"\nApres desarchivage : archive={item.archive}")
