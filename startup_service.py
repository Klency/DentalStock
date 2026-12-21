"""Gestion du démarrage automatique de DentalStock au boot de Windows.

Le « démarrage automatique » consiste simplement à placer (ou retirer) un
raccourci `DentalStock.lnk` dans le dossier de démarrage de l'utilisateur
courant (`shell:startup`). Ce raccourci pointe vers `lancer_dentalstock.vbs`,
qui démarre l'app en mode icône (sans fenêtre, sans ouvrir le navigateur) —
idéal au démarrage de la session.

La source de vérité est le système de fichiers (présence du .lnk), pas la base
de données : impossible donc d'avoir un état incohérent entre l'app et Windows.

Le raccourci est créé via le COM `WScript.Shell` piloté par PowerShell, ce qui
évite d'ajouter une dépendance Python (pywin32) au projet.
"""
import os
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VBS = BASE_DIR / "lancer_dentalstock.vbs"
ICO = BASE_DIR / "dentalstock.ico"
NOM_RACCOURCI = "DentalStock.lnk"

# Pas de fenêtre console quand on est lancé depuis pythonw.exe
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _est_windows() -> bool:
    return os.name == "nt"


def dossier_demarrage() -> Path:
    """Retourne le dossier shell:startup de l'utilisateur courant."""
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    # Repli (très rare) : on demande à Windows
    return Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def chemin_raccourci() -> Path:
    return dossier_demarrage() / NOM_RACCOURCI


def est_actif() -> bool:
    """True si le raccourci de démarrage automatique existe."""
    try:
        return chemin_raccourci().exists()
    except OSError:
        return False


def _ps_quote(valeur: str) -> str:
    """Encadre une chaîne pour PowerShell en guillemets simples (échappe les ')."""
    return "'" + str(valeur).replace("'", "''") + "'"


def activer() -> tuple[bool, str]:
    """Crée le raccourci de démarrage automatique. Retourne (succès, message)."""
    if not _est_windows():
        return False, "Le démarrage automatique n'est disponible que sous Windows."
    if not VBS.exists():
        return False, f"Fichier introuvable : {VBS.name}. Démarrage automatique non activé."

    lnk = chemin_raccourci()
    try:
        lnk.parent.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return False, f"Dossier de démarrage inaccessible : {e}"

    icone = f"$s.IconLocation={_ps_quote(str(ICO))};" if ICO.exists() else ""
    ps = (
        "$w=New-Object -ComObject WScript.Shell;"
        f"$s=$w.CreateShortcut({_ps_quote(str(lnk))});"
        f"$s.TargetPath={_ps_quote(str(VBS))};"
        f"$s.WorkingDirectory={_ps_quote(str(BASE_DIR))};"
        f"{icone}"
        "$s.Description='Demarrage automatique de DentalStock';"
        "$s.Save()"
    )
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
            creationflags=_NO_WINDOW,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"Échec de création du raccourci : {e}"

    if r.returncode != 0 or not lnk.exists():
        detail = (r.stderr or r.stdout or "").strip()
        return False, f"Échec de création du raccourci de démarrage. {detail}".strip()

    return True, "Démarrage automatique activé (DentalStock se lancera à l'ouverture de session)."


def desactiver() -> tuple[bool, str]:
    """Supprime le raccourci de démarrage automatique. Retourne (succès, message)."""
    lnk = chemin_raccourci()
    try:
        if lnk.exists():
            lnk.unlink()
        return True, "Démarrage automatique désactivé."
    except OSError as e:
        return False, f"Impossible de retirer le raccourci de démarrage : {e}"


def definir(actif: bool) -> tuple[bool, str | None]:
    """Met l'état en cohérence avec la valeur voulue.

    Retourne (succès, message) ; message vaut None si rien n'a changé.
    """
    actuel = est_actif()
    if actif and not actuel:
        return activer()
    if not actif and actuel:
        return desactiver()
    return True, None


# Permet un test rapide en ligne de commande :
#   python startup_service.py [on|off|status]
if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "status"
    if action == "on":
        print(activer())
    elif action == "off":
        print(desactiver())
    else:
        print("actif :", est_actif(), "| raccourci :", chemin_raccourci())
