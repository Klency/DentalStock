import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Fournisseur, db

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    # Cas 1 : creer un fournisseur SANS items, le supprimer -> doit reussir
    f_vide = Fournisseur(nom="TEST_FOURN_A_SUPPRIMER", email="x@x.fr")
    db.session.add(f_vide)
    db.session.commit()
    fid_vide = f_vide.id
    print(f"Fournisseur vide cree : #{fid_vide} ({f_vide.nom})")
    print(f"  nb_items = {f_vide.nb_items}")
    print(f"  items    = {f_vide.items}")

# Acceder a la propriete items via le test client (ce qui plantait avant le fix)
print("\n--- POST suppression fournisseur sans items ---")
r = c.post(f"/fournisseurs/{fid_vide}/supprimer", follow_redirects=False)
print(f"Status : {r.status_code} (attendu 302 = redirection apres succes)")

with app.app_context():
    encore = db.session.get(Fournisseur, fid_vide)
    print(f"Fournisseur encore en base : {encore is not None} (attendu False)")

# Cas 2 : tenter de supprimer un fournisseur AVEC items
with app.app_context():
    f_avec = Fournisseur.query.filter(Fournisseur.associations.any()).first()
    if not f_avec:
        print("Aucun fournisseur avec items pour tester le refus.")
        sys.exit(0)
    print(f"\nFournisseur avec items : #{f_avec.id} ({f_avec.nom}), {f_avec.nb_items} item(s)")
    fid_avec = f_avec.id

print(f"\n--- POST suppression fournisseur avec items (doit etre refuse) ---")
r = c.post(f"/fournisseurs/{fid_avec}/supprimer", follow_redirects=True)
print(f"Status : {r.status_code} (attendu 200 = redirection vers la liste)")
html = r.get_data(as_text=True)
print(f"Message d'avertissement present : {'Impossible' in html}")

with app.app_context():
    encore = db.session.get(Fournisseur, fid_avec)
    print(f"Fournisseur toujours en base    : {encore is not None} (attendu True)")
