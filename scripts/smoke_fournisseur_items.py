import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Fournisseur, Item, ItemFournisseur, db

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    # Trouver un fournisseur avec des items associes
    f = Fournisseur.query.filter(Fournisseur.associations.any()).order_by(Fournisseur.id).first()
    print(f"Test sur fournisseur #{f.id} ({f.nom}), {f.nb_items} item(s)")
    fid = f.id

# 1. Page d'edition du fournisseur : doit afficher la liste des items lies
print("\n--- GET /fournisseurs/<id>/editer ---")
r = c.get(f"/fournisseurs/{fid}/editer")
html = r.get_data(as_text=True)
print(f"Status : {r.status_code}")
print(f"Contient 'Items associés à ce fournisseur' : {'Items associés à ce fournisseur' in html}")
print(f"Contient 'Voir dans la liste filtrée'      : {'Voir dans la liste filtrée' in html}")
print(f"Contient 'Retirer ce fournisseur'          : {'Retirer ce fournisseur de tous les items' in html}")
print(f"Lien items.editer present                  : {'/items/' in html and '/editer' in html}")

# 2. Filtre /items/?fournisseur_id=X
print(f"\n--- GET /items/?fournisseur_id={fid} ---")
r = c.get(f"/items/?fournisseur_id={fid}")
html = r.get_data(as_text=True)
print(f"Status : {r.status_code}")
print(f"Contient bannière 'Filtré sur le fournisseur' : {'Filtré sur le fournisseur' in html}")
print(f"Nom du fournisseur affiche                    : {f.nom in html}")
print(f"Bouton 'Retirer ce filtre'                    : {'Retirer ce filtre' in html}")

# 3. Detacher tous les items
with app.app_context():
    f = db.session.get(Fournisseur, fid)
    nb_avant = f.nb_items
    print(f"\nAvant detachement : {nb_avant} item(s) associes")
    # Liste des items et leur fournisseur par defaut actuel
    items_ids = [a.item_id for a in f.associations]

print(f"\n--- POST /fournisseurs/{fid}/detacher_items ---")
r = c.post(f"/fournisseurs/{fid}/detacher_items", follow_redirects=False)
print(f"Status : {r.status_code} (attendu 302)")

with app.app_context():
    f = db.session.get(Fournisseur, fid)
    print(f"Apres detachement : {f.nb_items} item(s) associes (attendu 0)")
    # Verifier que les items existent toujours
    for iid in items_ids:
        it = db.session.get(Item, iid)
        assert it is not None, f"Item {iid} a ete supprime !"
    print(f"Tous les items existent toujours : True")

# 4. Maintenant on doit pouvoir supprimer le fournisseur
print(f"\n--- POST /fournisseurs/{fid}/supprimer (apres detachement) ---")
r = c.post(f"/fournisseurs/{fid}/supprimer", follow_redirects=False)
print(f"Status : {r.status_code} (attendu 302 = succes)")

with app.app_context():
    f = db.session.get(Fournisseur, fid)
    print(f"Fournisseur encore en base : {f is not None} (attendu False)")
