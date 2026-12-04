"""RF-09 - Listar paquetes (vista del administrador)."""
import logging
from typing import Any

from mvc.controllers.admin.base import dinero, render, requiere_sesion
from mvc.models.model_paquetes import ModelPaquetes

logger = logging.getLogger(__name__)


class ListaPaquetes:

    def GET(self) -> Any:
        requiere_sesion()
        try:
            paquetes = ModelPaquetes().listar()
            for p in paquetes:
                p["precio_texto"] = dinero(p.get("precio"))
        except Exception as error:
            logger.error("ERROR 2001: %s", error)
            paquetes = []
        return render.paquetes.lista_paquetes(paquetes)
