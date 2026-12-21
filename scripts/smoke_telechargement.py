import io
import sys
import zipfile
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

# 1. Page Sauvegarde : verifier que les nouveaux boutons sont presents
r = c.get("/sauvegarde/")
html = r.get_data(as_text=True)
print("GET /sauvegarde/ :", r.status_code)
for label in [
    "Sauvegarde complète",
    "Télécharger la sauvegarde complète",
    "Base de données",
    "Images des items",
    "fichiers · ",
]:
    print(f"  Contient '{label}' : {label in html}")

# 2. /sauvegarde/uploads.zip
r = c.get("/sauvegarde/uploads.zip")
print(f"\nGET /sauvegarde/uploads.zip : {r.status_code}, taille = {len(r.data)} octets")
print(f"  Content-Type   : {r.headers.get('Content-Type')}")
print(f"  Disposition    : {r.headers.get('Content-Disposition')}")
# Verifier le contenu du ZIP
zf = zipfile.ZipFile(io.BytesIO(r.data))
print(f"  Nb fichiers    : {len(zf.namelist())}")
print(f"  Premier       : {zf.namelist()[0] if zf.namelist() else 'aucun'}")

# 3. /sauvegarde/complete.zip
r = c.get("/sauvegarde/complete.zip")
print(f"\nGET /sauvegarde/complete.zip : {r.status_code}, taille = {len(r.data)} octets")
zf = zipfile.ZipFile(io.BytesIO(r.data))
noms = zf.namelist()
print(f"  Nb fichiers : {len(noms)}")
print(f"  Contient stock.db   : {'stock.db' in noms}")
print(f"  Contient LISEZ_MOI  : {'LISEZ_MOI.txt' in noms}")
nb_uploads = sum(1 for n in noms if n.startswith("static/uploads/"))
print(f"  Nb images dans le ZIP : {nb_uploads}")

# Verifier que le README contient bien la procedure
readme = zf.read("LISEZ_MOI.txt").decode("utf-8")
print(f"  README contient procedure restauration : {'Procédure de restauration' in readme}")
