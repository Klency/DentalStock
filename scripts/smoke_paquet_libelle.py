"""Verifie le libelle de conditionnement personnalisable (paquet/carton/blister).

Scenario complet, de bout en bout :
  1. Cree un fournisseur + un item via le formulaire (POST /items/nouveau)
     avec un conditionnement "carton de 50".
  2. Verifie que item_fournisseur.paquet_libelle == "carton" en base.
  3. Verifie item.libelle_paquet_pour(fid) == "carton".
  4. Verifie que la ligne de commande generee reutilise "carton"
     (_formater_ligne via _corps_components).
  5. Edite l'item pour repasser a l'unite -> paquet_libelle remis a NULL.
  6. Nettoie tout (item + fournisseur) : aucun residu dans stock.db.

Toutes les creations sont nettoyees, meme en cas d'echec (bloc finally).
"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Fournisseur, Item, db
from routes.commandes import _corps_components, _formater_ligne

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

NOM_FOURN = "ZZ_Smoke_Fournisseur_Carton"
NOM_ITEM = "ZZ_Smoke_Item_Carton"

fid = None
iid = None
echecs = []


def verifie(libelle, condition):
    etat = "OK " if condition else "ECHEC"
    print(f"  [{etat}] {libelle}")
    if not condition:
        echecs.append(libelle)


try:
    # --- Preparation : un fournisseur de test ---
    with app.app_context():
        f = Fournisseur(nom=NOM_FOURN, email="carton@example.test")
        db.session.add(f)
        db.session.commit()
        fid = f.id
    print(f"Fournisseur de test cree (id={fid}).")

    # --- 1. Creation de l'item via le formulaire, mode "carton de 50" ---
    print("\n--- Test 1 : POST /items/nouveau avec 'carton de 50' ---")
    cond = {str(fid): {"reference": "REF-CARTON", "paquet_quantite": 50, "paquet_libelle": "carton"}}
    r = c.post(
        "/items/nouveau",
        data={
            "nom": NOM_ITEM,
            "quantite": "0",
            "stock_min": "5",
            "stock_max": "100",
            "unite": "unité",
            "fournisseur_ids": [str(fid)],
            "fournisseur_defaut": str(fid),
            "conditionnements_json": json.dumps(cond),
        },
        follow_redirects=False,
    )
    verifie(f"Redirection apres creation (302) : {r.status_code}", r.status_code == 302)

    # --- 2. Verification en base ---
    print("\n--- Test 2 : la colonne paquet_libelle vaut 'carton' ---")
    with app.app_context():
        item = Item.query.filter_by(nom=NOM_ITEM).first()
        verifie("Item retrouve en base", item is not None)
        iid = item.id if item else None
        asso = next((a for a in item.associations if a.fournisseur_id == fid), None)
        verifie("Association fournisseur presente", asso is not None)
        verifie(f"paquet_quantite == 50 (lu : {asso.paquet_quantite})", asso.paquet_quantite == 50)
        verifie(f"paquet_libelle == 'carton' (lu : {asso.paquet_libelle!r})", asso.paquet_libelle == "carton")

    # --- 3. Helper de modele ---
    print("\n--- Test 3 : item.libelle_paquet_pour(fid) ---")
    with app.app_context():
        item = db.session.get(Item, iid)
        lib = item.libelle_paquet_pour(fid)
        verifie(f"libelle_paquet_pour == 'carton' (lu : {lib!r})", lib == "carton")

    # --- 4. Ligne de commande generee ---
    print("\n--- Test 4 : la ligne de commande reutilise 'carton' ---")
    with app.app_context():
        item = db.session.get(Item, iid)
        fournisseur = db.session.get(Fournisseur, fid)
        _, _, items_data = _corps_components(fournisseur, [item])
        d = items_data[item.id]
        ligne = _formater_ligne(d, 3)  # 3 cartons
        print(f"  Ligne generee : {ligne}")
        verifie("La ligne contient '3 carton de 50'", "3 carton de 50" in ligne)
        verifie("La ligne ne contient pas 'paquet'", "paquet" not in ligne)
        verifie("La reference [REF-CARTON] est presente", "[REF-CARTON]" in ligne)

    # --- 5. Edition : retour a l'unite -> libelle remis a NULL ---
    print("\n--- Test 5 : repasser a l'unite remet paquet_libelle a NULL ---")
    cond_unite = {str(fid): {"reference": "REF-CARTON", "paquet_quantite": None, "paquet_libelle": None}}
    r = c.post(
        f"/items/{iid}/editer",
        data={
            "nom": NOM_ITEM,
            "quantite": "0",
            "stock_min": "5",
            "stock_max": "100",
            "unite": "unité",
            "fournisseur_ids": [str(fid)],
            "fournisseur_defaut": str(fid),
            "conditionnements_json": json.dumps(cond_unite),
        },
        follow_redirects=False,
    )
    verifie(f"Redirection apres edition (302) : {r.status_code}", r.status_code == 302)
    with app.app_context():
        item = db.session.get(Item, iid)
        asso = next((a for a in item.associations if a.fournisseur_id == fid), None)
        verifie(f"paquet_quantite remis a NULL (lu : {asso.paquet_quantite!r})", asso.paquet_quantite is None)
        verifie(f"paquet_libelle remis a NULL (lu : {asso.paquet_libelle!r})", asso.paquet_libelle is None)

finally:
    # --- Nettoyage systematique ---
    with app.app_context():
        item = Item.query.filter_by(nom=NOM_ITEM).first()
        if item:
            db.session.delete(item)
        f = db.session.get(Fournisseur, fid) if fid else None
        if f:
            db.session.delete(f)
        db.session.commit()
    print("\nNettoyage effectue (item + fournisseur de test supprimes).")

if echecs:
    print(f"\n{len(echecs)} ECHEC(S) :")
    for e in echecs:
        print(f"  - {e}")
    sys.exit(1)
print("\nOK - libelle de conditionnement personnalisable valide de bout en bout.")
