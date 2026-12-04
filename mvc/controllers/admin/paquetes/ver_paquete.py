"""Detalle de un paquete con su composición."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import dinero, render, requiere_sesion
from mvc.controllers.admin.paquetes.comun import no_encontrado
from mvc.models.model_paquetes import ModelPaquetes

logger = logging.getLogger(__name__)


class VerPaquete:

    def GET(self) -> Any:
        requiere_sesion()
        paquete = ModelPaquetes().buscar(web.input(id="").id)
        if paquete is None:
            return no_encontrado()
        paquete["precio_texto"] = dinero(paquete.get("precio"))
        for fila in paquete["productos"]:
            fila["importe_texto"] = dinero(fila["precio"] * fila["cantidad"])
        return render.paquetes.ver_paquete(paquete)
