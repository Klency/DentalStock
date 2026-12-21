import json

from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

import image_service
from models import (
    Categorie,
    Fournisseur,
    Item,
    ItemCategorie,
    ItemFournisseur,
    Mouvement,
    db,
    quantites_en_commande,
)
from routes.auth import login_required

items_bp = Blueprint("items", __name__, url_prefix="/items")


def _appliquer_fournisseurs(
    item: Item,
    ids_str: list[str],
    defaut_id_str: str | None,
    conditionnements_par_id: dict | None = None,
):
    """Synchronise les associations item↔fournisseurs avec leurs conditionnements.

    conditionnements_par_id : dict {fid_str: {"reference": str, "paquet_quantite": int|None}}
    """
    ids = {int(x) for x in ids_str if x}
    defaut_id = int(defaut_id_str) if defaut_id_str and defaut_id_str.isdigit() else None
    conditionnements_par_id = conditionnements_par_id or {}

    if defaut_id:
        ids.add(defaut_id)

    for asso in list(item.associations):
        if asso.fournisseur_id not in ids:
            db.session.delete(asso)

    existantes = {a.fournisseur_id: a for a in item.associations}

    for fid in ids:
        asso = existantes.get(fid)
        if asso is None:
            asso = ItemFournisseur(item=item, fournisseur_id=fid, is_default=False)
            db.session.add(asso)
        asso.is_default = (fid == defaut_id)

        cond = conditionnements_par_id.get(str(fid)) or {}
        ref = (cond.get("reference") or "").strip()
        asso.reference = ref or None

        pq = cond.get("paquet_quantite")
        try:
            pq_int = int(pq) if pq not in (None, "", "null") else None
        except (TypeError, ValueError):
            pq_int = None
        asso.paquet_quantite = pq_int if pq_int and pq_int > 0 else None

        # Libellé du conditionnement : pertinent seulement en mode paquet.
        # Vide ou hors mode paquet => NULL (la commande affichera "paquet").
        if asso.paquet_quantite:
            libelle = (cond.get("paquet_libelle") or "").strip()[:30]
            asso.paquet_libelle = libelle or None
        else:
            asso.paquet_libelle = None

    if ids and not any(a.is_default for a in item.associations if a.fournisseur_id in ids):
        for fid in ids:
            asso = existantes.get(fid) or next(
                a for a in item.associations if a.fournisseur_id == fid
            )
            asso.is_default = True
            break


def _parse_conditionnements_json(raw: str) -> dict:
    """Parse le JSON soumis par le formulaire (compatible avec l'ancien format references_json)."""
    try:
        data = json.loads(raw or "{}")
        if not isinstance(data, dict):
            return {}
        # Si format ancien (valeur = string), convertir vers nouveau format
        result = {}
        for k, v in data.items():
            if isinstance(v, str):
                result[str(k)] = {
                    "reference": v,
                    "paquet_quantite": None,
                    "paquet_libelle": None,
                }
            elif isinstance(v, dict):
                result[str(k)] = {
                    "reference": v.get("reference", ""),
                    "paquet_quantite": v.get("paquet_quantite"),
                    "paquet_libelle": v.get("paquet_libelle"),
                }
        return result
    except (ValueError, TypeError):
        return {}


def _appliquer_categories(item: Item, ids_str: list[str]):
    """Synchronise les associations item↔catégories."""
    ids = {int(x) for x in ids_str if x}

    for asso in list(item.categories_assoc):
        if asso.categorie_id not in ids:
            db.session.delete(asso)

    existantes = {a.categorie_id for a in item.categories_assoc}
    for cid in ids - existantes:
        db.session.add(ItemCategorie(item=item, categorie_id=cid))


