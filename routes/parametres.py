import os
import subprocess
import tempfile
import zipfile
from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

import startup_service
import update_service
from config import Config
from models import Parametres, db
from routes.auth import login_required

parametres_bp = Blueprint("parametres", __name__, url_prefix="/parametres")


def _stringify_int(valeur, defaut=None):
    try:
        return int(valeur)
    except (TypeError, ValueError):
        return defaut


def _rendre_parametres(maj_info=None):
    """Rendu de la page des réglages, avec éventuellement le résultat d'une
    vérification de mise à jour (maj_info)."""
    return render_template(
        "parametres.html",
        p=Parametres.get(),
        demarrage_auto=startup_service.est_actif(),
        version=getattr(Config, "VERSION", "?"),
        maj_info=maj_info,
    )


def _valider_zip_dentalstock(zip_path):
    """Retourne un message d'erreur si le ZIP n'est pas une archive DentalStock
    valide, sinon None."""
    try:
        with zipfile.ZipFile(zip_path) as zf:
            noms = set(zf.namelist())
            if "app.py" not in noms and "wsgi.py" not in noms:
                return (
                    "Le ZIP ne ressemble pas à une archive DentalStock "
                    "(absence de app.py / wsgi.py à la racine)."
                )
    except zipfile.BadZipFile:
        return "Le fichier n'est pas un ZIP valide."
    return None


def _lancer_installateur(zip_path):
    """Lance l'installateur de mise à jour, détaché, avec le ZIP fourni.

    Renvoie None si le lancement a réussi (le serveur va s'arrêter juste après),
    sinon un message d'erreur.
    """
    project_dir = Path(current_app.root_path)
    installer_bat = project_dir / "deploiement" / "installer_mise_a_jour.bat"
    lanceur_vbs = project_dir / "deploiement" / "lancer_installer_silencieux.vbs"

    if not installer_bat.exists() or not lanceur_vbs.exists():
        return (
            "Installateur ou lanceur VBS introuvable dans deploiement\\. "
            "Réinstallez DentalStock pour les rétablir."
        )

    try:
        # wscript exécute le VBS et termine immédiatement (le VBS utilise
        # WshShell.Run avec wait=False, donc le bat est détaché et survit à
        # l'arrêt de Flask qui suivra).
        subprocess.Popen(
            ["wscript", str(lanceur_vbs), str(zip_path)],
            cwd=str(project_dir),
            close_fds=True,
        )
    except Exception as e:
        return "Échec du lancement de l'installateur : %s" % e
    return None


@parametres_bp.route("/", methods=["GET", "POST"])
@login_required
def editer():
    p = Parametres.get()

    if request.method == "POST":
        p.cabinet_nom = request.form.get("cabinet_nom", "").strip() or None
        p.cabinet_signature = request.form.get("cabinet_signature", "").strip() or None
        p.smtp_host = request.form.get("smtp_host", "").strip() or None
        p.smtp_port = _stringify_int(request.form.get("smtp_port"), 587)
        p.smtp_user = request.form.get("smtp_user", "").strip() or None
        p.smtp_from = request.form.get("smtp_from", "").strip() or None

        # SMTP password : ne l'écrase que si un nouveau est saisi
        nouveau_smtp_pwd = request.form.get("smtp_password", "")
        if nouveau_smtp_pwd:
            p.smtp_password = nouveau_smtp_pwd.replace(" ", "")  # Gmail copie souvent avec espaces

        # Mot de passe d'accès à l'app : double saisie obligatoire si changé
        nouveau = request.form.get("app_password", "")
        confirmation = request.form.get("app_password_confirm", "")
        if nouveau or confirmation:
            if nouveau != confirmation:
                flash("Les deux mots de passe d'accès ne correspondent pas — non modifié.", "danger")
            elif len(nouveau) < 4:
                flash("Mot de passe trop court (4 caractères minimum) — non modifié.", "warning")
            else:
                p.app_password = nouveau

        db.session.commit()

        # Réappliquer immédiatement les nouveaux paramètres à l'app en cours
        from app import appliquer_parametres_db
        appliquer_parametres_db(current_app._get_current_object())

        # Démarrage automatique au boot : on met le raccourci shell:startup
        # en cohérence avec la case cochée (source de vérité = le système).
        voulu = request.form.get("demarrage_auto") is not None
        ok, msg = startup_service.definir(voulu)
        if msg:
            flash(msg, "success" if ok else "warning")

        flash("Paramètres enregistrés.", "success")
        return redirect(url_for("parametres.editer"))

    return _rendre_parametres()


