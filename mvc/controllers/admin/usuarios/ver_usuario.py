"""Detalle de un usuario."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import fecha_corta, mensaje, render, requiere_sesion
from mvc.models.model_usuarios import ModelUsuarios

logger = logging.getLogger(__name__)


class VerUsuario:

    def GET(self) -> Any:
        requiere_sesion()
        usuario = ModelUsuarios().buscar(web.input(id="").id)
        if usuario is None:
            return mensaje("Usuario no encontrado", "El enlace no es válido o el usuario ya no existe.",
                           "/admin/usuarios", "Regresar a usuarios", "error", "usuarios")
        usuario["fecha_texto"] = fecha_corta(usuario.get("created_at"))
        return render.usuarios.ver_usuario(usuario)