@items_bp.route("/")
@login_required
def liste():
    recherche = request.args.get("q", "").strip()
    categorie_id = request.args.get("categorie_id", "").strip()
    fournisseur_id = request.args.get("fournisseur_id", "").strip()
    inclure_archives = request.args.get("archives") == "1"

    query = Item.query.order_by(Item.nom.asc())

    if not inclure_archives:
        query = query.filter(Item.archive.is_(False))

    if recherche:
        pattern = f"%{recherche}%"
        items_avec_ref = (
            db.session.query(ItemFournisseur.item_id)
            .filter(ItemFournisseur.reference.ilike(pattern))
            .subquery()
        )
        query = query.filter(
            db.or_(
                Item.nom.ilike(pattern),
                Item.id.in_(db.session.query(items_avec_ref)),
            )
        )

    if categorie_id.isdigit():
        query = query.join(ItemCategorie).filter(
            ItemCategorie.categorie_id == int(categorie_id)
        )

    fournisseur_actif = None
    if fournisseur_id.isdigit():
        query = query.join(ItemFournisseur).filter(
            ItemFournisseur.fournisseur_id == int(fournisseur_id)
        )
        from models import Fournisseur as _Fournisseur
        fournisseur_actif = db.session.get(_Fournisseur, int(fournisseur_id))

    items = query.all()
    categories = Categorie.query.order_by(Categorie.nom).all()
    cat_active_id = int(categorie_id) if categorie_id.isdigit() else None
    # Quantités encore attendues (commandes en cours) pour les items affichés
    en_commande = quantites_en_commande([i.id for i in items])

    return render_template(
        "items/liste.html",
        items=items,
        recherche=recherche,
        categories=categories,
        cat_active_id=cat_active_id,
        fournisseur_actif=fournisseur_actif,
        inclure_archives=inclure_archives,
        en_commande=en_commande,
    )


@items_bp.route("/nouveau", methods=["GET", "POST"])
@login_required
def nouveau():
    if request.method == "POST":
        item = Item(
            nom=request.form["nom"].strip(),
            quantite=int(request.form.get("quantite") or 0),
            stock_min=int(request.form.get("stock_min") or 0),
            stock_max=int(request.form.get("stock_max") or 0),
            unite=request.form.get("unite", "unité").strip() or "unité",
        )
        image = request.files.get("image")
        nom_fichier = image_service.enregistrer(image) if image else None
        if nom_fichier:
            item.image_filename = nom_fichier

        db.session.add(item)
        db.session.flush()

        _appliquer_fournisseurs(
            item,
            request.form.getlist("fournisseur_ids"),
            request.form.get("fournisseur_defaut"),
            _parse_conditionnements_json(
                request.form.get("conditionnements_json")
                or request.form.get("references_json", "")
            ),
        )
        _appliquer_categories(item, request.form.getlist("categorie_ids"))

        db.session.commit()
        flash(f"Item « {item.nom} » créé.", "success")
        return redirect(url_for("items.liste"))

    fournisseurs = Fournisseur.query.order_by(Fournisseur.nom).all()
    categories = Categorie.query.order_by(Categorie.nom).all()
    return render_template(
        "items/form.html",
        item=None,
        fournisseurs=fournisseurs,
        categories=categories,
        conditionnements_par_fournisseur={},
        retour_url=request.args.get("retour", "").strip() or None,
    )


