"""Recuperar contraseña: manda por correo una contraseña temporal (30 min) para entrar y cambiarla."""
import html
import logging
from typing import Any

import web

from mvc.controllers.admin.base import render_simple, texto
from mvc.models.model_correo import correo_configurado, enviar_correo
from mvc.models.model_usuarios import ModelUsuarios

logger = logging.getLogger(__name__)

# Mismo mensaje exista o no el correo: así nadie puede averiguar qué correos están registrados.
MENSAJE_ENVIADO = ("Si el correo está registrado, en unos minutos te llegará una contraseña temporal. "
                   "Revisa también la carpeta de spam.")


def cuerpo_correo(temporal: str) -> str:
    return f"""
    <div style="font-family:Arial,sans-serif;max-width:480px;margin:auto;color:#2f2928">
      <h2 style="color:#73324f">SweetsPot · Recuperar contraseña</h2>
      <p>Tu contraseña temporal es:</p>
      <p style="font-size:22px;font-weight:bold;letter-spacing:2px;background:#fdf3ee;padding:12px;text-align:center">
        {html.escape(temporal)}</p>
      <p>Úsala en la página de inicio de sesión en los próximos <b>30 minutos</b>.
      Al entrar, el sistema te pedirá crear una contraseña nueva.</p>
      <p style="color:#786f6b;font-size:12px">Si no pediste este cambio, ignora este correo:
      tu contraseña actual sigue funcionando.</p>
    </div>"""


class RecuperarPassword:

    def GET(self) -> Any:
        return render_simple.recuperar_password({"aviso": "", "error": "", "email": ""})

    def POST(self) -> Any:
        email = texto(web.input(email=""), "email").lower()
        if not email:
            return render_simple.recuperar_password({"aviso": "", "error": "Escribe tu correo.", "email": ""})
        if not correo_configurado():
            return render_simple.recuperar_password({
                "aviso": "", "email": email,
                "error": "El envío de correos no está configurado. Contacta al administrador."})
        try:
            temporal = ModelUsuarios().generar_temporal(email)
            if temporal and enviar_correo(email, "Tu contraseña temporal de SweetsPot", cuerpo_correo(temporal)):
                logger.info("Contraseña temporal enviada a %s", email)
        except Exception as error:
            logger.error("ERROR 1102: %s", error)
        return render_simple.recuperar_password({"aviso": MENSAJE_ENVIADO, "error": "", "email": ""})
