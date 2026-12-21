"""Point d'entrée WSGI pour Waitress en production."""
from app import create_app

application = create_app()
