import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from routes.commandes import _construire_html, _formater_ligne

print("--- Format texte ---")
avec_ref = {"reference": "REF123", "nom": "Gants nitrile M", "unite": "boîte"}
sans_ref = {"reference": "", "nom": "Drap examen", "unite": "rouleau"}
ligne_avec = _formater_ligne(avec_ref, 10)
ligne_sans = _formater_ligne(sans_ref, 5)
print(f"Avec ref : {ligne_avec!r}")
print(f"Sans ref : {ligne_sans!r}")

app = create_app()

print("\n--- HTML genere ---")
corps = "\n".join(["Bonjour,", "", ligne_avec, ligne_sans, "", "Cordialement,"])
html = _construire_html(corps)
print(html)

print("\n--- Verifications ---")
print(f"Format avec ref OK ('10 boite :  [REF123] Gants...') : {ligne_avec == '  - 10 boîte :  [REF123] Gants nitrile M'}")
print(f"Format sans ref OK ('5 rouleau :  Drap...')           : {ligne_sans == '  - 5 rouleau :  Drap examen'}")
print(f"Bold cible [REF123] uniquement                        : {'<strong>[REF123]</strong>' in html}")
print(f"Item sans ref non bolde (pas de [.] sur sa ligne)     : {'<strong>' in html and html.count('<strong>') == 1}")

# Verifier qu'avec un nom qui contient des [], on bolde seulement le premier [...]
print("\n--- Cas avec [] dans le nom ---")
piege = {"reference": "REF999", "nom": "Acme [Pro]", "unite": "unité"}
ligne_piege = _formater_ligne(piege, 3)
print(f"Ligne : {ligne_piege!r}")
html_piege = _construire_html(ligne_piege)
print(f"HTML  : {html_piege}")
print(f"Seul [REF999] est bolde, pas [Pro] : {'<strong>[REF999]</strong>' in html_piege and '<strong>[Pro]</strong>' not in html_piege}")
