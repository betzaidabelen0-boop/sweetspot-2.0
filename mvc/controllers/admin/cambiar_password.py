"""El usuario con sesión cambia su propia contraseña (obligatorio si entró con una temporal)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, render, requiere_sesion, sesion, validar_csrf
from mvc.models.model_usuarios import ModelUsuarios

logger = logging.getLogger(__name__)


class CambiarPassword:

    def GET(self) -> Any:
        requiere_sesion()
        return render.cambiar_password([], bool(sesion().get("debe_cambiar")))

    def POST(self) -> Any:
        usuario = requiere_sesion()
        entrada = web.input(password="", confirmar="", csrf="")
        validar_csrf(entrada)
        obligatorio = bool(sesion().get("debe_cambiar"))
        errores = []
        if len(entrada.password) < 8:
            errores.append("La contraseña debe tener al menos 8 caracteres.")
        if entrada.password != entrada.confirmar:
            errores.append("Las contraseñas no coinciden.")
        if errores:
            return render.cambiar_password(errores, obligatorio)
        if not ModelUsuarios().cambiar_password(usuario["usuario_id"], entrada.password):
            logger.error("ERROR 1701: no se cambió la contraseña de %s", usuario["email"])
            return render.cambiar_password(["No se pudo guardar, intente de nuevo."], obligatorio)
        sesion().debe_cambiar = False
        return mensaje("Contraseña actualizada", "A partir de ahora entra con tu nueva contraseña.",
                       "/admin", "Ir al inicio")
