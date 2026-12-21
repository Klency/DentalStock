import smtplib
import ssl
from email.message import EmailMessage

from flask import current_app


class EmailNotConfigured(Exception):
    """Levée si les paramètres SMTP ne sont pas renseignés dans config.py."""


def smtp_configure():
    cfg = current_app.config
    return bool(cfg.get("SMTP_HOST") and cfg.get("SMTP_USER") and cfg.get("SMTP_PASSWORD"))


def envoyer_mail(
    destinataire: str,
    sujet: str,
    corps: str,
    corps_html: str | None = None,
) -> None:
    """Envoie un mail via Gmail SMTP (TLS sur port 587).

    Si `corps_html` est fourni, le mail est envoyé en multipart/alternative :
    le client mail affichera la version HTML s'il la supporte, et retombera
    automatiquement sur la version texte sinon.

    Lève EmailNotConfigured si les credentials sont absents.
    Lève smtplib.SMTPException si Gmail refuse la connexion / l'envoi.
    """
    cfg = current_app.config
    if not smtp_configure():
        raise EmailNotConfigured(
            "Les paramètres SMTP ne sont pas renseignés dans config.py "
            "(SMTP_USER et SMTP_PASSWORD)."
        )

    msg = EmailMessage()
    msg["From"] = cfg.get("SMTP_FROM") or cfg["SMTP_USER"]
    msg["To"] = destinataire
    msg["Subject"] = sujet
    msg.set_content(corps)
    if corps_html:
        msg.add_alternative(corps_html, subtype="html")

    context = ssl.create_default_context()
    with smtplib.SMTP(cfg["SMTP_HOST"], cfg["SMTP_PORT"], timeout=20) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(cfg["SMTP_USER"], cfg["SMTP_PASSWORD"])
        server.send_message(msg)
