import os

from flask import Flask, redirect, url_for

from config import Config
from migrations import migrer
from models import Parametres, db
from routes.auth import auth_bp, login_required
from routes.categories import categories_bp
from routes.commandes import commandes_bp
from routes.fournisseurs import fournisseurs_bp
from routes.items import items_bp
from routes.parametres import parametres_bp
from routes.sauvegarde import sauvegarde_bp


UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "uploads")
# Plafond global d'upload : 50 Mo (couvre les images d'item ET les ZIP de mise à jour)
MAX_UPLOAD_MO = 50


def appliquer_parametres_db(app):
    """Charge les Parametres depuis la DB et écrase les valeurs de config.py."""
    p = Parametres.get()
    mapping = {
        "CABINET_NOM": p.cabinet_nom,
        "CABINET_SIGNATURE": p.cabinet_signature,
        "APP_PASSWORD": p.app_password,
        "SMTP_HOST": p.smtp_host,
        "SMTP_PORT": p.smtp_port,
        "SMTP_USER": p.smtp_user,
        "SMTP_PASSWORD": p.smtp_password,
        "SMTP_FROM": p.smtp_from,
    }
    for cle, valeur in mapping.items():
        if valeur:
            app.config[cle] = valeur


def _verifier_securite(app):
    """Affiche un avertissement console si les valeurs par défaut sont encore en place."""
    avertissements = []
    if app.config.get("APP_PASSWORD") == "1234":
        avertissements.append(
            "  - Le mot de passe d'acces est encore '1234' (valeur par defaut) "
            "-> changez-le dans Reglages > Parametres."
        )
    # La SECRET_KEY est generee automatiquement par installation (voir config.py),
    # donc aucun avertissement a prevoir ici.
    if avertissements:
        print()
        print("!" * 60)
        print("!! AVERTISSEMENTS DE SECURITE :")
        for msg in avertissements:
            print(msg)
        print("!" * 60)
        print()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MO * 1024 * 1024

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(items_bp)
    app.register_blueprint(fournisseurs_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(commandes_bp)
    app.register_blueprint(parametres_bp)
    app.register_blueprint(sauvegarde_bp)

    @app.route("/")
    @login_required
    def index():
        return redirect(url_for("items.liste"))

    with app.app_context():
        db.create_all()
        migrer()
        appliquer_parametres_db(app)

    _verifier_securite(app)
    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=5000, debug=False)
