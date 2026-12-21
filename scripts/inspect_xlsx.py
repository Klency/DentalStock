"""Inspecte le fichier Excel et prepare l'import."""
import json
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl

XLSX = Path(r"C:\Users\Mana\Downloads\Commandes_Fournisseurs_Corrige.xlsx")
OUT = Path(__file__).parent / "import_data.json"

wb = openpyxl.load_workbook(XLSX, data_only=True)
ws = wb.active

groupes = defaultdict(list)
emails = {}
for row in ws.iter_rows(min_row=2, values_only=True):
    fournisseur, email, nom_item = row[0], row[1], row[2]
    if not fournisseur or not nom_item:
        continue
    fournisseur = str(fournisseur).strip()
    nom_item = str(nom_item).strip()
    if email:
        emails[fournisseur] = str(email).strip()
    groupes[fournisseur].append(nom_item)

data = {
    "fournisseurs": [
        {"nom": f, "email": emails.get(f, ""), "items": sorted(set(items))}
        for f, items in sorted(groupes.items())
    ]
}
with OUT.open("w", encoding="utf-8") as fp:
    json.dump(data, fp, ensure_ascii=False, indent=2)

total = sum(len(set(g)) for g in groupes.values())
sys.stdout.reconfigure(encoding="utf-8")
print(f"TOTAL: {len(groupes)} fournisseurs / {total} items uniques\n")
for f in sorted(groupes.keys()):
    items_uniques = sorted(set(groupes[f]))
    print(f"--- {f} ({emails.get(f, 'pas d email')}) : {len(items_uniques)} items ---")
    for it in items_uniques:
        print(f"  - {it}")
    print()
