"""Verifie l'annulation d'une ligne de commande (fournisseur en rupture).

Scenario exact du besoin :
  - Commande de 2 items (A: 50, B: 30), envoyee.
  - Reception : A recu 50, B recu 0 (rupture) -> 'recue_incomplete'.
    A sort de 'en commande' (soldee) ; B reste 'en commande'.
  - On ANNULE la ligne B depuis la fiche de commande :
      * B n'est plus 'en commande' et repasse dans 'A commander' ;
      * la commande devient 'recue' (plus rien en attente) ;
      * le stock de A (50) et sa ligne restent intacts.

Cree puis supprime fournisseur + items + commande : aucun residu.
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

NOM_F = "ZZ_Smoke_Annul_Fournisseur"
NOM_A = "ZZ_Smoke_Annul_ItemA"
NOM_B = "ZZ_Smoke_Annul_ItemB"
fid = ida = idb = cid = ligne_a = ligne_b = None
echecs = []


def verifie(label, condition):
    print(f"  [{'OK ' if condition else 'ECHEC'}] {label}")
    if not condition:
        echecs.append(label)


def ids_a_commander():
    groupes, _ = _items_a_commander_par_fournisseur()
    return [i.id for lst in groupes.values() for i in lst]


try:
    with app.app_context():
        f = Fournisseur(nom=NOM_F, email="rupture@example.test")
        db.session.add(f)
        db.session.flush()
        a = Item(nom=NOM_A, quantite=0, stock_min=5, stock_max=50, unite="u")
        b = Item(nom=NOM_B, quantite=0, stock_min=5, stock_max=30, unite="u")
        db.session.add_all([a, b])
        db.session.flush()
        db.session.add_all([
            ItemFournisseur(item=a, fournisseur_id=f.id, is_default=True),
            ItemFournisseur(item=b, fournisseur_id=f.id, is_default=True),
        ])
        cmd = Commande(fournisseur_id=f.id, destinataire="rupture@example.test",
                       sujet="Commande test", corps="...", statut="envoyee")
        cmd.lignes.append(LigneCommande(item_id=a.id, nom_snapshot=NOM_A, unite_snapshot="u", quantite=50))
        cmd.lignes.append(LigneCommande(item_id=b.id, nom_snapshot=NOM_B, unite_snapshot="u", quantite=30))
        db.session.add(cmd)
        db.session.commit()
        fid, ida, idb, cid = f.id, a.id, b.id, cmd.id
        ligne_a = next(l.id for l in cmd.lignes if l.item_id == ida)
        ligne_b = next(l.id for l in cmd.lignes if l.item_id == idb)
    print(f"Fournisseur={fid}, A={ida}, B={idb}, Commande={cid}")

    print("\n--- Test 1 : reception A=50, B=0 ---")
    c.post(f"/commandes/{cid}/receptionner",
           data={f"ligne_{ligne_a}": "50", f"ligne_{ligne_b}": "0"})
    with app.app_context():
        cmd = db.session.get(Commande, cid)
        verifie(f"Statut 'recue_incomplete' (lu {cmd.statut})", cmd.statut == "recue_incomplete")
        ec = quantites_en_commande([ida, idb])
        verifie("A soldee : plus 'en commande'", ida not in ec)
        verifie(f"B toujours 'en commande' == 30 (lu {ec.get(idb)})", ec.get(idb) == 30)
        verifie(f"Stock A = 50 (lu {db.session.get(Item, ida).quantite})", db.session.get(Item, ida).quantite == 50)

    print("\n--- Test 2 : la fiche propose d'annuler la ligne B ---")
    html = c.get(f"/commandes/{cid}").get_data(as_text=True)
    verifie("Bouton 'Annuler cet item' present", "Annuler cet item" in html)
    verifie(f"Formulaire annuler-ligne-{ligne_b} present", f'annuler-ligne-{ligne_b}' in html)

    print("\n--- Test 3 : annulation de la ligne B ---")
    r = c.post(f"/commandes/{cid}/ligne/{ligne_b}/annuler", follow_redirects=False)
    verifie(f"Redirection (302) : {r.status_code}", r.status_code == 302)
    with app.app_context():
        cmd = db.session.get(Commande, cid)
        ligne_b_obj = next(l for l in cmd.lignes if l.id == ligne_b)
        ligne_a_obj = next(l for l in cmd.lignes if l.id == ligne_a)
        verifie("Ligne B marquee annulee", ligne_b_obj.annulee is True)
        verifie("Ligne A intacte (non annulee)", ligne_a_obj.annulee is False)
        verifie(f"Commande soldee -> 'recue' (lu {cmd.statut})", cmd.statut == "recue")
        ec = quantites_en_commande([ida, idb])
        verifie("B n'est plus 'en commande'", idb not in ec)
        verifie(f"Stock A inchange = 50 (lu {db.session.get(Item, ida).quantite})", db.session.get(Item, ida).quantite == 50)
        verifie(f"Stock B inchange = 0 (lu {db.session.get(Item, idb).quantite})", db.session.get(Item, idb).quantite == 0)
        verifie("B de retour dans 'A commander'", idb in ids_a_commander())
        verifie("A pas dans 'A commander' (stock ok)", ida not in ids_a_commander())

    print("\n--- Test 4 : la fiche affiche l'etat annule ---")
    html = c.get(f"/commandes/{cid}").get_data(as_text=True)
    verifie("Badge 'Annulé — remis à commander' present", "Annulé — remis à commander" in html)

finally:
    with app.app_context():
        if cid:
            cmd = db.session.get(Commande, cid)
            if cmd:
                db.session.delete(cmd)
        for nom in (NOM_A, NOM_B):
            it = Item.query.filter_by(nom=nom).first()
            if it:
                db.session.delete(it)
        if fid:
            f = db.session.get(Fournisseur, fid)
            if f:
                db.session.delete(f)
        db.session.commit()
    print("\nNettoyage effectue (commande + items + fournisseur supprimes).")

if echecs:
    print(f"\n{len(echecs)} ECHEC(S) :")
    for e in echecs:
        print(f"  - {e}")
    sys.exit(1)
print("\nOK - annulation de ligne validee de bout en bout.")
