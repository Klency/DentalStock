"""Lance DentalStock en mode silencieux, piloté par un icône dans la zone de notification.

Démarrage typique :
    venv\\Scripts\\pythonw.exe tray.py
ou via le lanceur lancer_dentalstock.vbs (recommandé pour les utilisateurs).
"""
import logging
import os
import socket
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

import pystray
from PIL import Image, ImageDraw, ImageFont
from waitress import serve

from app import create_app

BASE_DIR = Path(__file__).parent
PORT = 5000

# Logs (pythonw.exe n'a pas de console : on écrit dans un fichier)
logging.basicConfig(
    filename=BASE_DIR / "tray.log",
    filemode="a",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)


def trouver_ip_lan() -> str:
    """Retourne l'IP locale du PC sur le LAN (ou 127.0.0.1 si offline)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def port_deja_pris(port: int) -> bool:
    """True si un autre processus écoute déjà sur ce port (= app déjà lancée)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("0.0.0.0", port))
        return False
    except OSError:
        return True
    finally:
        s.close()


def creer_icone_image() -> Image.Image:
    """Génère un PNG 64x64 servant d'icône : disque bleu avec une croix médicale blanche."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Disque bleu Bootstrap
    d.ellipse([2, 2, 62, 62], fill="#0d6efd")
    # Croix blanche centrée
    d.rectangle([28, 14, 36, 50], fill="white")
    d.rectangle([14, 28, 50, 36], fill="white")
    return img


def lancer_serveur():
    """Démarre Waitress (bloquant ; on l'appelle dans un thread daemon)."""
    try:
        app = create_app()
        logging.info("Demarrage Waitress sur 0.0.0.0:%s", PORT)
        serve(app, listen=f"0.0.0.0:{PORT}", threads=4, ident="DentalStock", _quiet=True)
    except Exception:
        logging.exception("Erreur fatale du serveur Waitress")


def copier_dans_presse_papier(texte: str):
    """Copie du texte via la commande clip de Windows."""
    try:
        subprocess.run(
            ["clip"],
            input=texte.encode("utf-16-le"),  # clip attend de l'UTF-16
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except Exception:
        logging.exception("Echec copie presse-papier")


def main():
    # Une seule instance à la fois
    if port_deja_pris(PORT):
        logging.warning("Port %s deja pris -- ouverture du navigateur sur l'instance existante.", PORT)
        webbrowser.open(f"http://localhost:{PORT}")
        return

    ip_lan = trouver_ip_lan()
    url_locale = f"http://localhost:{PORT}"
    url_lan = f"http://{ip_lan}:{PORT}"
    logging.info("URL locale : %s | URL LAN : %s", url_locale, url_lan)

    # Lance le serveur en arrière-plan
    threading.Thread(target=lancer_serveur, daemon=True).start()

    # --- Actions du menu tray ---
    def action_ouvrir(icon, item):
        webbrowser.open(url_locale)

    def action_copier_lan(icon, item):
        copier_dans_presse_papier(url_lan)
        icon.notify(f"Adresse copiée : {url_lan}", "DentalStock")

    def action_quitter(icon, item):
        logging.info("Arret demande via l'icone tray.")
        icon.stop()
        # Force l'arrêt du thread Waitress (daemon thread + os._exit)
        os._exit(0)

    menu = pystray.Menu(
        pystray.MenuItem("Ouvrir DentalStock", action_ouvrir, default=True),
        pystray.MenuItem(f"Copier l'adresse LAN  ({ip_lan})", action_copier_lan),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quitter", action_quitter),
    )

    icon = pystray.Icon(
        "DentalStock",
        icon=creer_icone_image(),
        title=f"DentalStock — {url_lan}",
        menu=menu,
    )
    logging.info("Icone systeme demarree.")
    icon.run()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logging.exception("Erreur fatale dans main()")
        raise
