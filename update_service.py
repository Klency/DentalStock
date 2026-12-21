"""Vérification et téléchargement des mises à jour depuis les Releases GitHub.

L'application interroge la dernière Release publiée sur le dépôt public, compare
le numéro de version au sien, et — si une version plus récente existe — télécharge
l'archive ZIP de mise à jour (asset dont le nom contient « maj ») pour l'appliquer
via l'installateur habituel (qui sauvegarde les données et redémarre l'app).

Aucune dépendance externe : on utilise uniquement la bibliothèque standard.
Aucune donnée personnelle n'est envoyée (User-Agent générique, requêtes GET
publiques vers GitHub uniquement).
"""

import json
import ssl
import tempfile
import urllib.request
from pathlib import Path

from config import Config

_API_LATEST = "https://api.github.com/repos/{repo}/releases/latest"
_USER_AGENT = "DentalStock-Updater"
# L'asset de mise à jour légère porte « maj » dans son nom (ex. DentalStock-maj-v1.2.0.zip)
_MOT_CLE_ASSET = "maj"


def version_tuple(v):
    """'1.2.0' -> (1, 2, 0). Tolère un préfixe 'v' et des parties non numériques."""
    nums = []
    for part in str(v).lstrip("vV").split("."):
        chiffres = ""
        for c in part:
            if c.isdigit():
                chiffres += c
            else:
                break
        nums.append(int(chiffres) if chiffres else 0)
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums[:3])


def version_actuelle():
    return getattr(Config, "VERSION", "0.0.0")


def _contexte_ssl():
    # Contexte TLS par défaut : sur Windows, il charge le magasin de certificats
    # du système, ce qui permet de valider le certificat de GitHub.
    return ssl.create_default_context()


def _requete_json(url, timeout=15):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": _USER_AGENT, "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=timeout, context=_contexte_ssl()) as rep:
        return json.loads(rep.read().decode("utf-8"))


def verifier():
    """Interroge la dernière Release et renvoie un dictionnaire :

        ok                -> True si GitHub a répondu
        erreur            -> message si échec (sinon None)
        version_actuelle  -> version installée
        version_distante  -> version de la dernière Release (sans 'v')
        tag               -> tag de la Release (ex. 'v1.2.0')
        notes             -> notes de version
        maj_disponible    -> True si la version distante est plus récente
        url_zip           -> URL de l'asset de mise à jour (ou None)
    """
    courante = version_actuelle()
    info = {
        "ok": False,
        "erreur": None,
        "version_actuelle": courante,
        "version_distante": None,
        "tag": None,
        "notes": None,
        "maj_disponible": False,
        "url_zip": None,
    }

    repo = getattr(Config, "GITHUB_REPO", "")
    if not repo:
        info["erreur"] = "Dépôt GitHub non configuré."
        return info

    try:
        data = _requete_json(_API_LATEST.format(repo=repo))
    except Exception as e:  # réseau coupé, pas de release, etc.
        info["erreur"] = "Impossible de contacter GitHub : %s" % e
        return info

    tag = (data.get("tag_name") or "").strip()
    info["tag"] = tag
    info["version_distante"] = tag.lstrip("vV") or None
    info["notes"] = (data.get("body") or "").strip() or None
    info["ok"] = True

    # Asset de mise à jour légère : nom contenant « maj » et se terminant par .zip
    for asset in data.get("assets", []):
        nom = (asset.get("name") or "").lower()
        if _MOT_CLE_ASSET in nom and nom.endswith(".zip"):
            info["url_zip"] = asset.get("browser_download_url")
            break

    if info["version_distante"]:
        info["maj_disponible"] = version_tuple(info["version_distante"]) > version_tuple(courante)

    return info


def telecharger_zip(url, timeout=180):
    """Télécharge l'asset ZIP dans un fichier temporaire et renvoie son chemin."""
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    dest = Path(tempfile.gettempdir()) / "dentalstock_maj_github.zip"
    with urllib.request.urlopen(req, timeout=timeout, context=_contexte_ssl()) as rep:
        with open(dest, "wb") as f:
            while True:
                bloc = rep.read(65536)
                if not bloc:
                    break
                f.write(bloc)
    return dest
