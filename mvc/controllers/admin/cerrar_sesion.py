"""RF02 - Cerrar sesión."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import sesion
from mvc.models.model_sesiones import ModelSesiones

logger = logging.getLogger(__name__)


class CerrarSesion:

    def GET(self) -> Any:
        try:
            ModelSesiones().cerrar(sesion().get("token"))
        except Exception as error:
            logger.error("ERROR 1201: %s", error)
        sesion().kill()
        raise web.seeother("/login")
