"""Verifie l'ajout d'items pendant la preparation d'une commande.

  1. Endpoint de recherche : filtre texte + categorie, drapeau 'associe',
     exclusion des items deja presents.
  2. POST commande avec des items ajoutes :
       - B ajoute AVEC 'associer' -> ligne creee + fournisseur associe a B.
       - C ajoute SANS 'associer'  -> ligne creee, PAS d'association.
  3. Reception -> le stock des items ajoutes augmente.

Cree puis supprime fournisseur + items + categorie + commande : aucun residu.
"""
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import (
    Categorie,
    Commande,
    Fournisseur,
    Item,
    ItemCategorie,
    ItemFournisseur,
    db,
)

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

PFX = "ZZ_Smoke_Add_"
fid = ida = idb = idc = cat_id = cid = None
echecs = []


def verifie(label, cond):
    print(f"  [{'OK ' if cond else 'ECHEC'}] {label}")
    if not cond:
        echecs.append(label)


def assoc(item_id, fournisseur_id):
    return db.session.get(ItemFournisseur, (item_id, fournisseur_id))


try:
    with app.app_context():
        f = Fournisseur(nom=PFX + "F", email="add@example.test")
        cat = Categorie(nom=PFX + "Cat", couleur="#123456")
        db.session.add_all([f, cat])
        db.session.flush()
        a = Item(nom=PFX + "A", quantite=0, stock_min=5, stock_max=50, unite="u")   # candidat
        b = Item(nom=PFX + "B", quantite=10, stock_min=5, stock_max=30, unite="u")  # a ajouter (associer)
        cc = Item(nom=PFX + "C", quantite=10, stock_min=5, stock_max=30, unite="u")  # a ajouter (one-off)
        db.session.add_all([a, b, cc])
        db.session.flush()
        db.session.add(ItemFournisseur(item=a, fournisseur_id=f.id, is_default=True))
        db.session.add(ItemCategorie(item=b, categorie_id=cat.id))  # B dans la categorie
        db.session.commit()
        fid, ida, idb, idc, cat_id = f.id, a.id, b.id, cc.id, cat.id
    print(f"F={fid} A={ida} B={idb} C={idc} Cat={cat_id}")

    print("\n--- Test 1 : recherche texte + drapeau associe + exclusion ---")
    r = c.get(f"/commandes/fournisseur/{fid}/items-disponibles",
              query_string={"q": PFX, "exclure": str(ida)})
    data = r.get_json()
    ids = {it["id"]: it for it in data["items"]}
    verifie("A exclu des resultats", ida not in ids)
    verifie("B present", idb in ids)
    verifie("C present", idc in ids)
    verifie("B marque 'hors fournisseur' (associe=False)", ids.get(idb, {}).get("associe") is False)
    verifie("B a une quantite suggeree >= 1", ids.get(idb, {}).get("defaut", 0) >= 1)

    print("\n--- Test 2 : filtre par categorie ---")
    r = c.get(f"/commandes/fournisseur/{fid}/items-disponibles",
              query_string={"categorie_id": str(cat_id)})
    ids_cat = {it["id"] for it in r.get_json()["items"]}
    verifie("Categorie -> B present", idb in ids_cat)
    verifie("Categorie -> C absent", idc not in ids_cat)

    print("\n--- Test 3 : POST commande avec A (candidat) + B (associer) + C (one-off) ---")
    r = c.post(f"/commandes/fournisseur/{fid}", data={
        "destinataire": "add@example.test",
        "sujet": "Commande test",
        "corps": "corps test",
        "force_validation": "1",
        "item_ids": [str(ida), str(idb), str(idc)],
        f"quantite_{ida}": "5",
        f"quantite_{idb}": "3",
        f"quantite_{idc}": "2",
        f"associer_{idb}": "1",
    }, follow_redirects=False)
    verifie(f"Redirection apres enregistrement (302) : {r.status_code}", r.status_code == 302)
    with app.app_context():
        cmd = (Commande.query.filter_by(fournisseur_id=fid)
               .order_by(Commande.id.desc()).first())
        cid = cmd.id if cmd else None
        lignes = {l.item_id: l for l in cmd.lignes} if cmd else {}
        verifie("3 lignes dans la commande", len(lignes) == 3)
        verifie("Ligne A (qte 5)", lignes.get(ida) and lignes[ida].quantite == 5)
        verifie("Ligne B (qte 3)", lignes.get(idb) and lignes[idb].quantite == 3)
        verifie("Ligne C (qte 2)", lignes.get(idc) and lignes[idc].quantite == 2)
        verifie("B desormais associe au fournisseur", assoc(idb, fid) is not None)
        verifie("C NON associe (ajout ponctuel)", assoc(idc, fid) is None)

    print("\n--- Test 4 : reception -> stock des items ajoutes augmente ---")
    with app.app_context():
        cmd = db.session.get(Commande, cid)
        form = {f"ligne_{l.id}": str(l.quantite) for l in cmd.lignes}
    c.post(f"/commandes/{cid}/receptionner", data=form)
    with app.app_context():
        verifie(f"Stock A 0->5 (lu {db.session.get(Item, ida).quantite})", db.session.get(Item, ida).quantite == 5)
        verifie(f"Stock B 10->13 (lu {db.session.get(Item, idb).quantite})", db.session.get(Item, idb).quantite == 13)
        verifie(f"Stock C 10->12 (lu {db.session.get(Item, idc).quantite})", db.session.get(Item, idc).quantite == 12)

finally:
    with app.app_context():
        if cid:
            cmd = db.session.get(Commande, cid)
            if cmd:
                db.session.delete(cmd)
        for iid in (ida, idb, idc):
            if iid:
                it = db.session.get(Item, iid)
                if it:
                    db.session.delete(it)
        if cat_id:
            ca = db.session.get(Categorie, cat_id)
            if ca:
                db.session.delete(ca)
        if fid:
            f = db.session.get(Fournisseur, fid)
            if f:
                db.session.delete(f)
        db.session.commit()
    print("\nNettoyage effectue.")

if echecs:
    print(f"\n{len(echecs)} ECHEC(S) :")
    for e in echecs:
        print(f"  - {e}")
    sys.exit(1)
print("\nOK - ajout d'item pendant la commande valide de bout en bout.")
