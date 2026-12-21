import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")

from app import create_app
from flask import render_template

app = create_app()
with app.test_request_context():
    html = render_template("mise_a_jour_en_cours.html")
    print("Contient spinner             :", "spinner-border" in html)
    print("Contient countdown           :", 'id="countdown"' in html)
    print("Contient progress-bar        :", 'id="progress-bar"' in html)
    print("Contient essayerReconnexion  :", "essayerReconnexion" in html)
    print("Contient fetch /login        :", "fetch('/login'" in html)
