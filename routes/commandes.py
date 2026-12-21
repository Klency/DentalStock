import re
from collections import defaultdict
from datetime import date, datetime
from html import escape

import smtplib

from flask import (
    Blueprint,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from email_service import EmailNotConfigured, envoyer_mail, smtp_configure
from models import (
    Categorie,
    Commande,
    Fournisseur,
    Item,
    ItemCategorie,
    ItemFournisseur,
    LigneCommande,
    Mouvement,
    db,
    quantites_en_commande,
)
from routes.auth import login_required

commandes_bp = Blueprint("commandes", __name__, url_prefix="/commandes")


def _items_a_commander_par_fournisseur():
    """Groupe les items en sous-stock (non archivés) par leur fournisseur par défaut.

    Les items pour lesquels une commande est déjà en cours sont exclus (ils
    n'ont plus à être commandés) ; on renvoie aussi leur nombre pour informer
    l'utilisateur. Retourne (groupes, nb_en_commande).
    """
    items = (
        Item.query.filter(Item.quantite <= Item.stock_min)
        .filter(Item.archive.is_(False))
        .order_by(Item.nom.asc())
        .all()
    )
    en_commande = quantites_en_commande([i.id for i in items])
    groupes = defaultdict(list)
    nb_en_commande = 0
    for item in items:
        if item.id in en_commande:
            nb_en_commande += 1
            continue
        groupes[item.fournisseur_defaut].append(item)
    return groupes, nb_en_commande


def _sujet_par_defaut(fournisseur: Fournisseur) -> str:
    cabinet = current_app.config.get("CABINET_NOM") or "Cabinet"
    return f"Commande {cabinet} - {date.today().strftime('%d/%m/%Y')}"


import math


def _quantite_suggeree(item: Item) -> int:
    """Nombre d'unités à commander pour revenir au stock max."""
    return item.a_commander or max(item.stock_max - item.quantite, 1)


def _suggestion_quantite_commande(item: Item, paquet: int | None) -> int:
    """En mode unité : nombre d'unités. En mode paquet : nombre de paquets (arrondi sup)."""
    unites = _quantite_suggeree(item)
    if paquet and paquet > 0:
        return max(1, math.ceil(unites / paquet))
    return unites


def _formater_ligne(d: dict, quantite_saisie: int) -> str:
    """Une ligne d'item dans le corps du mail.

    Selon le conditionnement :
      - À l'unité  : '  - QTY UNITE :  [REF] NOM'
      - En paquet  : '  - N MOT de X :  [REF] NOM'  (MOT = paquet, carton, blister...)
    Seule la portion '[REF]' est mise en gras dans la version HTML.
    """
    pq = d.get("paquet_quantite")
    if pq and pq > 0:
        libelle = d.get("paquet_libelle") or "paquet"
        qte_affichee = f"{quantite_saisie} {libelle} de {pq}"
    else:
        qte_affichee = f"{quantite_saisie} {d['unite']}"

    if d.get("reference"):
        return f"  - {qte_affichee} :  [{d['reference']}] {d['nom']}"
    return f"  - {qte_affichee} :  {d['nom']}"


def _corps_components(fournisseur: Fournisseur, items: list[Item]):
    """Renvoie (header, footer, {item_id: {nom, reference, unite, defaut}})."""
    cabinet = current_app.config.get("CABINET_NOM") or "Cabinet"
    signature = current_app.config.get("CABINET_SIGNATURE") or "Cordialement"

    header = (
        "Bonjour,\n\n"
        f"Nous souhaitons passer commande des éléments suivants pour le {cabinet} :\n\n"
    )
    footer = (
        "\n\nMerci de nous confirmer la disponibilité et le délai de livraison.\n\n"
        f"{signature}"
    )
    items_data = {}
    for item in items:
        pq = item.paquet_pour(fournisseur.id)
        items_data[item.id] = {
            "nom": item.nom,
            "reference": item.reference_pour(fournisseur.id) or "",
            "unite": item.unite,
            "paquet_quantite": pq,
            "paquet_libelle": item.libelle_paquet_pour(fournisseur.id),
            "defaut": _suggestion_quantite_commande(item, pq),
        }
    return header, footer, items_data


def _corps_par_defaut(fournisseur: Fournisseur, items: list[Item]) -> str:
    header, footer, items_data = _corps_components(fournisseur, items)
    lignes = [_formater_ligne(d, d["defaut"]) for d in items_data.values()]
    return header + "\n".join(lignes) + footer


# Regex qui repère un '[REF]' (premier groupe crochets trouvé sur une ligne d'item)
_RE_REF_BRACKETS = re.compile(r"\[[^\]]+\]")


def _construire_html(corps_texte: str) -> str:
    """Convertit le corps texte du mail en HTML.

    Seul le premier '[…]' présent sur une ligne commençant par '- ' est mis en gras
    (c'est la référence fournisseur). Le reste du texte est échappé tel quel.
    """
    lignes_html = []
    for ligne in corps_texte.split("\n"):
        m = _RE_REF_BRACKETS.search(ligne) if ligne.lstrip().startswith("- ") else None
        if m:
            lignes_html.append(
                escape(ligne[: m.start()])
                + "<strong>" + escape(m.group(0)) + "</strong>"
                + escape(ligne[m.end() :])
            )
        else:
            lignes_html.append(escape(ligne))

    inner = "\n".join(lignes_html)
    return (
        '<!DOCTYPE html><html><head><meta charset="utf-8"></head>'
        '<body style="font-family: Verdana, Arial, sans-serif; font-size: 14px;">'
        '<pre style="font-family: Verdana, Arial, sans-serif; font-size: 14px; '
        'white-space: pre-wrap; margin: 0;">'
        f"{inner}"
        '</pre></body></html>'
    )


@commandes_bp.route("/")
@login_required
def liste():
    groupes, nb_en_commande = _items_a_commander_par_fournisseur()
    groupes_tries = sorted(
        groupes.items(),
        key=lambda kv: (kv[0] is None, kv[0].nom if kv[0] else ""),
    )
    return render_template(
        "commandes/liste.html",
        groupes=groupes_tries,
        nb_en_commande=nb_en_commande,
        smtp_ok=smtp_configure(),
    )


@commandes_bp.route("/item/<int:item_id>/defaut-fournisseur", methods=["POST"])
@login_required
def changer_defaut_fournisseur(item_id):
    """Bascule le fournisseur par défaut d'un item entre ses fournisseurs disponibles."""
    item = db.get_or_404(Item, item_id)
    try:
        nouveau_id = int(request.form["fournisseur_id"])
    except (KeyError, ValueError):
        flash("Fournisseur invalide.", "danger")
        return redirect(url_for("commandes.liste"))

    trouve = False
    for asso in item.associations:
        if asso.fournisseur_id == nouveau_id:
            asso.is_default = True
            trouve = True
        else:
            asso.is_default = False

    if not trouve:
        flash("Ce fournisseur n'est pas associé à cet item.", "danger")
    else:
        db.session.commit()
    return redirect(url_for("commandes.liste"))


@commandes_bp.route("/fournisseur/<int:fournisseur_id>", methods=["GET", "POST"])
@login_required
def preparer(fournisseur_id):
    fournisseur = db.get_or_404(Fournisseur, fournisseur_id)
    # Items en sous-stock dont le fournisseur par défaut est celui-ci,
    # en excluant ceux pour lesquels une commande est déjà en cours.
    en_commande = quantites_en_commande()
    candidats = [
        a.item for a in fournisseur.associations
        if a.is_default and a.item.quantite <= a.item.stock_min
        and not a.item.archive and a.item.id not in en_commande
    ]
    candidats.sort(key=lambda i: i.nom)

    if not candidats:
        flash(
            f"Aucun item à commander chez « {fournisseur.nom} » "
            "(les items sous le seuil ont déjà une commande en cours).",
            "info",
        )
        return redirect(url_for("commandes.liste"))

    if request.method == "POST":
        destinataire = request.form.get("destinataire", "").strip()
        sujet = request.form.get("sujet", "").strip()
        corps = request.form.get("corps", "").strip()
        force_validation = bool(request.form.get("force_validation"))
        ids_inclus = {int(x) for x in request.form.getlist("item_ids") if x.isdigit()}
        # Inclut les candidats initiaux ET les items ajoutés manuellement pendant
        # la préparation (via la recherche) : on revalide chaque id contre la base.
        items_inclus = (
            Item.query.filter(Item.id.in_(ids_inclus), Item.archive.is_(False))
            .order_by(Item.nom.asc())
            .all()
            if ids_inclus
            else []
        )

        if not destinataire and not force_validation:
            flash("Adresse email manquante.", "danger")
        elif not items_inclus:
            flash("Aucun item sélectionné.", "warning")
        else:
            try:
                if not force_validation:
                    envoyer_mail(
                        destinataire,
                        sujet,
                        corps,
                        corps_html=_construire_html(corps),
                    )

                # Sauvegarde de la commande dans l'historique
                commande = Commande(
                    fournisseur_id=fournisseur.id,
                    destinataire=destinataire,
                    sujet=sujet,
                    corps=corps,
                    statut="envoyee",
                )
                for it in items_inclus:
                    # Item ajouté manuellement : associer ce fournisseur à l'item
                    # si l'utilisateur l'a demandé et qu'il ne l'est pas déjà.
                    if request.form.get(f"associer_{it.id}") and not any(
                        a.fournisseur_id == fournisseur.id for a in it.associations
                    ):
                        est_premier = len(it.associations) == 0
                        db.session.add(
                            ItemFournisseur(
                                item=it,
                                fournisseur_id=fournisseur.id,
                                is_default=est_premier,
                            )
                        )
                    pq = it.paquet_pour(fournisseur.id)
                    saisie = request.form.get(f"quantite_{it.id}", "").strip()
                    try:
                        saisie_int = max(1, int(saisie))
                    except ValueError:
                        saisie_int = _suggestion_quantite_commande(it, pq)
                    # Si paquet : la saisie est un nombre de paquets, on stocke
                    # la quantite totale en unites dans LigneCommande pour que la
                    # reception et l'ajustement du stock soient corrects.
                    quantite_unites = saisie_int * pq if (pq and pq > 0) else saisie_int
                    commande.lignes.append(
                        LigneCommande(
                            item_id=it.id,
                            nom_snapshot=it.nom,
                            unite_snapshot=it.unite,
                            quantite=quantite_unites,
                        )
                    )
                db.session.add(commande)
                db.session.commit()

                if force_validation:
                    flash(
                        f"Commande #{commande.id} enregistrée manuellement "
                        f"({len(items_inclus)} item(s)) — aucun mail envoyé via Gmail.",
                        "success",
                    )
                else:
                    flash(
                        f"Mail envoyé à {destinataire} ({len(items_inclus)} item(s)). "
                        f"Commande #{commande.id} enregistrée.",
                        "success",
                    )
                return redirect(url_for("commandes.liste"))
            except EmailNotConfigured as e:
                flash(str(e), "warning")
            except smtplib.SMTPAuthenticationError:
                flash(
                    "Échec d'authentification Gmail. Vérifiez SMTP_USER et que "
                    "SMTP_PASSWORD est bien un « mot de passe d'application » Google.",
                    "danger",
                )
            except smtplib.SMTPException as e:
                flash(f"Erreur SMTP : {e}", "danger")

    header, footer, items_data = _corps_components(fournisseur, candidats)
    corps_lignes = [_formater_ligne(d, d["defaut"]) for d in items_data.values()]
    return render_template(
        "commandes/preview.html",
        fournisseur=fournisseur,
        items=candidats,
        quantites_defaut={i.id: items_data[i.id]["defaut"] for i in candidats},
        destinataire=fournisseur.email or "",
        sujet=_sujet_par_defaut(fournisseur),
        corps=header + "\n".join(corps_lignes) + footer,
        corps_header=header,
        corps_footer=footer,
        items_data={str(k): v for k, v in items_data.items()},
        categories=Categorie.query.order_by(Categorie.nom).all(),
        smtp_ok=smtp_configure(),
    )


@commandes_bp.route("/fournisseur/<int:fournisseur_id>/items-disponibles")
@login_required
def items_disponibles(fournisseur_id):
    """JSON : items ajoutables à une commande pour ce fournisseur.

    Recherche par texte (nom ou référence) et par catégorie. Indique pour
    chaque item si le fournisseur lui est déjà associé, et fournit la
    référence / le conditionnement / la quantité suggérée pour ce fournisseur.
    Le paramètre `exclure` (répétable) retire les items déjà dans la commande.
    """
    fournisseur = db.get_or_404(Fournisseur, fournisseur_id)
    q = (request.args.get("q") or "").strip()
    cat = (request.args.get("categorie_id") or "").strip()
    exclure = {int(x) for x in request.args.getlist("exclure") if x.isdigit()}

    query = Item.query.filter(Item.archive.is_(False))
    if q:
        pattern = f"%{q}%"
        avec_ref = (
            db.session.query(ItemFournisseur.item_id)
            .filter(ItemFournisseur.reference.ilike(pattern))
            .subquery()
        )
        query = query.filter(
            db.or_(Item.nom.ilike(pattern), Item.id.in_(db.session.query(avec_ref)))
        )
    if cat.isdigit():
        query = query.join(ItemCategorie).filter(
            ItemCategorie.categorie_id == int(cat)
        )
    items = query.order_by(Item.nom.asc()).limit(50).all()

    resultats = []
    for it in items:
        if it.id in exclure:
            continue
        pq = it.paquet_pour(fournisseur.id)
        associe = any(a.fournisseur_id == fournisseur.id for a in it.associations)
        resultats.append(
            {
                "id": it.id,
                "nom": it.nom,
                "unite": it.unite,
                "stock": it.quantite,
                "stock_min": it.stock_min,
                "associe": associe,
                "reference": it.reference_pour(fournisseur.id) or "",
                "paquet_quantite": pq,
                "paquet_libelle": it.libelle_paquet_pour(fournisseur.id),
                "defaut": _suggestion_quantite_commande(it, pq),
            }
        )
    return jsonify(items=resultats)


# --- Historique des commandes ---------------------------------------------

@commandes_bp.route("/historique")
@login_required
def historique():
    commandes = Commande.query.order_by(Commande.date_envoi.desc()).all()
    return render_template("commandes/historique.html", commandes=commandes)


@commandes_bp.route("/<int:commande_id>")
@login_required
def detail(commande_id):
    commande = db.get_or_404(Commande, commande_id)
    return render_template("commandes/detail.html", commande=commande)


@commandes_bp.route("/<int:commande_id>/receptionner", methods=["POST"])
@login_required
def receptionner(commande_id):
    """Réceptionne (ou met à jour la réception) d'une commande.

    Acceptée pour les statuts 'envoyee' (première réception) ou 'recue_incomplete'
    (mise à jour). Le stock est ajusté en fonction du *delta* par rapport à la
    précédente quantité reçue, pour ne pas double-compter.
    """
    commande = db.get_or_404(Commande, commande_id)
    if commande.statut not in ("envoyee", "recue_incomplete", "en_traitement"):
        flash(
            "Cette commande ne peut plus être modifiée (elle est déjà complète ou annulée). "
            "Cliquez sur « Rouvrir pour modification » sur le détail si besoin.",
            "info",
        )
        return redirect(url_for("commandes.detail", commande_id=commande.id))

    est_modification = commande.statut in ("recue_incomplete", "en_traitement")
    incomplet = False
    for ligne in commande.lignes:
        if ligne.annulee:
            continue  # ligne retirée de la commande : ni saisie, ni stock, ni "incomplet"
        quantite_str = request.form.get(f"ligne_{ligne.id}", "")
        try:
            quantite_recue = int(quantite_str)
        except ValueError:
            quantite_recue = ligne.quantite_recue if ligne.quantite_recue is not None else ligne.quantite
        if quantite_recue < 0:
            quantite_recue = 0

        ancienne = ligne.quantite_recue or 0
        delta_stock = quantite_recue - ancienne

        ligne.quantite_recue = quantite_recue
        if quantite_recue < ligne.quantite:
            incomplet = True

        if delta_stock == 0 or ligne.item_id is None:
            continue

        item = db.session.get(Item, ligne.item_id)
        if item is None:
            continue

        item.quantite = max(0, item.quantite + delta_stock)
        note = (
            f"Ajustement réception commande #{commande.id}"
            if est_modification
            else f"Réception commande #{commande.id}"
        )
        db.session.add(Mouvement(item_id=item.id, delta=delta_stock, note=note))

    commande.statut = "recue_incomplete" if incomplet else "recue"
    commande.date_reception = datetime.utcnow()
    db.session.commit()

    if est_modification:
        if incomplet:
            flash(
                f"Commande #{commande.id} mise à jour — elle reste incomplète.",
                "warning",
            )
        else:
            flash(
                f"Commande #{commande.id} complétée — désormais marquée comme reçue.",
                "success",
            )
    else:
        if incomplet:
            flash(
                f"Commande #{commande.id} réceptionnée partiellement — stock mis à jour, "
                "au moins un item est en quantité inférieure à la commande.",
                "warning",
            )
        else:
            flash(f"Commande #{commande.id} réceptionnée — stock mis à jour.", "success")
    return redirect(url_for("commandes.historique"))


@commandes_bp.route("/<int:commande_id>/rouvrir", methods=["POST"])
@login_required
def rouvrir(commande_id):
    """Repasse une commande Reçue en statut 'en_traitement' pour permettre la modification."""
    commande = db.get_or_404(Commande, commande_id)
    if commande.statut != "recue":
        flash(
            "Seule une commande au statut « Reçue » peut être rouverte pour modification.",
            "warning",
        )
        return redirect(url_for("commandes.detail", commande_id=commande.id))
    commande.statut = "en_traitement"
    db.session.commit()
    flash(
        f"Commande #{commande.id} rouverte — vous pouvez maintenant ajuster les quantités.",
        "info",
    )
    return redirect(url_for("commandes.detail", commande_id=commande.id))


def _recalculer_statut_commande(commande: Commande):
    """Recalcule le statut d'après ses lignes actives (non annulées).

    - Aucune ligne active           → 'annulee' (tout a été retiré)
    - Toutes reçues intégralement    → 'recue'  (commande soldée)
    - Reste des lignes à recevoir    → 'recue_incomplete' si quelque chose a
                                       déjà été reçu, sinon 'envoyee'
    """
    actives = [l for l in commande.lignes if not l.annulee]
    if not actives:
        commande.statut = "annulee"
        return

    en_attente = any((l.quantite_recue or 0) < l.quantite for l in actives)
    deja_recu = any((l.quantite_recue or 0) > 0 for l in actives)

    if not en_attente:
        commande.statut = "recue"
        if commande.date_reception is None:
            commande.date_reception = datetime.utcnow()
    elif deja_recu:
        commande.statut = "recue_incomplete"
    else:
        commande.statut = "envoyee"


@commandes_bp.route("/<int:commande_id>/ligne/<int:ligne_id>/annuler", methods=["POST"])
@login_required
def annuler_ligne(commande_id, ligne_id):
    """Retire une ligne d'une commande en cours.

    Le reliquat non reçu cesse d'être « attendu » : l'item repasse dans
    « À commander » et peut être recommandé ailleurs. Ce qui a déjà été reçu
    (et ajouté au stock) reste inchangé. Le statut de la commande est recalculé.
    """
    commande = db.get_or_404(Commande, commande_id)
    if commande.statut not in ("envoyee", "recue_incomplete", "en_traitement"):
        flash(
            "Cette commande n'est plus modifiable (déjà soldée ou annulée).",
            "info",
        )
        return redirect(url_for("commandes.detail", commande_id=commande.id))

    ligne = next((l for l in commande.lignes if l.id == ligne_id), None)
    if ligne is None:
        flash("Ligne introuvable dans cette commande.", "danger")
        return redirect(url_for("commandes.detail", commande_id=commande.id))
    if ligne.annulee:
        flash("Cet item a déjà été retiré de la commande.", "info")
        return redirect(url_for("commandes.detail", commande_id=commande.id))

    ligne.annulee = True
    _recalculer_statut_commande(commande)
    db.session.commit()
    flash(
        f"« {ligne.nom_snapshot} » retiré de la commande #{commande.id} — "
        "l'item repasse dans « À commander ».",
        "success",
    )
    return redirect(url_for("commandes.detail", commande_id=commande.id))


@commandes_bp.route("/<int:commande_id>/annuler", methods=["POST"])
@login_required
def annuler(commande_id):
    commande = db.get_or_404(Commande, commande_id)
    commande.statut = "annulee"
    db.session.commit()
    flash(f"Commande #{commande.id} annulée.", "success")
    return redirect(url_for("commandes.historique"))
