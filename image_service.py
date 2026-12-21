"""Gestion de l'upload d'images d'items (stockage local dans static/uploads)."""
import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename

EXTENSIONS_AUTORISEES = {"png", "jpg", "jpeg", "gif", "webp"}


def extension_ok(filename: str) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in EXTENSIONS_AUTORISEES
    )


def enregistrer(file_storage) -> str | None:
    """Sauvegarde l'upload sur disque et retourne le nom de fichier final, ou None si vide/invalide."""
    if not file_storage or not file_storage.filename:
        return None
    if not extension_ok(file_storage.filename):
        return None

    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    nom_securise = f"{uuid.uuid4().hex}.{ext}"
    chemin = os.path.join(current_app.config["UPLOAD_FOLDER"], secure_filename(nom_securise))
    file_storage.save(chemin)
    return nom_securise


def supprimer(filename: str | None) -> None:
    if not filename:
        return
    chemin = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    try:
        if os.path.isfile(chemin):
            os.remove(chemin)
    except OSError:
        pass  # best-effort
