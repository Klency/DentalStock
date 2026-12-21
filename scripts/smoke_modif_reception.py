import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Commande, Item, Mouvement, db

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    # Trouver la commande recue_incomplete creee dans le precedent test
    cmd = Commande.query.filter_by(statut="recue_incomplete").order_by(Commande.id.desc()).first()
    if cmd is None:
        print("ERREUR : aucune commande recue_incomplete a tester. Lancez d'abord smoke_reception.py")
        sys.exit(1)
    cmd_id = cmd.id
    print(f"--- Commande #{cmd_id} avant modification ---")
    print(f"  Statut : {cmd.statut}")
    snapshot_lignes = []
    for l in cmd.lignes:
        item = db.session.get(Item, l.item_id)
        snapshot_lignes.append((l.id, l.nom_snapshot, l.quantite, l.quantite_recue, item.quantite))
        print(f"  {l.nom_snapshot[:40]} : commande={l.quantite}, recu={l.quantite_recue}, stock_actuel={item.quantite}")
    nb_mouvements_avant = Mouvement.query.count()

# Vérifier que la page detail affiche le formulaire de modification
r = c.get(f"/commandes/{cmd_id}")
html = r.get_data(as_text=True)
print()
print(f"GET detail : {r.status_code}")
print(f"Contient 'Modifier la réception' : {'Modifier la réception' in html}")
print(f"Contient colonne 'Déjà reçu' : {'Déjà reçu' in html}")
print(f"Bouton 'Annuler la commande' NON présent : {'Annuler la commande' not in html}")

# Simuler : on complete les lignes incomplete
# Pour la 2eme ligne (recu=3 / commande=5), on dit qu'on a maintenant tout : recu=5 (donc +2 stock)
# Pour la 1ere ligne (recu=10 / commande=10), on ne touche pas
form_data = {}
for ligne_id, nom, qte_cmd, qte_recue, _ in snapshot_lignes:
    if qte_recue < qte_cmd:
        form_data[f"ligne_{ligne_id}"] = str(qte_cmd)  # on complete
    else:
        form_data[f"ligne_{ligne_id}"] = str(qte_recue)  # inchange

print()
print(f"--- POST modification reception avec : {form_data} ---")
r = c.post(f"/commandes/{cmd_id}/receptionner", data=form_data, follow_redirects=False)
print(f"POST : {r.status_code}")

with app.app_context():
    cmd = db.session.get(Commande, cmd_id)
    print(f"\n--- Apres modification ---")
    print(f"  Statut : {cmd.statut} (attendu : recue)")
    for l in cmd.lignes:
        item = db.session.get(Item, l.item_id)
        print(f"  {l.nom_snapshot[:40]} : commande={l.quantite}, recu={l.quantite_recue}, stock_actuel={item.quantite}")

    # Verifier que le delta a bien ete applique et qu'on n'a pas double-compte
    print()
    print("--- Verification anti-double-compte ---")
    for (ligne_id, nom, qte_cmd, qte_recue_avant, stock_avant) in snapshot_lignes:
        l = next(li for li in cmd.lignes if li.id == ligne_id)
        item = db.session.get(Item, l.item_id)
        delta_attendu = l.quantite_recue - (qte_recue_avant or 0)
        stock_attendu = stock_avant + delta_attendu
        ok = item.quantite == stock_attendu
        print(f"  {nom[:30]} : delta {delta_attendu:+d}, stock {stock_avant} -> {item.quantite} (attendu {stock_attendu}) {'OK' if ok else 'KO'}")

    nb_mouvements_apres = Mouvement.query.count()
    print(f"\nNouveaux mouvements crees : {nb_mouvements_apres - nb_mouvements_avant}")
    nouveaux_mvts = Mouvement.query.order_by(Mouvement.id.desc()).limit(nb_mouvements_apres - nb_mouvements_avant).all()
    for m in nouveaux_mvts:
        print(f"  delta={m.delta:+d} note='{m.note}'")
