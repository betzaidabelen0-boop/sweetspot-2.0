"""Detalle de una reservación."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import render, requiere_sesion
from mvc.controllers.admin.reservaciones.comun import adornar, no_encontrada
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class VerReservacion:

    def GET(self) -> Any:
        requiere_sesion()
        reservacion = ModelReservaciones().buscar(web.input(id="").id)
        return render.reservaciones.ver_reservacion(adornar(reservacion)) if reservacion else no_encontrada()
