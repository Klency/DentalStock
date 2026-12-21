import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from pathlib import Path

# Verifie que la route et les artefacts existent et sont coherents
from app import create_app

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

# La page parametres doit toujours bien charger
r = c.get("/parametres/")
print(f"GET /parametres/ : {r.status_code}")
print(f"Contient le formulaire d'upload : {'archive_zip' in r.get_data(as_text=True)}")

# Le VBS doit exister
vbs = Path("deploiement/lancer_installer_silencieux.vbs")
print(f"\nVBS present     : {vbs.exists()} ({vbs})")
print(f"BAT installer   : {Path('deploiement/installer_mise_a_jour.bat').exists()}")
print(f"Tray launcher   : {Path('lancer_dentalstock.vbs').exists()}")

# Verification rapide du contenu VBS
if vbs.exists():
    content = vbs.read_text(encoding="utf-8")
    print(f"  VBS utilise WshShell.Run     : {'WshShell.Run' in content}")
    print(f"  VBS mode hidden + no-wait    : {'cmd, 0, False' in content}")
    print(f"  VBS verifie batPath          : {'FSO.FileExists(batPath)' in content}")
