"""Envío de correos con la API de Brevo (plan gratuito: 300 correos al día).

Se usa HTTP (no SMTP) porque Render, en su plan gratuito, bloquea los puertos de correo.
Variables del .env:
    BREVO_API_KEY      llave de la API (Brevo → SMTP & API → API Keys)
    CORREO_REMITENTE   correo verificado en Brevo (Senders) desde el que se envía
"""
import logging
import os

import httpx

logger = logging.getLogger(__name__)

URL_BREVO = "https://api.brevo.com/v3/smtp/email"


def correo_configurado() -> bool:
    return bool(os.environ.get("BREVO_API_KEY") and os.environ.get("CORREO_REMITENTE"))


def enviar_correo(destino: str, asunto: str, html: str) -> bool:
    """Regresa True si Brevo aceptó el correo."""
    if not correo_configurado():
        logger.error("ERROR 701: faltan BREVO_API_KEY o CORREO_REMITENTE en el .env")
        return False
    try:
        respuesta = httpx.post(URL_BREVO, timeout=15, headers={"api-key": os.environ["BREVO_API_KEY"]}, json={
            "sender": {"name": "SweetsPot", "email": os.environ["CORREO_REMITENTE"]},
            "to": [{"email": destino}],
            "subject": asunto,
            "htmlContent": html,
        })
        if respuesta.status_code >= 300:
            logger.error("ERROR 702: Brevo respondió %s: %s", respuesta.status_code, respuesta.text[:300])
            return False
        return True
    except httpx.HTTPError as error:
        logger.error("ERROR 703: %s", error)
        return False
