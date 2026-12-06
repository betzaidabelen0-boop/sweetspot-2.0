"""RF-03 - Actualizar usuarios."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, render, requiere_admin, sesion, validar_csrf
from mvc.controllers.admin.usuarios.validar_usuario import validar
from mvc.models.model_base import validar_hash
from mvc.models.model_sesiones import ModelSesiones
from mvc.models.model_usuarios import ROLES, ModelUsuarios

logger = logging.getLogger(__name__)


def no_encontrado() -> Any:
    return mensaje("Usuario no encontrado", "El enlace no es válido o el usuario ya no existe.",
                   "/admin/usuarios", "Regresar a usuarios", "error", "usuarios")


class ActualizarUsuario:

    def GET(self) -> Any:
        requiere_admin()
        usuario = ModelUsuarios().buscar(web.input(id="").id)
        if usuario is None:
            return no_encontrado()
        return render.usuarios.form_usuario(usuario, [], ROLES, False)

    def POST(self) -> Any:
        requiere_admin()
        entrada = web.input(id="", email="", password="", rol="admin", csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/usuarios")
        id_num = validar_hash(entrada.id)
        if id_num is None or ModelUsuarios().buscar(entrada.id) is None:
            return no_encontrado()
        datos, errores = validar(entrada, nuevo=False, excepto_id=id_num)
        datos["id"] = entrada.id
        es_yo = id_num == sesion().get("usuario_id")
        if es_yo and datos["rol"] != sesion().get("rol"):
            errores.append("No puedes cambiar tu propio rol; pídeselo a otro administrador.")
        if errores:
            return render.usuarios.form_usuario(datos, errores, ROLES, False)
        if not ModelUsuarios().actualizar(entrada.id, datos["email"], datos["rol"], datos["password"]):
            logger.error("ERROR 1601: no se actualizó el usuario %s", id_num)
            return render.usuarios.form_usuario(datos, ["No se pudo guardar el cambio, intente de nuevo."], ROLES, False)
        if es_yo:
            sesion().email = datos["email"]
        else:
            # Así el nuevo rol o la nueva contraseña aplican de inmediato.
            ModelSesiones().cerrar_de_usuario(id_num)
        return mensaje("Usuario actualizado correctamente", "El cambio quedó guardado.",
                       "/admin/usuarios", "Regresar a usuarios", activo="usuarios")
