"""RF01 - Inicio de sesión."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import render_simple, sesion, texto
from mvc.models.model_sesiones import ModelSesiones
from mvc.models.model_usuarios import ModelUsuarios

logger = logging.getLogger(__name__)

MENSAJE_ERROR = "Credenciales incorrectas, verifique sus datos"


class Login:

    def GET(self) -> Any:
        if sesion().get("token") and ModelSesiones().validar(sesion().get("token")):
            raise web.seeother("/admin")
        return render_simple.login({"error": "", "email": ""})

    def POST(self) -> Any:
        try:
            entrada = web.input(email="", password="")
            email = texto(entrada, "email")
            password = str(entrada.password or "")
            usuario = ModelUsuarios().autenticar(email, password) if email and password else None
            if usuario is None:
                return render_simple.login({"error": MENSAJE_ERROR, "email": email})
            token = ModelSesiones().abrir(int(usuario["id"]), usuario["email"])
            if token is None:
                return render_simple.login({"error": "No fue posible iniciar sesión, intente de nuevo", "email": email})
            sesion().token = token
            sesion().email = usuario["email"]
            sesion().rol = usuario["rol"]
            sesion().usuario_id = usuario["id"]
            sesion().nombre = usuario["nombre"]
            sesion().foto = usuario["foto"]
            sesion().debe_cambiar = usuario["temporal"]
            logger.info("Inicio de sesión: %s%s", usuario["email"], " (contraseña temporal)" if usuario["temporal"] else "")
        except web.HTTPError:
            raise
        except Exception as error:
            logger.error("ERROR 1101: %s", error)
            return render_simple.login({"error": MENSAJE_ERROR, "email": ""})
        raise web.seeother("/admin/cambiar_password" if sesion().get("debe_cambiar") else "/admin")
