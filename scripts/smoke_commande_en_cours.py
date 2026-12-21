"""Verifie le cycle 'commande en cours' :

  1. Item sous le seuil -> present dans 'A commander', pas 'en commande'.
  2. Commande envoyee -> item EXCLU de 'A commander', marque 'en commande'
     avec la quantite attendue ; visible et distinct dans l'inventaire.
  3. Reception partielle -> reste le reliquat 'en commande', stock ajuste.
  4. Reception complete -> n'est plus 'en commande', stock complet.

Cree puis supprime un fournisseur + item + commande de test : aucun residu.
"""
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import (
    Commande,
    Fournisseur,
    Item,
    ItemFournisseur,
    LigneCommande,
    db,
    quantites_en_commande,
)
from routes.commandes import _items_a_commander_par_fournisseur

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

NOM_F = "ZZ_Smoke_EnCours_Fournisseur"
NOM_I = "ZZ_Smoke_EnCours_Item"
fid = iid = cid = ligne_id = None
echecs = []


def verifie(label, condition):
    print(f"  [{'OK ' if condition else 'ECHEC'}] {label}")
    if not condition:
        echecs.append(label)


def ids_a_commander():
    groupes, nb = _items_a_commander_par_fournisseur()
    return [i.id for lst in groupes.values() for i in lst], nb


def carte_item(html, item_id):
    """Extrait le bloc HTML de la carte d'un item (pour des asserts cibles)."""
    debut = html.find(f'id="item-{item_id}"')
    return html[debut:debut + 2500] if debut != -1 else ""


try:
    with app.app_context():
        f = Fournisseur(nom=NOM_F, email="encours@example.test")
        db.session.add(f)
        db.session.flush()
        item = Item(nom=NOM_I, quantite=0, stock_min=5, stock_max=100, unite="boîte")
        db.session.add(item)
        db.session.flush()
        db.session.add(ItemFournisseur(item=item, fournisseur_id=f.id, is_default=True))
        db.session.commit()
        fid, iid = f.id, item.id
    print(f"Fournisseur={fid}, Item={iid} crees (stock 0 / min 5).")

    print("\n--- Test 1 : avant commande ---")
    with app.app_context():
        ec = quantites_en_commande([iid])
        verifie("Pas encore 'en commande'", iid not in ec)
        ids, _ = ids_a_commander()
        verifie("Item present dans 'A commander'", iid in ids)

    print("\n--- Test 2 : commande envoyee (100 boites) ---")
    with app.app_context():
        cmd = Commande(
            fournisseur_id=fid, destinataire="encours@example.test",
            sujet="Commande test", corps="...", statut="envoyee",
        )
        cmd.lignes.append(LigneCommande(
            item_id=iid, nom_snapshot=NOM_I, unite_snapshot="boîte", quantite=100,
        ))
        db.session.add(cmd)
        db.session.commit()
        cid = cmd.id
        ligne_id = cmd.lignes[0].id
    with app.app_context():
        ec = quantites_en_commande([iid])
        verifie(f"'en commande' == 100 (lu {ec.get(iid)})", ec.get(iid) == 100)
        ids, nb = ids_a_commander()
        verifie("Item EXCLU de 'A commander'", iid not in ids)
        verifie(f"nb_en_commande >= 1 (lu {nb})", nb >= 1)

    print("\n--- Test 3 : inventaire (carte de l'item) ---")
    r = c.get("/items/")
    carte = carte_item(r.get_data(as_text=True), iid)
    verifie("Carte de l'item trouvee", carte != "")
    verifie("Badge 'Commande en cours' present", "Commande en cours" in carte)
    verifie("Quantite '+100 en commande' presente", "+100 en commande" in carte)
    verifie("Pas de badge 'A commander' sur cette carte", "À commander" not in carte and "A commander" not in carte)

    print("\n--- Test 4 : reception partielle (60) ---")
    c.post(f"/commandes/{cid}/receptionner", data={f"ligne_{ligne_id}": "60"})
    with app.app_context():
        cmd = db.session.get(Commande, cid)
        verifie(f"Statut 'recue_incomplete' (lu {cmd.statut})", cmd.statut == "recue_incomplete")
        ec = quantites_en_commande([iid])
        verifie(f"Reste 40 'en commande' (lu {ec.get(iid)})", ec.get(iid) == 40)
        verifie(f"Stock ajuste a 60 (lu {db.session.get(Item, iid).quantite})",
                db.session.get(Item, iid).quantite == 60)

    print("\n--- Test 5 : reception complete (100) ---")
    c.post(f"/commandes/{cid}/receptionner", data={f"ligne_{ligne_id}": "100"})
    with app.app_context():
        cmd = db.session.get(Commande, cid)
        verifie(f"Statut 'recue' (lu {cmd.statut})", cmd.statut == "recue")
        ec = quantites_en_commande([iid])
        verifie("Plus 'en commande'", iid not in ec)
        verifie(f"Stock complet a 100 (lu {db.session.get(Item, iid).quantite})",
                db.session.get(Item, iid).quantite == 100)

finally:
    with app.app_context():
        if cid:
            cmd = db.session.get(Commande, cid)
            if cmd:
                db.session.delete(cmd)
        item = Item.query.filter_by(nom=NOM_I).first()
        if item:
            db.session.delete(item)
        if fid:
            f = db.session.get(Fournisseur, fid)
            if f:
                db.session.delete(f)
        db.session.commit()
    print("\nNettoyage effectue (commande + item + fournisseur supprimes).")

if echecs:
    print(f"\n{len(echecs)} ECHEC(S) :")
    for e in echecs:
        print(f"  - {e}")
    sys.exit(1)
print("\nOK - cycle 'commande en cours' valide de bout en bout.")
