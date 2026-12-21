import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from models import Fournisseur

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

with app.app_context():
    fid = Fournisseur.query.filter_by(nom="DENTAL CARE FENUA").first().id

r = c.get(f"/commandes/fournisseur/{fid}")
html = r.get_data(as_text=True)
print("GET preview:", r.status_code)
print("Contient boutons +/- :", "btn-quantite" in html)
print("Contient inputs qte_ :", 'id="qte_' in html)
print("Contient ITEMS_DATA  :", "ITEMS_DATA" in html)
print("Contient name=quantite_ :", 'name="quantite_' in html)
print("Contient JS clamp    :", "function clamp" in html)
