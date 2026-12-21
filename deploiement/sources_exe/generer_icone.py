"""Genere dentalstock.ico (disque bleu + croix medicale blanche), identique a
l'icone de la zone de notification (voir tray.py / creer_icone_image).

Utilise pour donner une vraie icone aux fichiers DentalStock.exe et
"Installation DentalStock.exe".

Lancement :
    python_embed\\python.exe deploiement\\sources_exe\\generer_icone.py
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

# Le .ico final est ecrit a la racine du projet (parent de deploiement\sources_exe)
RACINE = Path(__file__).resolve().parents[2]
SORTIE = RACINE / "dentalstock.ico"


def dessiner(taille: int) -> Image.Image:
    """Dessine l'icone (disque bleu + croix blanche) a la taille demandee."""
    img = Image.new("RGBA", (taille, taille), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    e = taille / 64.0  # facteur d'echelle base sur le dessin 64x64 de tray.py
    # Disque bleu Bootstrap (#0d6efd)
    d.ellipse([2 * e, 2 * e, 62 * e, 62 * e], fill="#0d6efd")
    # Croix blanche centree
    d.rectangle([28 * e, 14 * e, 36 * e, 50 * e], fill="white")
    d.rectangle([14 * e, 28 * e, 50 * e, 36 * e], fill="white")
    return img


def main() -> None:
    base = dessiner(256)
    # On embarque plusieurs resolutions dans le .ico (Windows choisit la bonne)
    tailles = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    base.save(SORTIE, format="ICO", sizes=tailles)
    print(f"Icone generee : {SORTIE}")


if __name__ == "__main__":
    main()
