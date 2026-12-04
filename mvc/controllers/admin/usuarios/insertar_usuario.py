"""RF-02 - Agregar usuarios."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, render, requiere_sesion, validar_csrf
from mvc.controllers.admin.usuarios.validar_usuario import validar
from mvc.models.model_usuarios import ROLES, ModelUsuarios

logger = logging.getLogger(__name__)


class InsertarUsuario:

    def GET(self) -> Any:
        requiere_sesion()
        return render.usuarios.form_usuario({"email": "", "rol": "admin", "id": ""}, [], ROLES, True)

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(email="", password="", rol="admin", csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/usuarios")
        datos, errores = validar(entrada, nuevo=True)
        if errores:
            datos["id"] = ""
            return render.usuarios.form_usuario(datos, errores, ROLES, True)
        if not ModelUsuarios().insertar(datos["email"], datos["password"], datos["rol"]):
            logger.error("ERROR 1501: no se insertó el usuario %s", datos["email"])
            datos["id"] = ""
            return render.usuarios.form_usuario(datos, ["No se pudo guardar el usuario, intente de nuevo."], ROLES, True)
        return mensaje("Usuario insertado correctamente", f"{datos['email']} ya puede iniciar sesión.",
                       "/admin/usuarios", "Regresar a usuarios", activo="usuarios")
