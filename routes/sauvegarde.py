"""Sauvegarde et export des données (téléchargement DB + uploads + exports CSV)."""
import csv
import io
import os
import zipfile
from datetime import datetime
from pathlib import Path

from flask import (
    Blueprint,
    Response,
    current_app,
    render_template,
    send_file,
)

from models import Commande, Fournisseur, Item, LigneCommande, Mouvement, db
from routes.auth import login_required

sauvegarde_bp = Blueprint("sauvegarde", __name__, url_prefix="/sauvegarde")


def _csv_response(filename: str, header: list[str], rows) -> Response:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(header)
    writer.writerows(rows)
    # UTF-8 BOM pour qu'Excel affiche correctement les accents
    data = "﻿" + buffer.getvalue()
    return Response(
        data,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _datestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def _stats_uploads():
    """Compte les fichiers et la taille totale du dossier static/uploads."""
    dossier = Path(current_app.config["UPLOAD_FOLDER"])
    if not dossier.is_dir():
        return 0, 0
    fichiers = [f for f in dossier.iterdir() if f.is_file()]
    return len(fichiers), sum(f.stat().st_size for f in fichiers)


@sauvegarde_bp.route("/")
@login_required
def page():
    nb_uploads, taille_uploads = _stats_uploads()
    stats = {
        "nb_items": Item.query.count(),
        "nb_fournisseurs": Fournisseur.query.count(),
        "nb_mouvements": Mouvement.query.count(),
        "nb_commandes": Commande.query.count(),
        "nb_uploads": nb_uploads,
        "taille_uploads_mo": round(taille_uploads / (1024 * 1024), 1),
    }
    return render_template("sauvegarde.html", stats=stats)


@sauvegarde_bp.route("/db")
@login_required
def telecharger_db():
    """Télécharge le fichier SQLite brut."""
    db_path = db.engine.url.database
    if not db_path or not os.path.isfile(db_path):
        return "Base de données introuvable.", 404
    return send_file(
        db_path,
        as_attachment=True,
        download_name=f"dentalstock_{_datestamp()}.db",
        mimetype="application/octet-stream",
    )


@sauvegarde_bp.route("/uploads.zip")
@login_required
def telecharger_uploads():
    """Télécharge toutes les images d'items dans un seul ZIP."""
    dossier = Path(current_app.config["UPLOAD_FOLDER"])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if dossier.is_dir():
            for fichier in sorted(dossier.iterdir()):
                if fichier.is_file():
                    zf.write(fichier, fichier.name)
    buf.seek(0)
    return send_file(
        buf,
        as_attachment=True,
        download_name=f"dentalstock_uploads_{_datestamp()}.zip",
        mimetype="application/zip",
    )


_LISEZ_MOI = """Sauvegarde complète DentalStock
==============================

Contenu de ce ZIP :
- stock.db                      Base de données SQLite (items, fournisseurs, commandes…)
- static/uploads/*.png|jpg|...  Images uploadées pour les items

Procédure de restauration :
1. Arrêter le serveur DentalStock (icône tray > Quitter, ou fermer la fenêtre)
2. Dans le dossier de l'application (typiquement C:\\Apps\\DentalStock\\) :
   a. Sauvegarder votre stock.db actuel ailleurs au cas où
   b. Remplacer stock.db par celui de ce ZIP
   c. Copier le contenu de static/uploads/ dans static/uploads/ de l'application
      (écraser si demandé)
3. Relancer le serveur (lancer_dentalstock.vbs ou run.bat)

Le serveur appliquera automatiquement toute migration de schéma si nécessaire.
"""


@sauvegarde_bp.route("/complete.zip")
@login_required
def telecharger_complete():
    """Télécharge un ZIP unique contenant stock.db + toutes les images uploadées + un README."""
    db_path = Path(db.engine.url.database) if db.engine.url.database else None
    dossier_uploads = Path(current_app.config["UPLOAD_FOLDER"])

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if db_path and db_path.is_file():
            zf.write(db_path, "stock.db")
        if dossier_uploads.is_dir():
            for fichier in sorted(dossier_uploads.iterdir()):
                if fichier.is_file():
                    zf.write(fichier, f"static/uploads/{fichier.name}")
        zf.writestr("LISEZ_MOI.txt", _LISEZ_MOI)
    buf.seek(0)
    return send_file(
        buf,
        as_attachment=True,
        download_name=f"dentalstock_sauvegarde_complete_{_datestamp()}.zip",
        mimetype="application/zip",
    )


@sauvegarde_bp.route("/items.csv")
@login_required
def export_items():
    rows = []
    for item in Item.query.order_by(Item.nom).all():
        refs_par_fournisseur = [
            f"{a.fournisseur.nom}: {a.reference}"
            for a in item.associations
            if a.reference
        ]
        rows.append([
            item.id,
            item.nom,
            item.reference or "",
            "; ".join(refs_par_fournisseur),
            item.quantite,
            item.unite,
            item.stock_min,
            item.stock_max,
            item.fournisseur_defaut.nom if item.fournisseur_defaut else "",
            "; ".join(f.nom for f in item.fournisseurs),
            "; ".join(c.nom for c in item.categories),
            "oui" if item.archive else "non",
        ])
    return _csv_response(
        f"items_{_datestamp()}.csv",
        [
            "id", "nom", "reference_defaut", "references_par_fournisseur",
            "quantite", "unite", "stock_min", "stock_max",
            "fournisseur_defaut", "tous_fournisseurs", "categories", "archive",
        ],
        rows,
    )


@sauvegarde_bp.route("/fournisseurs.csv")
@login_required
def export_fournisseurs():
    rows = []
    for f in Fournisseur.query.order_by(Fournisseur.nom).all():
        rows.append([f.id, f.nom, f.email or "", f.notes or ""])
    return _csv_response(
        f"fournisseurs_{_datestamp()}.csv",
        ["id", "nom", "email", "notes"],
        rows,
    )


@sauvegarde_bp.route("/mouvements.csv")
@login_required
def export_mouvements():
    rows = []
    q = (
        Mouvement.query.order_by(Mouvement.date.desc())
        .join(Item, isouter=True)
        .all()
    )
    for m in q:
        rows.append([
            m.id,
            m.date.strftime("%Y-%m-%d %H:%M:%S"),
            m.item.nom if m.item else f"(item #{m.item_id})",
            m.delta,
            m.note or "",
        ])
    return _csv_response(
        f"mouvements_{_datestamp()}.csv",
        ["id", "date", "item", "delta", "note"],
        rows,
    )


@sauvegarde_bp.route("/commandes.csv")
@login_required
def export_commandes():
    rows = []
    q = (
        db.session.query(Commande, LigneCommande)
        .join(LigneCommande, LigneCommande.commande_id == Commande.id)
        .order_by(Commande.date_envoi.desc(), LigneCommande.id.asc())
        .all()
    )
    for commande, ligne in q:
        rows.append([
            commande.id,
            commande.date_envoi.strftime("%Y-%m-%d %H:%M"),
            commande.fournisseur.nom if commande.fournisseur else "",
            commande.destinataire,
            commande.statut,
            commande.date_reception.strftime("%Y-%m-%d") if commande.date_reception else "",
            ligne.nom_snapshot,
            ligne.quantite,
            ligne.unite_snapshot,
        ])
    return _csv_response(
        f"commandes_{_datestamp()}.csv",
        ["commande_id", "date_envoi", "fournisseur", "destinataire", "statut",
         "date_reception", "item", "quantite", "unite"],
        rows,
    )
