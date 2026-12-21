import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Commande, Fournisseur, Item, LigneCommande, db

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    # Verifier que la colonne quantite_recue existe (migration)
    from sqlalchemy import inspect
    cols = {c["name"] for c in inspect(db.engine).get_columns("ligne_commande")}
    print("Migration quantite_recue :", "quantite_recue" in cols)

    fournisseur = Fournisseur.query.filter_by(nom="DENTAL CARE FENUA").first()
    items = [a.item for a in fournisseur.associations][:2]

    # Creer 2 commandes factices envoyees
    cmd_complete = Commande(
        fournisseur_id=fournisseur.id,
        destinataire=fournisseur.email,
        sujet="Test reception complete",
        corps="Test",
        statut="envoyee",
    )
    cmd_complete.lignes.append(LigneCommande(
        item_id=items[0].id, nom_snapshot=items[0].nom,
        unite_snapshot=items[0].unite, quantite=10,
    ))
    db.session.add(cmd_complete)

    cmd_incomplete = Commande(
        fournisseur_id=fournisseur.id,
        destinataire=fournisseur.email,
        sujet="Test reception incomplete",
        corps="Test",
        statut="envoyee",
    )
    cmd_incomplete.lignes.append(LigneCommande(
        item_id=items[0].id, nom_snapshot=items[0].nom,
        unite_snapshot=items[0].unite, quantite=10,
    ))
    cmd_incomplete.lignes.append(LigneCommande(
        item_id=items[1].id, nom_snapshot=items[1].nom,
        unite_snapshot=items[1].unite, quantite=5,
    ))
    db.session.add(cmd_incomplete)

    cmd_a_annuler = Commande(
        fournisseur_id=fournisseur.id,
        destinataire=fournisseur.email,
        sujet="Test a annuler depuis liste",
        corps="Test",
        statut="envoyee",
    )
    cmd_a_annuler.lignes.append(LigneCommande(
        item_id=items[0].id, nom_snapshot=items[0].nom,
        unite_snapshot=items[0].unite, quantite=3,
    ))
    db.session.add(cmd_a_annuler)
    db.session.commit()

    id_complete = cmd_complete.id
    id_incomplete = cmd_incomplete.id
    id_a_annuler = cmd_a_annuler.id
    ligne_complete_id = cmd_complete.lignes[0].id
    ligne_inc_1 = cmd_incomplete.lignes[0].id
    ligne_inc_2 = cmd_incomplete.lignes[1].id
    stock_initial_item0 = items[0].quantite

print(f"\n--- Reception complete (cmd #{id_complete}) ---")
r = c.post(f"/commandes/{id_complete}/receptionner",
           data={f"ligne_{ligne_complete_id}": "10"}, follow_redirects=False)
print(f"POST receptionner : {r.status_code}")
with app.app_context():
    cmd = db.session.get(Commande, id_complete)
    print(f"  Statut : {cmd.statut} (attendu : recue)")
    print(f"  quantite_recue ligne 1 : {cmd.lignes[0].quantite_recue} (attendu : 10)")

print(f"\n--- Reception incomplete (cmd #{id_incomplete}) ---")
r = c.post(f"/commandes/{id_incomplete}/receptionner",
           data={
               f"ligne_{ligne_inc_1}": "10",  # complet
               f"ligne_{ligne_inc_2}": "3",   # manque 2 sur 5
           }, follow_redirects=False)
print(f"POST receptionner : {r.status_code}")
with app.app_context():
    cmd = db.session.get(Commande, id_incomplete)
    print(f"  Statut : {cmd.statut} (attendu : recue_incomplete)")
    for l in cmd.lignes:
        ecart = l.quantite_recue - l.quantite
        print(f"  {l.nom_snapshot[:40]} : commande={l.quantite}, recu={l.quantite_recue}, ecart={ecart}")

print(f"\n--- Annulation depuis liste (cmd #{id_a_annuler}) ---")
r = c.post(f"/commandes/{id_a_annuler}/annuler", follow_redirects=False)
print(f"POST annuler : {r.status_code}")
with app.app_context():
    cmd = db.session.get(Commande, id_a_annuler)
    print(f"  Statut : {cmd.statut} (attendu : annulee)")

# Verifier que la page historique affiche bien les nouveaux badges et boutons
print(f"\n--- Verification rendu historique ---")
r = c.get("/commandes/historique")
html = r.get_data(as_text=True)
print(f"GET historique : {r.status_code}")
print(f"Contient badge 'Reçue incomplète' : {'Reçue incomplète' in html}")
print(f"Contient bouton 'Annuler' inline : {'Annuler la commande' in html}")

print(f"\n--- Verification rendu detail (recue_incomplete) ---")
r = c.get(f"/commandes/{id_incomplete}")
html = r.get_data(as_text=True)
print(f"GET detail incomplete : {r.status_code}")
print(f"Contient 'Détail de la réception' : {'Détail de la réception' in html}")
print(f"Contient badge 'Manquant' : {'Manquant' in html}")
print(f"Contient badge 'Conforme' : {'Conforme' in html}")
