"""RF-20 - Borrar reservaciones (con confirmación)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, render, requiere_sesion, validar_csrf
from mvc.controllers.admin.reservaciones.comun import LIBERAN, adornar, no_encontrada
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class BorrarReservacion:

    def GET(self) -> Any:
        requiere_sesion()
        reservacion = ModelReservaciones().buscar(web.input(id="").id)
        return render.reservaciones.borrar_reservacion(adornar(reservacion)) if reservacion else no_encontrada()

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/reservaciones")
        reservacion = ModelReservaciones().buscar(entrada.id)
        if reservacion is None or not ModelReservaciones().borrar(entrada.id):
            return no_encontrada()
        if reservacion.get("estado") not in LIBERAN:
            ModelHorarios().liberar(reservacion.get("horario_num"))
        return mensaje("Reservación eliminada correctamente", "La reservación ya no aparece en la lista.",
                       "/admin/reservaciones", "Regresar a reservaciones", activo="reservaciones")
