import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Commande, Item, Mouvement, db

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    # Trouver une commande recue (complete)
    cmd = Commande.query.filter_by(statut="recue").order_by(Commande.id.desc()).first()
    if cmd is None:
        print("ERREUR : aucune commande recue disponible. Lance d'abord smoke_reception.py")
        sys.exit(1)
    cmd_id = cmd.id
    print(f"--- Commande #{cmd_id} initialement Recue ---")
    snapshot = []
    for l in cmd.lignes:
        item = db.session.get(Item, l.item_id)
        snapshot.append((l.id, l.nom_snapshot, l.quantite, l.quantite_recue, item.quantite))
        print(f"  {l.nom_snapshot[:30]} : cmd={l.quantite}, recu={l.quantite_recue}, stock={item.quantite}")

# 1. Verifier que le bouton "Rouvrir" est present
r = c.get(f"/commandes/{cmd_id}")
html = r.get_data(as_text=True)
print()
print(f"GET detail (recue) : {r.status_code}")
print(f"Bouton 'Rouvrir pour modification' present : {'Rouvrir pour modification' in html}")
print(f"Formulaire de reception PAS affiche : {'Modifier la réception' not in html}")

# 2. POST sur rouvrir
print()
print(f"--- POST /commandes/{cmd_id}/rouvrir ---")
r = c.post(f"/commandes/{cmd_id}/rouvrir", follow_redirects=False)
print(f"POST rouvrir : {r.status_code}")
with app.app_context():
    cmd = db.session.get(Commande, cmd_id)
    print(f"  Statut apres rouvrir : {cmd.statut} (attendu : en_traitement)")

# 3. Verifier que la page detail affiche desormais le formulaire de modification
r = c.get(f"/commandes/{cmd_id}")
html = r.get_data(as_text=True)
print(f"\nGET detail (en_traitement) : {r.status_code}")
print(f"Badge 'En traitement' present : {'En traitement' in html}")
print(f"Formulaire 'Modifier la réception' present : {'Modifier la réception' in html}")
print(f"Bouton 'Rouvrir pour modification' DISPARU : {'Rouvrir pour modification' not in html}")

# 4. Soumettre une modification : retirer 2 unites sur la 1ere ligne (le stock doit etre ajuste)
ligne_id_1, nom_1, qte_cmd_1, qte_recue_1, stock_avant_1 = snapshot[0]
nouvelle_qte = max(0, qte_recue_1 - 2)
print()
print(f"--- POST modification : ligne_{ligne_id_1} = {nouvelle_qte} (etait {qte_recue_1}) ---")
form_data = {}
for ligne_id, _, _, qte_recue, _ in snapshot:
    if ligne_id == ligne_id_1:
        form_data[f"ligne_{ligne_id}"] = str(nouvelle_qte)
    else:
        form_data[f"ligne_{ligne_id}"] = str(qte_recue or 0)
nb_mvts_avant = 0
with app.app_context():
    nb_mvts_avant = Mouvement.query.count()
r = c.post(f"/commandes/{cmd_id}/receptionner", data=form_data, follow_redirects=False)
print(f"POST receptionner : {r.status_code}")

with app.app_context():
    cmd = db.session.get(Commande, cmd_id)
    print(f"\n--- Apres modification ---")
    print(f"  Statut : {cmd.statut} (attendu : recue_incomplete car on a retire 2 sur une ligne)")
    for l in cmd.lignes:
        item = db.session.get(Item, l.item_id)
        print(f"  {l.nom_snapshot[:30]} : cmd={l.quantite}, recu={l.quantite_recue}, stock={item.quantite}")

    # Verifier le mouvement negatif
    nouveaux = Mouvement.query.order_by(Mouvement.id.desc()).limit(Mouvement.query.count() - nb_mvts_avant).all()
    print(f"\n  Nouveaux mouvements : {len(nouveaux)}")
    for m in nouveaux:
        print(f"    delta={m.delta:+d} note='{m.note}'")

    # Verifier que le stock a baisse de 2 sur la 1ere ligne
    item_apres = db.session.get(Item, db.session.execute(db.select(Item.id).filter_by(nom=nom_1)).scalar())
    print(f"\n  Verification : {nom_1[:30]} stock {stock_avant_1} -> {item_apres.quantite} (attendu {stock_avant_1 - 2})")
    print(f"  Anti-double-comptage OK : {item_apres.quantite == stock_avant_1 - 2}")

# 5. Verifier qu'on ne peut pas rouvrir une commande deja en traitement
print()
print(f"--- Verification : on ne peut pas rouvrir 2x ---")
r = c.post(f"/commandes/{cmd_id}/rouvrir", follow_redirects=True)
print(f"POST rouvrir sur recue_incomplete : {r.status_code}")
html = r.get_data(as_text=True)
print(f"Message d'avertissement present : {'Seule une commande' in html or 'Seule une' in html}")