@parametres_bp.route("/mise-a-jour", methods=["POST"])
@login_required
def mise_a_jour():
    """Reçoit un ZIP de mise à jour, le valide, puis lance l'installateur en mode auto.

    L'installateur tournera dans un processus indépendant qui survivra à
    l'arrêt du serveur Flask (qu'il tuera lui-même au passage).
    """
    fichier = request.files.get("archive_zip")
    if fichier is None or not fichier.filename:
        flash("Aucun fichier sélectionné.", "warning")
        return redirect(url_for("parametres.editer"))

    if not fichier.filename.lower().endswith(".zip"):
        flash("Le fichier doit être un .zip.", "danger")
        return redirect(url_for("parametres.editer"))

    # Sauvegarde le ZIP dans un dossier temporaire (pas dans le projet, car
    # l'installateur va manipuler le projet)
    zip_path = Path(tempfile.gettempdir()) / f"dentalstock_maj_{os.getpid()}.zip"
    fichier.save(str(zip_path))

    # Validation : le ZIP doit contenir app.py ou wsgi.py à la racine
    erreur = _valider_zip_dentalstock(zip_path)
    if erreur:
        try:
            zip_path.unlink(missing_ok=True)
        except OSError:
            pass
        flash(erreur, "danger")
        return redirect(url_for("parametres.editer"))

    erreur = _lancer_installateur(zip_path)
    if erreur:
        flash(erreur, "danger")
        return redirect(url_for("parametres.editer"))

    return render_template("mise_a_jour_en_cours.html")


@parametres_bp.route("/verifier-maj", methods=["GET"])
@login_required
def verifier_maj():
    """Interroge GitHub pour savoir si une version plus récente est disponible,
    puis réaffiche la page des réglages avec le résultat."""
    return _rendre_parametres(maj_info=update_service.verifier())


@parametres_bp.route("/mise-a-jour-en-ligne", methods=["POST"])
@login_required
def installer_maj():
    """Télécharge la mise à jour depuis la dernière Release GitHub et l'applique."""
    info = update_service.verifier()

    if not info["ok"]:
        flash(info["erreur"] or "Vérification des mises à jour impossible.", "danger")
        return redirect(url_for("parametres.editer"))
    if not info["maj_disponible"]:
        flash(
            "Vous avez déjà la dernière version (%s)." % info["version_actuelle"],
            "info",
        )
        return redirect(url_for("parametres.editer"))
    if not info["url_zip"]:
        flash(
            "La version %s est disponible, mais aucun fichier de mise à jour "
            "n'y est attaché. Utilisez la mise à jour par fichier." % info["version_distante"],
            "warning",
        )
        return redirect(url_for("parametres.editer"))

    try:
        zip_path = update_service.telecharger_zip(info["url_zip"])
    except Exception as e:
        flash("Échec du téléchargement de la mise à jour : %s" % e, "danger")
        return redirect(url_for("parametres.editer"))

    erreur = _valider_zip_dentalstock(zip_path)
    if erreur:
        try:
            Path(zip_path).unlink(missing_ok=True)
        except OSError:
            pass
        flash("Mise à jour téléchargée invalide : %s" % erreur, "danger")
        return redirect(url_for("parametres.editer"))

    erreur = _lancer_installateur(zip_path)
    if erreur:
        flash(erreur, "danger")
        return redirect(url_for("parametres.editer"))

    return render_template("mise_a_jour_en_cours.html")


@parametres_bp.route("/redemarrer", methods=["POST"])
@login_required
def redemarrer():
    """Tue les processus Python du projet et relance le serveur via le tray."""
    project_dir = Path(current_app.root_path)
    lanceur_vbs = project_dir / "deploiement" / "lancer_redemarrage_silencieux.vbs"
    redemarrer_bat = project_dir / "deploiement" / "redemarrer.bat"

    if not lanceur_vbs.exists() or not redemarrer_bat.exists():
        flash(
            "Scripts de redémarrage introuvables dans deploiement\\. "
            "Réinstallez DentalStock pour les rétablir.",
            "danger",
        )
        return redirect(url_for("parametres.editer"))

    try:
        subprocess.Popen(
            ["wscript", str(lanceur_vbs)],
            cwd=str(project_dir),
            close_fds=True,
        )
    except Exception as e:
        flash(f"Échec du lancement du redémarrage : {e}", "danger")
        return redirect(url_for("parametres.editer"))

    return render_template("redemarrage_en_cours.html")
