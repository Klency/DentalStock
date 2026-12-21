"""Importe les fournisseurs et items du fichier Excel dans la base.

- Fournisseur : get-or-create par nom (l'email est mis à jour si manquant)
- Item : créé seulement si le nom n'existe pas déjà (insensible à la casse)
- Défauts : quantite=5, stock_min=5, stock_max=15, unite='unité'
- Le fournisseur est marqué comme fournisseur par défaut de l'item
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app import create_app
from models import Fournisseur, Item, ItemFournisseur, db

JSON_DATA = Path(__file__).parent / "import_data.json"


def importer():
    app = create_app()
    with app.app_context():
        data = json.loads(JSON_DATA.read_text(encoding="utf-8"))

        cree_fournisseurs = 0
        maj_fournisseurs = 0
        cree_items = 0
        skip_items = 0

        # Noms existants pour détecter les doublons (case-insensitive)
        items_existants = {i.nom.lower() for i in Item.query.all()}

        for f_data in data["fournisseurs"]:
            nom_f = f_data["nom"]
            email = f_data["email"] or None

            fournisseur = Fournisseur.query.filter_by(nom=nom_f).first()
            if fournisseur is None:
                fournisseur = Fournisseur(nom=nom_f, email=email)
                db.session.add(fournisseur)
                db.session.flush()
                cree_fournisseurs += 1
                print(f"[+] Fournisseur créé : {nom_f}")
            else:
                # Met à jour l'email s'il est vide
                if email and not fournisseur.email:
                    fournisseur.email = email
                    maj_fournisseurs += 1
                print(f"[=] Fournisseur déjà présent : {nom_f}")

            for nom_item in f_data["items"]:
                if nom_item.lower() in items_existants:
                    skip_items += 1
                    print(f"    [skip] {nom_item} (déjà en base)")
                    continue

                item = Item(
                    nom=nom_item,
                    quantite=5,
                    stock_min=5,
                    stock_max=15,
                    unite="unité",
                )
                db.session.add(item)
                db.session.flush()
                db.session.add(
                    ItemFournisseur(
                        item_id=item.id,
                        fournisseur_id=fournisseur.id,
                        is_default=True,
                    )
                )
                items_existants.add(nom_item.lower())
                cree_items += 1
                print(f"    [+] {nom_item}")

        db.session.commit()

        print()
        print("=" * 60)
        print(f"Fournisseurs créés : {cree_fournisseurs}")
        print(f"Fournisseurs mis à jour (email) : {maj_fournisseurs}")
        print(f"Items créés : {cree_items}")
        print(f"Items ignorés (déjà présents) : {skip_items}")
        print("=" * 60)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    importer()