@items_bp.route("/<int:item_id>/editer", methods=["GET", "POST"])
@login_required
def editer(item_id):
    item = db.get_or_404(Item, item_id)
    # URL de retour propagee entre GET (query string) et POST (champ cache)
    retour_url = request.values.get("retour", "").strip() or None

    if request.method == "POST":
        item.nom = request.form["nom"].strip()
        item.quantite = int(request.form.get("quantite") or 0)
        item.stock_min = int(request.form.get("stock_min") or 0)
        item.stock_max = int(request.form.get("stock_max") or 0)
        item.unite = request.form.get("unite", "unité").strip() or "unité"

        if request.form.get("supprimer_image"):
            image_service.supprimer(item.image_filename)
            item.image_filename = None
        nouvelle_image = request.files.get("image")
        if nouvelle_image and nouvelle_image.filename:
            nom_fichier = image_service.enregistrer(nouvelle_image)
            if nom_fichier:
                image_service.supprimer(item.image_filename)
                item.image_filename = nom_fichier

        _appliquer_fournisseurs(
            item,
            request.form.getlist("fournisseur_ids"),
            request.form.get("fournisseur_defaut"),
            _parse_conditionnements_json(
                request.form.get("conditionnements_json")
                or request.form.get("references_json", "")
            ),
        )
        _appliquer_categories(item, request.form.getlist("categorie_ids"))

        db.session.commit()
        flash(f"Item « {item.nom} » mis à jour.", "success")
        # Reste sur la page de l'item, en preservant l'URL de retour pour la fleche
        return redirect(
            url_for("items.editer", item_id=item.id, retour=retour_url)
            if retour_url
            else url_for("items.editer", item_id=item.id)
        )

    fournisseurs = Fournisseur.query.order_by(Fournisseur.nom).all()
    categories = Categorie.query.order_by(Categorie.nom).all()
    ids_associes = {a.fournisseur_id for a in item.associations}
    defaut_id = item.fournisseur_defaut.id if item.fournisseur_defaut else None
    cat_ids_associes = {a.categorie_id for a in item.categories_assoc}
    # Pour le JS : dict {fid_str: {reference, paquet_quantite}}
    conditionnements_par_fournisseur = {
        str(a.fournisseur_id): {
            "reference": a.reference or "",
            "paquet_quantite": a.paquet_quantite,
            "paquet_libelle": a.paquet_libelle or "paquet",
        }
        for a in item.associations
    }
    return render_template(
        "items/form.html",
        item=item,
        fournisseurs=fournisseurs,
        categories=categories,
        ids_associes=ids_associes,
        defaut_id=defaut_id,
        cat_ids_associes=cat_ids_associes,
        conditionnements_par_fournisseur=conditionnements_par_fournisseur,
        retour_url=retour_url,
    )


@items_bp.route("/<int:item_id>/supprimer", methods=["POST"])
@login_required
def supprimer(item_id):
    item = db.get_or_404(Item, item_id)
    image_service.supprimer(item.image_filename)
    db.session.delete(item)
    db.session.commit()
    flash(f"Item « {item.nom} » supprimé.", "success")
    return redirect(url_for("items.liste"))


@items_bp.route("/<int:item_id>/archiver", methods=["POST"])
@login_required
def archiver(item_id):
    item = db.get_or_404(Item, item_id)
    item.archive = True
    db.session.commit()
    flash(f"Item « {item.nom} » archivé.", "success")
    return redirect(request.referrer or url_for("items.liste"))


@items_bp.route("/<int:item_id>/desarchiver", methods=["POST"])
@login_required
def desarchiver(item_id):
    item = db.get_or_404(Item, item_id)
    item.archive = False
    db.session.commit()
    flash(f"Item « {item.nom} » réactivé.", "success")
    return redirect(request.referrer or url_for("items.liste"))


_BADGE_LABELS = {
    "critique": ("À commander", "danger"),
    "bas": ("Stock bas", "warning"),
    "ok": ("OK", "success"),
}


def _payload_item(item: Item) -> dict:
    label, color = _BADGE_LABELS[item.statut]
    return {
        "quantite": item.quantite,
        "statut": item.statut,
        "statut_label": label,
        "statut_color": color,
    }


@items_bp.route("/<int:item_id>/mouvement", methods=["POST"])
@login_required
def mouvement(item_id):
    item = db.get_or_404(Item, item_id)
    # On répond en JSON dès qu'un client le demande explicitement (XHR/fetch),
    # ce qui permet aux boutons +/- de la liste de mettre à jour la page sans rechargement.
    json_attendu = "application/json" in (request.headers.get("Accept") or "")

    try:
        delta = int(request.form.get("delta", 0))
    except ValueError:
        delta = 0

    if delta == 0:
        if json_attendu:
            return jsonify(ok=True, **_payload_item(item))
        return redirect(url_for("items.liste") + f"#item-{item.id}")

    nouvelle_quantite = item.quantite + delta
    if nouvelle_quantite < 0:
        msg = f"Impossible : « {item.nom} » serait en négatif ({nouvelle_quantite})."
        if json_attendu:
            return jsonify(ok=False, error=msg, **_payload_item(item)), 400
        flash(msg, "warning")
        return redirect(url_for("items.liste") + f"#item-{item.id}")

    item.quantite = nouvelle_quantite
    db.session.add(Mouvement(item_id=item.id, delta=delta))
    db.session.commit()

    if json_attendu:
        return jsonify(ok=True, **_payload_item(item))
    return redirect(url_for("items.liste") + f"#item-{item.id}")
