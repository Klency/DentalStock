import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from urllib.parse import quote
from app import create_app
from models import Item

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    item = Item.query.filter(Item.archive.is_(False)).first()
    item_id = item.id

# 1. Le bouton Modifier sur la liste contient bien le parametre retour avec ancre
print("--- Test 1 : lien Modifier inclut retour avec ancre ---")
r = c.get("/items/?categorie_id=1")
html = r.get_data(as_text=True)
attendu_fragment = quote(f"#item-{item_id}", safe="")
print(f"  Lien contient '?retour=' : {'?retour=' in html}")
print(f"  Lien contient ancre URL-encoded ('%23item-') : {'%23item-' in html}")

# 2. La page editer recoit retour et l'affiche dans le bouton de retour
print("\n--- Test 2 : page editer affiche la fleche retour vers la liste filtree ---")
retour = "/items/?categorie_id=1#item-" + str(item_id)
r = c.get(f"/items/{item_id}/editer?retour={quote(retour, safe='')}")
html = r.get_data(as_text=True)
print(f"  Status : {r.status_code}")
print(f"  Contient 'Retour à la liste' : {'Retour à la liste' in html}")
print(f"  Lien retour pointe vers liste filtree : {'/items/?categorie_id=1' in html}")
print(f"  Lien retour conserve ancre #item-{item_id} : {f'#item-{item_id}' in html}")
print(f"  Champ cache name='retour' present : {'name=\"retour\"' in html}")

# 3. POST avec retour : doit rediriger vers editer (pas vers la liste) en conservant retour
print("\n--- Test 3 : POST Enregistrer reste sur la page editer ---")
r = c.post(
    f"/items/{item_id}/editer",
    data={
        "nom": item.nom,
        "quantite": str(item.quantite),
        "stock_min": str(item.stock_min),
        "stock_max": str(item.stock_max),
        "unite": item.unite,
        "fournisseur_ids": [],
        "fournisseur_defaut": "",
        "categorie_ids": [],
        "conditionnements_json": "{}",
        "retour": retour,
    },
    follow_redirects=False,
)
print(f"  Status POST : {r.status_code} (attendu 302)")
print(f"  Redirige vers : {r.headers.get('Location')}")
print(f"  Reste sur la page editer (pas la liste) : {'/editer' in r.headers.get('Location', '')}")
print(f"  Retour preserve dans la redirection : {'retour=' in r.headers.get('Location', '')}")

# 4. POST sans retour : reste sur editer sans retour
print("\n--- Test 4 : POST sans retour redirige sur editer simple ---")
r = c.post(
    f"/items/{item_id}/editer",
    data={
        "nom": item.nom,
        "quantite": str(item.quantite),
        "stock_min": str(item.stock_min),
        "stock_max": str(item.stock_max),
        "unite": item.unite,
        "fournisseur_ids": [],
        "fournisseur_defaut": "",
        "categorie_ids": [],
        "conditionnements_json": "{}",
        "retour": "",
    },
    follow_redirects=False,
)
print(f"  Redirige vers : {r.headers.get('Location')}")

# 5. JS de scroll au retour est inclus dans la liste
print("\n--- Test 5 : JS de scroll-into-view present sur la liste ---")
r = c.get("/items/")
html = r.get_data(as_text=True)
print(f"  Contient scrollIntoView : {'scrollIntoView' in html}")
marker = "#item-"
print(f"  Detecte '#item-' dans hash : {marker in html}")
