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
from models import Parametres, db
from routes.auth import login_required

parametres_bp = Blueprint("parametres", __name__, url_prefix="/parametres")


def _stringify_int(valeur, defaut=None):
    try:
        return int(valeur)
    except (TypeError, ValueError):
        return defaut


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

    return render_template(
        "parametres.html",
        p=p,
        demarrage_auto=startup_service.est_actif(),
    )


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
    erreur = None
    try:
        with zipfile.ZipFile(zip_path) as zf:
            noms = set(zf.namelist())
            if "app.py" not in noms and "wsgi.py" not in noms:
                erreur = (
                    "Le ZIP ne ressemble pas à une archive DentalStock "
                    "(absence de app.py / wsgi.py à la racine)."
                )
    except zipfile.BadZipFile:
        erreur = "Le fichier n'est pas un ZIP valide."

    if erreur:
        try:
            zip_path.unlink(missing_ok=True)
        except OSError:
            pass
        flash(erreur, "danger")
        return redirect(url_for("parametres.editer"))

    # Lance l'installateur via wscript + VBS = détachement complet et fiable sur Windows.
    # subprocess.Popen avec DETACHED_PROCESS est inconsistant ; le VBS via WScript.Run
    # garantit que le processus survit à l'arrêt de Flask qui suivra.
    project_dir = Path(current_app.root_path)
    installer_bat = project_dir / "deploiement" / "installer_mise_a_jour.bat"
    lanceur_vbs = project_dir / "deploiement" / "lancer_installer_silencieux.vbs"

    if not installer_bat.exists() or not lanceur_vbs.exists():
        flash(
            "Installateur ou lanceur VBS introuvable dans deploiement\\. "
            "Réinstallez DentalStock pour les rétablir.",
            "danger",
        )
        return redirect(url_for("parametres.editer"))

    try:
        # wscript exécute le VBS et termine immédiatement (le VBS utilise
        # WshShell.Run avec wait=False, donc le bat est détaché).
        subprocess.Popen(
            ["wscript", str(lanceur_vbs), str(zip_path)],
            cwd=str(project_dir),
            close_fds=True,
        )
    except Exception as e:
        flash(f"Échec du lancement de l'installateur : {e}", "danger")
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
