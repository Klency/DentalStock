import os
import secrets

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _lire_version() -> str:
    """Version de l'application, lue dans le fichier « VERSION » à la racine.

    Ce fichier est inclus dans les mises à jour (contrairement à config.py),
    donc la version se met bien à jour en même temps que le code.
    """
    try:
        with open(os.path.join(BASE_DIR, "VERSION"), "r", encoding="utf-8") as f:
            v = f.read().strip()
        return v or "0.0.0"
    except OSError:
        return "0.0.0"


# La clé secrète signe les cookies de session : elle ne doit JAMAIS être
# publiée ni partagée. Chaque installation génère la sienne au premier
# lancement, stockée dans un fichier local « .secret_key » (ignoré par git).
_SECRET_KEY_FILE = os.path.join(BASE_DIR, ".secret_key")


def _charger_ou_creer_secret_key() -> str:
    """Retourne la clé secrète : variable d'env, sinon fichier local, sinon
    génère une nouvelle clé aléatoire et l'enregistre."""
    cle = os.environ.get("DENTALSTOCK_SECRET_KEY")
    if cle:
        return cle
    try:
        with open(_SECRET_KEY_FILE, "r", encoding="utf-8") as f:
            cle = f.read().strip()
        if cle:
            return cle
    except OSError:
        pass
    cle = secrets.token_hex(32)
    try:
        with open(_SECRET_KEY_FILE, "w", encoding="utf-8") as f:
            f.write(cle)
    except OSError:
        pass  # non inscriptible : clé gardée en mémoire pour cette session
    return cle


class Config:
    # ----- Version et mises à jour -----
    # Version courante (lue dans le fichier VERSION). Sert à comparer avec la
    # dernière Release GitHub pour proposer une mise à jour dans l'application.
    VERSION = _lire_version()
    # Dépôt GitHub où sont publiées les Releases de mise à jour (public).
    GITHUB_REPO = "Klency/DentalStock"

    # ----- Accès à l'application -----
    # Mot de passe par défaut au tout premier démarrage. À CHANGER aussitôt
    # dans l'application : Réglages > Paramètres. (La valeur réelle est ensuite
    # stockée dans la base locale, pas ici.)
    APP_PASSWORD = "1234"

    # Clé de signature des sessions : propre à chaque installation, jamais
    # versionnée (voir _charger_ou_creer_secret_key ci-dessus).
    SECRET_KEY = _charger_ou_creer_secret_key()

    # ----- Identité du cabinet (utilisée dans les mails fournisseurs) -----
    CABINET_NOM = "Cabinet Dentaire"
    CABINET_SIGNATURE = "Cordialement,\nLe Cabinet Dentaire"

    # ----- Base de données -----
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'stock.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ----- SMTP Gmail -----
    # IMPORTANT : Gmail n'accepte pas le mot de passe normal du compte.
    # Il faut générer un « mot de passe d'application » (16 caractères) :
    #   1. Activer la double authentification sur le compte Google
    #      → https://myaccount.google.com/security
    #   2. Générer un mot de passe d'application
    #      → https://myaccount.google.com/apppasswords
    #   3. Le renseigner dans l'application : Réglages > Paramètres
    #      (de préférence là plutôt qu'ici, pour ne rien mettre en clair ici).
    SMTP_HOST = "smtp.gmail.com"
    SMTP_PORT = 587
    SMTP_USER = ""           # ex: cabinet.dupont@gmail.com
    SMTP_PASSWORD = ""       # mot de passe d'application 16 caractères
    SMTP_FROM = ""           # adresse expéditeur visible (souvent = SMTP_USER)
