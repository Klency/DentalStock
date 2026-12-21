import re
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

r = c.get("/sauvegarde/")
html = r.get_data(as_text=True)

print("GET /sauvegarde/ :", r.status_code)
print("Page contient 'built-in method' (bug) :", "built-in method" in html)

for label in ("Items", "Fournisseurs", "Mouvements", "Commandes"):
    m = re.search(rf'{label}\s*<span class="badge bg-secondary[^>]*>(\d+)</span>', html)
    print(f"  Badge {label}: {m.group(1) if m else 'NON TROUVE'}")
