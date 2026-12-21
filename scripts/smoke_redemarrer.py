import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from pathlib import Path

from app import create_app

# Verification des fichiers
print("--- Artefacts ---")
fichiers = [
    "deploiement/redemarrer.bat",
    "deploiement/lancer_redemarrage_silencieux.vbs",
    "templates/redemarrage_en_cours.html",
]
for f in fichiers:
    p = Path(f)
    print(f"  {f}: {'OK' if p.exists() else 'MANQUANT'} ({p.stat().st_size} octets)" if p.exists() else f"  {f}: MANQUANT")

# Verification du routing
app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

# Le menu doit contenir le bouton Relancer
r = c.get("/")
html = c.get("/parametres/").get_data(as_text=True)
print(f"\n--- UI ---")
print(f"  Bouton 'Relancer' dans le menu : {'>Relancer<' in html}")
print(f"  URL d'action correcte          : {'/parametres/redemarrer' in html}")

# La route POST existe (sans la lancer reellement evidemment)
import inspect
from routes.parametres import redemarrer
print(f"  Route /parametres/redemarrer chargee : {callable(redemarrer)}")
