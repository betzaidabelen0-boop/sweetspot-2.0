"""RF-04 - Borrar usuarios (con confirmación)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import fecha_corta, mensaje, render, requiere_sesion, sesion, validar_csrf
from mvc.models.model_base import validar_hash
from mvc.models.model_usuarios import ModelUsuarios

logger = logging.getLogger(__name__)


def no_encontrado() -> Any:
    return mensaje("Usuario no encontrado", "El enlace no es válido o el usuario ya no existe.",
                   "/admin/usuarios", "Regresar a usuarios", "error", "usuarios")


class BorrarUsuario:

    def GET(self) -> Any:
        requiere_sesion()
        usuario = ModelUsuarios().buscar(web.input(id="").id)
        if usuario is None:
            return no_encontrado()
        usuario["fecha_texto"] = fecha_corta(usuario.get("created_at"))
        usuario["es_yo"] = validar_hash(usuario["id"]) == sesion().get("usuario_id")
        return render.usuarios.borrar_usuario(usuario)

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/usuarios")
        if validar_hash(entrada.id) == sesion().get("usuario_id"):
            return mensaje("No se puede eliminar", "No puedes eliminar el usuario con el que iniciaste sesión.",
                           "/admin/usuarios", "Regresar a usuarios", "error", "usuarios")
        if not ModelUsuarios().borrar(entrada.id):
            return no_encontrado()
        return mensaje("Usuario eliminado correctamente", "El usuario ya no aparece en la lista.",
                       "/admin/usuarios", "Regresar a usuarios", activo="usuarios")
