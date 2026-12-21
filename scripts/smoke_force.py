import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Commande, Fournisseur, Item

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    fournisseur = Fournisseur.query.filter_by(nom="DENTAL CARE FENUA").first()
    fid = fournisseur.id
    items_a_commander = [a.item for a in fournisseur.associations if a.is_default and a.item.quantite <= a.item.stock_min]
    item_id = items_a_commander[0].id
    nb_avant = Commande.query.count()

# GET preview pour vérifier le rendu
r = c.get(f"/commandes/fournisseur/{fid}")
html = r.get_data(as_text=True)
print("GET preview :", r.status_code)
print("Contient lien forcer-validation  :", 'id="forcer-validation"' in html)
print("Contient hidden force_validation :", 'name="force_validation"' in html)

# POST avec force_validation=1
r = c.post(
    f"/commandes/fournisseur/{fid}",
    data={
        "destinataire": "test@example.com",
        "sujet": "Test forcer validation",
        "corps": "Bonjour, commande envoyée par téléphone.",
        "item_ids": [str(item_id)],
        f"quantite_{item_id}": "7",
        "force_validation": "1",
    },
    follow_redirects=False,
)
print()
print("POST force_validation=1 :", r.status_code, "(302 attendu = redirection)")

with app.app_context():
    nb_apres = Commande.query.count()
    print(f"Nb commandes avant : {nb_avant} / apres : {nb_apres}")
    derniere = Commande.query.order_by(Commande.id.desc()).first()
    print(f"Derniere commande #{derniere.id} : statut={derniere.statut}, lignes={len(derniere.lignes)}, qte={derniere.lignes[0].quantite}")
