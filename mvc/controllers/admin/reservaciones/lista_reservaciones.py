"""RF-17 - Listar reservaciones."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import render, requiere_sesion
from mvc.controllers.admin.reservaciones.comun import adornar
from mvc.models.model_reservaciones import ESTADOS, ModelReservaciones

logger = logging.getLogger(__name__)


class ListaReservaciones:

    def GET(self) -> Any:
        requiere_sesion()
        estado = web.input(estado="").estado
        estado = estado if estado in ESTADOS else ""
        try:
            reservaciones = [adornar(r) for r in ModelReservaciones().listar(estado=estado)]
        except Exception as error:
            logger.error("ERROR 2601: %s", error)
            reservaciones = []
        return render.reservaciones.lista_reservaciones(reservaciones, ESTADOS, estado)
