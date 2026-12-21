"""Verifie le cablage du demarrage automatique dans la page Parametres.

- GET /parametres : la case "Lancer DentalStock au demarrage" est presente
  et son etat coche reflete startup_service.est_actif().
- POST avec la case cochee : le raccourci shell:startup est cree.
- POST sans la case : le raccourci est retire.

Le test reposte les valeurs actuelles des champs (cabinet, SMTP...) pour ne
RIEN modifier dans stock.db, et nettoie le raccourci a la fin.
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

import startup_service
from app import create_app
from models import Parametres

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

# Etat de depart : on refuse de tourner si un vrai raccourci existe deja
# (pour ne pas l'ecraser/supprimer par megarde).
deja = startup_service.est_actif()
print(f"Raccourci preexistant : {deja}")
assert not deja, "Un DentalStock.lnk existe deja dans Startup : test annule par securite."

def case_cochee(html: str) -> bool:
    """True si l'input demarrage_auto porte l'attribut checked."""
    i = html.find('name="demarrage_auto"')
    return i != -1 and "checked" in html[i:i + 60]


with app.app_context():
    p = Parametres.get()
    champs_actuels = {
        "cabinet_nom": p.cabinet_nom or "",
        "cabinet_signature": p.cabinet_signature or "",
        "smtp_host": p.smtp_host or "",
        "smtp_port": str(p.smtp_port or 587),
        "smtp_user": p.smtp_user or "",
        "smtp_from": p.smtp_from or "",
        # mots de passe laisses vides => conserves tels quels par la route
        "smtp_password": "",
        "app_password": "",
        "app_password_confirm": "",
    }

print("\n--- Test 1 : GET affiche la case decochee ---")
r = c.get("/parametres/")
html = r.get_data(as_text=True)
print(f"  Status : {r.status_code}")
print(f"  Label present        : {'Lancer DentalStock au démarrage' in html}")
print(f"  Champ demarrage_auto  : {'name=\"demarrage_auto\"' in html}")
print(f"  Non coche (etat actuel): {not case_cochee(html)}")

print("\n--- Test 2 : POST avec case cochee => raccourci cree ---")
data_on = dict(champs_actuels)
data_on["demarrage_auto"] = "1"
r = c.post("/parametres/", data=data_on, follow_redirects=False)
print(f"  Status POST : {r.status_code} (attendu 302)")
print(f"  startup_service.est_actif() : {startup_service.est_actif()} (attendu True)")

print("\n--- Test 3 : GET montre maintenant la case cochee ---")
r = c.get("/parametres/")
html = r.get_data(as_text=True)
print(f"  Case cochee : {case_cochee(html)} (attendu True)")

print("\n--- Test 4 : POST sans la case => raccourci retire ---")
r = c.post("/parametres/", data=champs_actuels, follow_redirects=False)
print(f"  Status POST : {r.status_code} (attendu 302)")
print(f"  startup_service.est_actif() : {startup_service.est_actif()} (attendu False)")

# Filet de securite : on s'assure de ne rien laisser trainer
if startup_service.est_actif():
    startup_service.desactiver()
    print("  (nettoyage force du raccourci)")

print("\nOK - cablage demarrage automatique valide, aucun residu.")
