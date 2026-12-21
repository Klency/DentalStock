import io
import sys
import zipfile
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

# 1. La page Parametres doit contenir le formulaire d'upload
r = c.get("/parametres/")
html = r.get_data(as_text=True)
print(f"GET /parametres/ : {r.status_code}")
print(f"Contient form-update : {'id=\"form-update\"' in html}")
print(f"Contient input file archive_zip : {'name=\"archive_zip\"' in html}")
print(f"Contient bouton Lancer la mise a jour : {'Lancer la mise à jour' in html}")

# 2. POST sans fichier doit echouer proprement
r = c.post("/parametres/mise-a-jour", data={}, follow_redirects=True)
print(f"\nPOST /parametres/mise-a-jour (sans fichier) : {r.status_code}")
print(f"Message d'erreur present : {'Aucun fichier sélectionné' in r.get_data(as_text=True)}")

# 3. POST avec un fichier qui n'est pas un ZIP
r = c.post(
    "/parametres/mise-a-jour",
    data={"archive_zip": (io.BytesIO(b"pas un zip"), "test.txt")},
    content_type="multipart/form-data",
    follow_redirects=True,
)
print(f"\nPOST avec .txt : {r.status_code}")
print(f"Message extension : {'doit être un .zip' in r.get_data(as_text=True)}")

# 4. POST avec un ZIP INVALIDE (sans app.py)
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as zf:
    zf.writestr("readme.txt", "hello")
buf.seek(0)
r = c.post(
    "/parametres/mise-a-jour",
    data={"archive_zip": (buf, "fake.zip")},
    content_type="multipart/form-data",
    follow_redirects=True,
)
print(f"\nPOST ZIP sans app.py : {r.status_code}")
print(f"Message validation : {'ne ressemble pas' in r.get_data(as_text=True)}")
