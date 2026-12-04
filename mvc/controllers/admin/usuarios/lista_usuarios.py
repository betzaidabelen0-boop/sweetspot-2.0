"""RF-01 - Listar usuarios."""
import logging
from typing import Any

from mvc.controllers.admin.base import fecha_corta, render, requiere_sesion
from mvc.models.model_usuarios import ModelUsuarios

logger = logging.getLogger(__name__)


class ListaUsuarios:

    def GET(self) -> Any:
        requiere_sesion()
        try:
            usuarios = ModelUsuarios().listar()
            for u in usuarios:
                u["fecha_texto"] = fecha_corta(u.get("created_at"))
        except Exception as error:
            logger.error("ERROR 1401: %s", error)
            usuarios = []
        return render.usuarios.lista_usuarios(usuarios)
