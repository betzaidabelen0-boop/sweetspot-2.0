"""Detalle de una reservación."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import render, requiere_sesion
from mvc.controllers.admin.perfil.perfil import hora
from mvc.controllers.admin.reservaciones.comun import CAMBIOS, adornar, no_encontrada, pedido
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class VerReservacion:

    def GET(self) -> Any:
        requiere_sesion()
        reservacion = ModelReservaciones().buscar(web.input(id="").id)
        if reservacion is None:
            return no_encontrada()
        renglones, comentarios = pedido(reservacion)
        historial = [dict(h, cuando=hora(h.get("created_at"))) for h in ModelReservaciones().historial(reservacion["id"])]
        reservacion["motivo"] = ModelReservaciones().motivos([reservacion]).get(reservacion["id"], "")
        return render.reservaciones.ver_reservacion(adornar(reservacion), renglones, comentarios, CAMBIOS, historial)
